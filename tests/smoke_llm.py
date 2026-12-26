import asyncio
import json

import httpx

from backend.app.llm import chat_completion
from backend.app.mcp_client import (
    connect_mcp,
    discover_tools,
    execute_tool
)


async def main():

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.post(
            "http://127.0.0.1:8000/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Hyderabad",
                "budget": 500
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

    async with connect_mcp(token) as session:

        tools = await discover_tools(session)

        search_tools = [
            tool for tool in tools
            if tool["function"]["name"] == "search_restaurants"
        ]

        messages = [
            {
                "role": "system",
                "content": (
                    "You are Twiggy Genie's food assistant. "
                    "Use the available tool to find real dishes. "
                    "Limit search results to two restaurants. "
                    "Never invent prices or restaurant names."
                )
            },
            {
                "role": "user",
                "content": (
                    "Find spicy vegetarian food under 300 rupees "
                    "in Hyderabad without peanuts."
                )
            }
        ]

        first = await chat_completion(
            messages,
            search_tools,
            tool_choice="required"
        )

        message = first["message"]

        assert message.get("tool_calls"), "No tool call received"

        print("PASS: LLM selected an MCP tool")

        messages.append({
            "role": "assistant",
            "content": message.get("content"),
            "tool_calls": message["tool_calls"]
        })

        for tool_call in message["tool_calls"]:

            name = tool_call["function"]["name"]

            arguments = json.loads(
                tool_call["function"]["arguments"]
            )

            assert name == "search_restaurants"

            print("Tool:", name)
            print("Arguments:", arguments)

            result = await execute_tool(
                session, name, arguments
            )

            assert result["ok"], result

            print("PASS: MCP executed the LLM-selected tool")

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(result)
            })

        final = await chat_completion(
            messages,
            search_tools,
            tool_choice="none"
        )

        assert final["message"].get("content")

        print("\nGenie response:")
        print(final["message"]["content"])

        print("\nFirst call token usage:", first["usage"])
        print("Second call token usage:", final["usage"])

        print("\nPASS: LLM synthesized a final response")


if __name__ == "__main__":
    asyncio.run(main())