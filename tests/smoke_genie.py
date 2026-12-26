import asyncio
import httpx


BASE_URL = "http://127.0.0.1:8000"


async def main():

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=180
    ) as client:

        response = await client.post(
            "/api/eval/token",
            json={
                "city": "Hyderabad",
                "diet": "veg",
                "allergens": ["peanut"],
                "budget": 500
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

        headers = {
            "Authorization": f"Bearer {token}"
        }

        async def chat(message):

            response = await client.post(
                "/api/genie/chat",
                headers=headers,
                json={"message": message}
            )

            response.raise_for_status()

            result = response.json()

            print("\nGenie:", result["reply"])
            print("Tools:", result["tool_trace"])
            print("Token usage:", result["usage"])

            assert not result["error"], result

            assert all(
                item["tool"] != "place_order"
                for item in result["tool_trace"]
            )

            return result

        result = await chat(
            "Find spicy vegetarian food under 300 rupees "
            "without peanuts. Show two options."
        )

        assert any(
            item["tool"] == "search_restaurants"
            and item["ok"]
            for item in result["tool_trace"]
        )

        print("PASS: AI restaurant search")

        result = await chat(
            "Add one serving of the first dish you recommended "
            "to my cart and generate an order preview now."
        )

        preview = result["preview"]

        assert preview is not None
        assert result["order"] is None
        assert preview["total"] <= 300

        print("PASS: Multi-turn conversation")
        print("PASS: Cart management and budget")
        print("PASS: Order preview without placement")

        confirmation_id = preview["confirmation_id"]

        result = await chat("Yes, place it")

        assert result["order"] is None
        assert result["preview"] is not None

        print("PASS: Chat cannot place orders")

        response = await client.post(
            "/api/genie/confirm",
            headers=headers,
            json={
                "confirmation_id": confirmation_id,
                "confirmed": False
            }
        )

        assert response.status_code == 400

        print("PASS: Unconfirmed order rejected")

        response = await client.post(
            "/api/genie/confirm",
            headers=headers,
            json={
                "confirmation_id": confirmation_id,
                "confirmed": True
            }
        )

        response.raise_for_status()

        result = response.json()

        assert result["order"] is not None

        print("PASS: Manual order confirmation")
        print("Order:", result["order"])

        print("\nALL GENIE SMOKE TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())