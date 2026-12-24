from fastapi import HTTPException
from sqlalchemy import select, delete

from .models import User, Restaurant, Dish, Cart, CartItem
from .commerce import (
    dish_allowed,
    calculate_distance,
    calculate_eta
)


def get_user_cart(db, user, create=False):

    db.execute(
        select(User.id)
        .where(User.id == user.id)
        .with_for_update()
    ).scalar_one()

    cart = db.scalar(
        select(Cart).where(Cart.user_id == user.id)
    )

    if cart is None and create:
        cart = Cart(
            user_id=user.id,
            version=0,
            excluded_allergens=[]
        )

        db.add(cart)
        db.flush()

    return cart


def cart_rows(db, cart):
    return db.execute(
        select(CartItem, Dish)
        .join(Dish, CartItem.dish_id == Dish.id)
        .where(CartItem.cart_id == cart.id)
        .order_by(Dish.id)
    ).all()
def cart_summary(db, user, cart):

    result = {
        "cart_id": str(cart.id) if cart else None,
        "version": cart.version if cart else 0,
        "restaurant_id": cart.restaurant_id if cart else None,
        "items": [],
        "total": 0,
        "currency": "INR",
        "hard_budget": cart.hard_budget if cart else None,
        "profile_budget": user.default_budget,
        "over_profile_budget": False,
        "eligible": False,
        "can_checkout": False,
        "eta_minutes": None,
        "max_eta_minutes": cart.max_eta_minutes if cart else None,
        "over_eta_limit": False
    }

    if cart is None or cart.restaurant_id is None:
        return result

    restaurant = db.get(Restaurant, cart.restaurant_id)

    eligible = (
        restaurant is not None
        and restaurant.is_open
        and restaurant.city == user.city
    )

    max_prep = 0

    for item, dish in cart_rows(db, cart):

        allowed = (
            dish.restaurant_id == cart.restaurant_id
            and dish_allowed(
                user,
                dish,
                cart.requested_diet,
                cart.excluded_allergens
            )
        )

        line_total = dish.price * item.quantity

        result["items"].append({
            "dish_id": dish.id,
            "name": dish.name,
            "price": dish.price,
            "quantity": item.quantity,
            "line_total": line_total,
            "allowed": allowed
        })

        result["total"] += line_total

        max_prep = max(max_prep, dish.prep_minutes)

        if not allowed:
            eligible = False

    total = result["total"]

    result["over_profile_budget"] = (
        user.default_budget is not None
        and total > user.default_budget
    )

    over_hard_budget = (
        cart.hard_budget is not None
        and total > cart.hard_budget
    )

    result["eligible"] = eligible

    result["can_checkout"] = (
        bool(result["items"])
        and eligible
        and not over_hard_budget
    )

    if restaurant and result["items"]:
        distance = calculate_distance(
            user.lat,
            user.lng,
            restaurant.lat,
            restaurant.lng
        )

        result["eta_minutes"] = calculate_eta(
            distance, max_prep
        )

    if (
        cart.max_eta_minutes is not None
        and result["eta_minutes"] is not None
        and result["eta_minutes"] > cart.max_eta_minutes
    ):
        result["over_eta_limit"] = True
        result["can_checkout"] = False

    return result

def view_cart(db, user):
    cart = get_user_cart(db, user)
    return cart_summary(db, user, cart)
def validate_cart(state):

    if not state["eligible"]:
        raise HTTPException(
            409,
            "Cart violates dietary restrictions or restaurant availability"
        )

    if (
        state["hard_budget"] is not None
        and state["total"] > state["hard_budget"]
    ):
        raise HTTPException(
            409,
            detail={
                "code": "BUDGET_EXCEEDED",
                "total": state["total"],
                "budget": state["hard_budget"]
            }
        )
    if state["over_eta_limit"]:
        raise HTTPException(
            409,
            detail={
                "code": "ETA_LIMIT_EXCEEDED",
                "eta": state["eta_minutes"],
                "limit": state["max_eta_minutes"]
            }
        )
def add_to_cart(db, user, data):

    cart = get_user_cart(db, user, create=True)

    dish = db.get(Dish, data.dish_id)

    if dish is None:
        raise HTTPException(404, "Dish not found")

    restaurant = db.get(Restaurant, dish.restaurant_id)

    if (
        restaurant is None
        or restaurant.city != user.city
        or not restaurant.is_open
    ):
        raise HTTPException(409, "Restaurant unavailable")

    if (
        cart.restaurant_id is not None
        and cart.restaurant_id != restaurant.id
    ):
        raise HTTPException(
            409,
            "Cart already contains items from another restaurant"
        )

    cart.restaurant_id = restaurant.id

    diet_rank = {
        "jain": 0,
        "veg": 1,
        "eggetarian": 2,
        "nonveg": 3
    }

    if data.diet is not None:
        if (
            cart.requested_diet is None
            or diet_rank[data.diet] < diet_rank[cart.requested_diet]
        ):
            cart.requested_diet = data.diet

    cart.excluded_allergens = sorted(
        set(cart.excluded_allergens)
        | set(data.exclude_allergens)
    )

    if data.hard_budget is not None:
        cart.hard_budget = (
            data.hard_budget
            if cart.hard_budget is None
            else min(cart.hard_budget, data.hard_budget)
        )
    if data.max_eta_minutes is not None:
        cart.max_eta_minutes = (
            data.max_eta_minutes
            if cart.max_eta_minutes is None
            else min(cart.max_eta_minutes, data.max_eta_minutes)
        )
    if not dish_allowed(
        user, dish,
        cart.requested_diet,
        cart.excluded_allergens
    ):
        raise HTTPException(
            409,
            "Dish violates dietary or allergen restrictions"
        )

    item = db.get(CartItem, (cart.id, dish.id))

    if item:
        new_quantity = item.quantity + data.quantity

        if new_quantity > 50:
            raise HTTPException(400, "Quantity limit exceeded")

        item.quantity = new_quantity

    else:
        db.add(CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=data.quantity
        ))

    cart.version += 1

    db.flush()

    state = cart_summary(db, user, cart)

    validate_cart(state)

    db.commit()

    return state
def reset_cart(cart):
    cart.restaurant_id = None
    cart.hard_budget = None
    cart.requested_diet = None
    cart.excluded_allergens = []
    cart.max_eta_minutes = None


def update_cart(db, user, dish_id, quantity):

    cart = get_user_cart(db, user)

    if cart is None:
        raise HTTPException(404, "Cart not found")

    item = db.get(CartItem, (cart.id, dish_id))

    if item is None:
        raise HTTPException(404, "Cart item not found")

    old_quantity = item.quantity

    if quantity == 0:
        db.delete(item)
    else:
        item.quantity = quantity

    db.flush()

    if not cart_rows(db, cart):
        reset_cart(cart)

    cart.version += 1

    state = cart_summary(db, user, cart)

    if quantity > old_quantity:
        validate_cart(state)

    db.commit()

    return state


def clear_cart(db, user):

    cart = get_user_cart(db, user)

    if cart:
        db.execute(
            delete(CartItem)
            .where(CartItem.cart_id == cart.id)
        )

        reset_cart(cart)

        cart.version += 1

    state = cart_summary(db, user, cart)

    db.commit()

    return state