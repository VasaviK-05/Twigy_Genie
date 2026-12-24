import asyncio
from uuid import uuid4

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


BASE_URL = "http://127.0.0.1:8000"

REQUIRED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order"
}


async def call_tool(session, name, arguments=None):

    result = await session.call_tool(
        name,
        arguments=arguments or {}
    )

    assert not result.isError, result.content

    payload = result.structuredContent

    assert payload["ok"], payload

    return payload["data"]


async def main():

    async with httpx.AsyncClient(timeout=30) as http:

        unauthorized = await http.post(
            BASE_URL + "/mcp",
            headers={
                "Accept": "application/json, text/event-stream"
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list"
            }
        )

        assert unauthorized.status_code == 401

        print("PASS: Unauthenticated MCP request rejected")

        response = await http.post(
            BASE_URL + "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Hyderabad",
                "budget": 500
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=30
    ) as http:

        async with streamable_http_client(
            BASE_URL + "/mcp",
            http_client=http
        ) as (read, write, _):

            async with ClientSession(read, write) as session:

                await session.initialize()

                print("PASS: MCP connection initialized")

                tools = await session.list_tools()

                names = {tool.name for tool in tools.tools}

                assert REQUIRED_TOOLS.issubset(names)

                print("PASS: All eight mandatory tools discovered")
                print("Tools:", sorted(names))

                search = await call_tool(
                    session,
                    "search_restaurants",
                    {
                        "filters": {
                            "max_price": 500,
                            "sort_by": "price"
                        }
                    }
                )

                restaurant = search["restaurants"][0]
                dish = restaurant["dishes"][0]

                assert dish["veg_type"] == "veg"
                assert "peanut" not in dish["allergens"]

                print("PASS: Restaurant search through MCP")

                menu = await call_tool(
                    session,
                    "get_menu",
                    {"restaurant_id": restaurant["restaurant_id"]}
                )

                assert menu["dishes"]

                print("PASS: Menu retrieval through MCP")

                await call_tool(
                    session,
                    "add_to_cart",
                    {
                        "dish_id": dish["dish_id"],
                        "quantity": 1
                    }
                )

                cart = await call_tool(session, "view_cart")

                assert cart["total"] == dish["price"]

                print("PASS: Cart management through MCP")

                invalid = await session.call_tool(
                    "place_order",
                    {"confirmation_id": str(uuid4())}
                )

                assert invalid.isError

                print("PASS: Invalid confirmation rejected")

                preview = await call_tool(
                    session,
                    "preview_order"
                )

                print("PASS: Preview generated through MCP")

                order = await call_tool(
                    session,
                    "place_order",
                    {
                        "confirmation_id":
                            preview["confirmation_id"]
                    }
                )

                assert order["status"] == "PLACED"

                print("PASS: Order placed through MCP")

                tracked = await call_tool(
                    session,
                    "track_order",
                    {"order_id": order["order_id"]}
                )

                assert tracked["order_id"] == order["order_id"]

                cancelled = await call_tool(
                    session,
                    "cancel_order",
                    {"order_id": order["order_id"]}
                )

                assert cancelled["status"] == "CANCELLED"

                print("PASS: Tracking and cancellation through MCP")

    print("\nAll MCP smoke tests passed!")


if __name__ == "__main__":
    asyncio.run(main())