import os
from contextlib import asynccontextmanager

import httpx
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

if os.getenv("RENDER") == "true":
    MCP_URL = (
        f"http://127.0.0.1:{os.getenv('PORT', '10000')}/mcp"
    )
else:
    MCP_URL = (
        os.getenv("MCP_URL")
        or "http://127.0.0.1:8000/mcp"
    ).strip()

GENIE_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "update_cart",
    "clear_cart",
    "preview_order",
    "track_order",
    "cancel_order",
}

FILTER_PROPERTIES = {
    "restaurant_name": {"type": "string"},
    "dish_name": {"type": "string"},
    "cuisine": {"type": "string"},
    "diet": {
        "type": "string",
        "enum": ["veg", "jain", "eggetarian", "nonveg"],
        "description": "Use veg for vegetarian."
    },
    "exclude_allergens": {
        "type": "array",
        "items": {
            "type": "string",
            "enum": [
                "dairy", "gluten", "soy", "peanut",
                "tree_nut", "egg", "shellfish"
            ]
        }
    },
    "max_price": {
        "type": "integer",
        "minimum": 1,
        "description": "Maximum individual dish price in INR."
    },
    "min_rating": {
        "type": "number",
        "minimum": 0,
        "maximum": 5
    },
    "min_spice": {
        "type": "integer",
        "minimum": 0,
        "maximum": 5,
        "description": "Use 3 for spicy food."
    },
    "max_spice": {
        "type": "integer",
        "minimum": 0,
        "maximum": 5
    },
    "max_eta_minutes": {
        "type": "integer",
        "minimum": 1
    }
}

SEARCH_PROPERTIES = {
    **FILTER_PROPERTIES,
    "sort_by": {
        "type": "string",
        "enum": ["rating", "price", "eta"]
    },
    "limit": {
        "type": "integer",
        "minimum": 1,
        "maximum": 20
    }
}


@asynccontextmanager
async def connect_mcp(token):

    target = httpx.URL(MCP_URL)
    local = target.host in {"127.0.0.1", "localhost", "::1"}

    print(
        "MCP CONNECT:",
        target.host,
        target.port,
        flush=True
    )

    async with httpx.AsyncClient(
        trust_env=not local,
        headers={"Authorization": f"Bearer {token}"},
        timeout=30
    ) as http:

        async with streamable_http_client(
            MCP_URL,
            http_client=http
        ) as (read, write, _):

            async with ClientSession(read, write) as session:

                await session.initialize()
                print("MCP INITIALIZED", flush=True)

                yield session


async def discover_tools(session):

    result = await session.list_tools()

    tools = []

    for tool in result.tools:

        if tool.name not in GENIE_TOOLS:
            continue

        description = tool.description or ""
        parameters = tool.inputSchema

        if tool.name == "search_restaurants":

            description = (
                "Search restaurants and dishes in the user's "
                "registered city. Do not supply city. "
                "Use exact filter names and enum values. "
                'For spicy vegetarian food below 300 INR '
                'without peanuts, use: '
                '{"filters":{"diet":"veg","max_price":300,'
                '"min_spice":3,"exclude_allergens":["peanut"],'
                '"limit":2}}.'
            )

            parameters = {
                "type": "object",
                "properties": {
                    "filters": {
                        "type": "object",
                        "properties": SEARCH_PROPERTIES,
                        "additionalProperties": False
                    }
                },
                "required": ["filters"],
                "additionalProperties": False
            }

        elif tool.name == "get_menu":

            description = (
                "Retrieve the menu of a restaurant using its "
                "exact restaurant_id from search results. "
                "Use only the declared filter names and values."
            )

            parameters = {
                "type": "object",
                "properties": {
                    "restaurant_id": {
                        "type": "string"
                    },
                    "filters": {
                        "type": "object",
                        "properties": FILTER_PROPERTIES,
                        "additionalProperties": False
                    }
                },
                "required": ["restaurant_id"],
                "additionalProperties": False
            }

        tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": description,
                "parameters": parameters
            }
        })

    return tools


async def execute_tool(session, name, arguments):

    result = await session.call_tool(
        name,
        arguments=arguments
    )

    if result.structuredContent is not None:
        return result.structuredContent

    return {
        "ok": False,
        "data": None,
        "error": {
            "detail": "Tool returned no structured data"
        }
    }