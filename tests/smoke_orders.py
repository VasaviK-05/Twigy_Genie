import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE_URL = "http://127.0.0.1:8000"


def call(method, path, token=None, data=None, expected=200):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(
        BASE_URL + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method=method
    )

    try:
        with urlopen(request, timeout=30) as response:
            status = response.status
            result = json.loads(response.read())
    except HTTPError as error:
        status = error.code
        raw = error.read().decode()

        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            result = raw

    assert status == expected, (
        f"{method} {path}: expected {expected}, "
        f"received {status}: {result}"
    )

    return result


profile = {
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Hyderabad",
    "budget": 500
}

token = call("POST", "/api/eval/token", data=profile)["token"]
other_token = call("POST", "/api/eval/token", data=profile)["token"]

# Test 1: Find an eligible dish.
results = call(
    "POST", "/api/restaurants/search", token,
    {"max_price": 500, "sort_by": "price"}
)

dish = results["restaurants"][0]["dishes"][0]
dish_id = dish["dish_id"]
price = dish["price"]

assert dish["veg_type"] == "veg"
assert "peanut" not in dish["allergens"]

print("PASS: Dietary and allergen filtering")

# Test 2: Add to cart.
cart = call(
    "POST", "/api/cart/items", token,
    {"dish_id": dish_id, "quantity": 1}
)

assert cart["total"] == price

print("PASS: Cart creation and pricing")

# Test 3: User isolation.
other_cart = call("GET", "/api/cart", other_token)

assert other_cart["items"] == []

print("PASS: Cart isolation")

# Test 4: Generate preview.
preview = call("POST", "/api/orders/preview", token)

# Another user attempts to use the confirmation.
call(
    "POST", "/api/orders/place", other_token,
    {"confirmation_id": preview["confirmation_id"]},
    expected=404
)

print("PASS: Confirmation ownership")

# Test 5: Modify cart and attempt old confirmation.
call(
    "PUT", f"/api/cart/items/{dish_id}", token,
    {"quantity": 2}
)

call(
    "POST", "/api/orders/place", token,
    {"confirmation_id": preview["confirmation_id"]},
    expected=409
)

print("PASS: Stale confirmation rejected")

# Test 6: Create a fresh preview and place order.
call(
    "PUT", f"/api/cart/items/{dish_id}", token,
    {"quantity": 1}
)

preview = call("POST", "/api/orders/preview", token)

order = call(
    "POST", "/api/orders/place", token,
    {"confirmation_id": preview["confirmation_id"]}
)

assert order["status"] == "PLACED"
assert order["total_price"] == price

print("PASS: Order placement")

# Test 7: Reject repeated use of confirmation.
call(
    "POST", "/api/orders/place", token,
    {"confirmation_id": preview["confirmation_id"]},
    expected=409
)

print("PASS: Duplicate order prevention")

# Test 8: Track and cancel order.
order_id = order["order_id"]

tracked = call("GET", f"/api/orders/{order_id}", token)
assert tracked["order_id"] == order_id

call(
    "GET", f"/api/orders/{order_id}",
    other_token, expected=404
)

cancelled = call(
    "POST", f"/api/orders/{order_id}/cancel", token
)

assert cancelled["status"] == "CANCELLED"

print("PASS: Tracking, order isolation and cancellation")

# Test 9: High-value confirmation.
quantity = (2000 // price) + 1

call(
    "POST", "/api/cart/items", token,
    {"dish_id": dish_id, "quantity": quantity}
)

preview = call("POST", "/api/orders/preview", token)

assert preview["total"] > 2000

first = call(
    "POST", "/api/orders/place", token,
    {
        "confirmation_id": preview["confirmation_id"],
        "approve_over_budget": True,
        "confirm_high_value": True
    }
)

assert first["status"] == "SECOND_CONFIRMATION_REQUIRED"
assert "order_id" not in first

second = call(
    "POST", "/api/orders/place", token,
    {
        "confirmation_id": preview["confirmation_id"],
        "approve_over_budget": True,
        "confirm_high_value": True
    }
)

assert second["status"] == "PLACED"

print("PASS: Mandatory high-value second confirmation")

print("\nAll 9 smoke test groups passed!")