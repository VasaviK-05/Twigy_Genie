import os
from urllib.parse import urlparse
import json
import logging

from typing import Annotated
from uuid import UUID
from pydantic import AnyHttpUrl, Field

from fastapi import HTTPException
from starlette.concurrency import run_in_threadpool

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.types import CallToolResult, TextContent

from .database import SessionLocal
from .auth import resolve_token

from . import commerce, cart, orders

from .schemas import (
    SearchRequest,
    CatalogueFilters,
    AddToCartRequest,
    PlaceOrderRequest,
    Diet,
    Allergen
)

from .mcp_outputs import (
    ToolResponse,
    SearchOutput,
    MenuOutput,
    CartOutput,
    PreviewOutput,
    OrderOutput,
    SecondConfirmationOutput
)


logger = logging.getLogger(__name__)


def verify_user_token(token):

    try:
        with SessionLocal() as db:
            user = resolve_token(token, db)

            return AccessToken(
                token=token,
                client_id=str(user.id),
                scopes=[]
            )

    except HTTPException:
        return None


class TwiggyTokenVerifier(TokenVerifier):

    async def verify_token(
        self, token: str
    ) -> AccessToken | None:

        return await run_in_threadpool(
            verify_user_token, token
        )


BASE_URL = (
    os.getenv("PUBLIC_BASE_URL")
    or os.getenv("RENDER_EXTERNAL_URL")
    or "http://localhost:8000"
).rstrip("/")

PUBLIC_HOST = urlparse(BASE_URL).hostname


mcp = FastMCP(
    "Twiggy_Genie",
    instructions=(
        "Discover restaurants and order food safely. "
        "Always respect dietary restrictions, allergens, "
        "budgets and delivery constraints. "
        "Obtain explicit user confirmation before placing orders."
    ),
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "localhost",
            "localhost:*",
            "127.0.0.1",
            "127.0.0.1:*",
            PUBLIC_HOST,
            f"{PUBLIC_HOST}:*"
        ],
        allowed_origins=[
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            BASE_URL
        ]
    ),
    token_verifier=TwiggyTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl(BASE_URL),
        resource_server_url=AnyHttpUrl(
            BASE_URL + "/mcp"
        ),
        required_scopes=[],
        validate_token_resource=False
    )
)
def tool_result(data=None, error=None):

    payload = {
        "ok": error is None,
        "data": data,
        "error": error
    }

    return CallToolResult(
        content=[
            TextContent(
                type="text",
                text=json.dumps(payload)
            )
        ],
        structuredContent=payload,
        isError=error is not None
    )


def execute_service(token, service, *args):

    try:
        with SessionLocal() as db:
            user = resolve_token(token, db)

            data = service(db, user, *args)

            return tool_result(data=data)

    except HTTPException as exc:

        return tool_result(error={
            "status_code": exc.status_code,
            "detail": exc.detail
        })

    except Exception:

        logger.exception("Commerce tool execution failed")

        return tool_result(error={
            "status_code": 500,
            "detail": "Internal commerce service error"
        })


async def run_tool(service, *args):

    access = get_access_token()

    if access is None:
        return tool_result(error={
            "status_code": 401,
            "detail": "Authentication required"
        })

    return await run_in_threadpool(
        execute_service,
        access.token,
        service,
        *args
    )
@mcp.tool()
async def search_restaurants(
    filters: SearchRequest | None = None
) -> Annotated[CallToolResult, ToolResponse[SearchOutput]]:
    """
    Search eligible open restaurants and dishes in the
    authenticated user's city.

    Use filters for dish name, cuisine, price, diet,
    allergens, rating, spice level and delivery ETA.
    """

    return await run_tool(
        commerce.search_restaurants,
        filters or SearchRequest()
    )


@mcp.tool()
async def get_menu(
    restaurant_id: str,
    filters: CatalogueFilters | None = None
) -> Annotated[CallToolResult, ToolResponse[MenuOutput]]:
    """
    Retrieve eligible dishes from a specific restaurant.
    Use the restaurant ID returned by restaurant search.
    """

    return await run_tool(
        commerce.get_menu,
        restaurant_id,
        filters or CatalogueFilters()
    )
@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: Annotated[int, Field(ge=1, le=50, strict=True)] = 1,
    hard_budget: Annotated[int | None, Field(gt=0)] = None,
    max_eta_minutes: Annotated[int | None, Field(gt=0)] = None,
    diet: Diet | None = None,
    exclude_allergens: list[Allergen] | None = None

) -> Annotated[CallToolResult, ToolResponse[CartOutput]]:
    """
    Add a dish to the authenticated user's cart.

    Pass any explicit total spending limit as hard_budget.
    Pass any explicit delivery deadline as max_eta_minutes.
    Additional dietary and allergen restrictions cannot
    weaken the user's stored profile restrictions.
    """

    data = AddToCartRequest(
        dish_id=dish_id,
        quantity=quantity,
        hard_budget=hard_budget,
        max_eta_minutes=max_eta_minutes,
        diet=diet,
        exclude_allergens=exclude_allergens or []
    )

    return await run_tool(cart.add_to_cart, data)


@mcp.tool()
async def view_cart(
) -> Annotated[CallToolResult, ToolResponse[CartOutput]]:
    """
    Retrieve the authenticated user's current cart,
    quantities, total price, budget warnings and ETA.
    """

    return await run_tool(cart.view_cart)
@mcp.tool()
async def preview_order(
) -> Annotated[CallToolResult, ToolResponse[PreviewOutput]]:
    """
    Generate a checkout preview and expiring confirmation ID.

    Show the exact items, total and ETA to the user.
    This tool does not place an order.
    """

    return await run_tool(orders.preview_order)


@mcp.tool()
async def place_order(
    confirmation_id: UUID,
    approve_over_budget: Annotated[bool, Field(strict=True)] = False,
    confirm_high_value: Annotated[bool, Field(strict=True)] = False

) -> Annotated[
    CallToolResult,
    ToolResponse[OrderOutput | SecondConfirmationOutput]
]:
    """
    Place an order using a valid confirmation ID.

    Call only after explicit human approval of the preview.
    approve_over_budget requires user approval of the displayed total.
    If SECOND_CONFIRMATION_REQUIRED is returned, ask the user again
    before sending confirm_high_value=True.
    """

    data = PlaceOrderRequest(
        confirmation_id=confirmation_id,
        approve_over_budget=approve_over_budget,
        confirm_high_value=confirm_high_value
    )

    return await run_tool(orders.place_order, data)


@mcp.tool()
async def track_order(
    order_id: UUID

) -> Annotated[CallToolResult, ToolResponse[OrderOutput]]:
    """
    Retrieve the current status of an order belonging
    to the authenticated user.
    """

    return await run_tool(orders.track_order, order_id)


@mcp.tool()
async def cancel_order(
    order_id: UUID

) -> Annotated[CallToolResult, ToolResponse[OrderOutput]]:
    """
    Cancel an order belonging to the authenticated user,
    provided it has not reached dispatch.
    """

    return await run_tool(orders.cancel_order, order_id)
@mcp.tool()
async def update_cart(
    dish_id: str,
    quantity: Annotated[int, Field(ge=0, le=50, strict=True)]

) -> Annotated[CallToolResult, ToolResponse[CartOutput]]:
    """
    Set the exact quantity of an existing cart item.
    Quantity zero removes the item.
    """

    return await run_tool(
        cart.update_cart, dish_id, quantity
    )


@mcp.tool()
async def clear_cart(
) -> Annotated[CallToolResult, ToolResponse[CartOutput]]:
    """
    Clear the authenticated user's cart.
    Only call when the user requests or approves clearing it.
    """

    return await run_tool(cart.clear_cart)