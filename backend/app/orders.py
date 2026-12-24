from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select, delete

from .models import (
    Restaurant, CartItem, OrderPreview,
    Order, OrderItem
)

from .cart import (
    get_user_cart,
    cart_summary,
    validate_cart,
    reset_cart
)


HIGH_VALUE_THRESHOLD = 2000
CONFIRMATION_EXPIRY_MINUTES = 5
def build_snapshot(db, user, cart):

    state = cart_summary(db, user, cart)

    if not state["items"]:
        raise HTTPException(409, "Cart is empty")

    validate_cart(state)

    restaurant = db.get(Restaurant, cart.restaurant_id)

    return {
        "cart": state,
        "restaurant_name": restaurant.name,
        "delivery_address": user.address,
        "city": user.city,
        "lat": user.lat,
        "lng": user.lng,
        "profile_diet": user.diet,
        "profile_allergens": sorted(user.allergens),
        "requested_diet": cart.requested_diet,
        "excluded_allergens": sorted(cart.excluded_allergens),
        "location_is_estimated": user.location_is_estimated
    }
def preview_order(db, user):

    cart = get_user_cart(db, user)

    if cart is None:
        raise HTTPException(409, "Cart is empty")

    db.refresh(user)

    snapshot = build_snapshot(db, user, cart)

    state = snapshot["cart"]

    expiry = datetime.now(timezone.utc) + timedelta(
        minutes=CONFIRMATION_EXPIRY_MINUTES
    )

    preview = OrderPreview(
        user_id=user.id,
        cart_id=cart.id,
        cart_version=cart.version,
        total_price=state["total"],
        snapshot=snapshot,
        expires_at=expiry
    )

    db.add(preview)
    db.flush()

    result = {
        "confirmation_id": str(preview.confirmation_id),
        "expires_at": expiry.isoformat(),
        "restaurant_name": snapshot["restaurant_name"],
        "delivery_address": user.address,
        "requires_confirmation": True,
        "requires_budget_approval": state["over_profile_budget"],
        "requires_second_confirmation": (
            state["total"] > HIGH_VALUE_THRESHOLD
        ),
        **state
    }

    db.commit()

    return result
def order_response(db, order):

    items = db.scalars(
        select(OrderItem)
        .where(OrderItem.order_id == order.id)
        .order_by(OrderItem.dish_id)
    ).all()

    return {
        "order_id": str(order.id),
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "total_price": order.total_price,
        "currency": "INR",
        "delivery_address": order.delivery_address,
        "eta_minutes": order.eta_minutes,
        "created_at": order.created_at.isoformat(),
        "items": [
            {
                "dish_id": item.dish_id,
                "name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.quantity * item.unit_price
            }
            for item in items
        ]
    }
def place_order(db, user, data):

    cart = get_user_cart(db, user)

    db.refresh(user)

    preview = db.scalar(
        select(OrderPreview)
        .where(
            OrderPreview.confirmation_id == data.confirmation_id,
            OrderPreview.user_id == user.id
        )
        .with_for_update()
    )

    if preview is None:
        raise HTTPException(404, "Invalid confirmation ID")

    now = datetime.now(timezone.utc)

    if preview.consumed_at is not None:
        raise HTTPException(409, "Confirmation already consumed")

    if preview.expires_at <= now:
        raise HTTPException(409, "Confirmation expired")

    if (
        cart is None
        or cart.id != preview.cart_id
        or cart.version != preview.cart_version
    ):
        raise HTTPException(
            409, "Cart changed. Generate a new preview"
        )

    snapshot = build_snapshot(db, user, cart)

    if snapshot != preview.snapshot:
        raise HTTPException(
            409, "Order details changed. Generate a new preview"
        )

    state = snapshot["cart"]

    if (
        state["over_profile_budget"]
        and not data.approve_over_budget
    ):
        raise HTTPException(
            409,
            detail={
                "code": "BUDGET_APPROVAL_REQUIRED",
                "total": state["total"],
                "profile_budget": user.default_budget
            }
        )

    if state["total"] > HIGH_VALUE_THRESHOLD:

        if preview.first_confirmed_at is None:

            preview.first_confirmed_at = now

            db.commit()

            return {
                "status": "SECOND_CONFIRMATION_REQUIRED",
                "confirmation_id": str(data.confirmation_id),
                "total": state["total"],
                "message": "Order exceeds Rs. 2000. Confirm again."
            }

        if not data.confirm_high_value:
            return {
                "status": "SECOND_CONFIRMATION_REQUIRED",
                "confirmation_id": str(data.confirmation_id),
                "total": state["total"],
                "message": "Additional confirmation required."
            }

        preview.high_value_ack_at = now

    order = Order(
        user_id=user.id,
        restaurant_id=cart.restaurant_id,
        confirmation_id=preview.confirmation_id,
        total_price=state["total"],
        status="PLACED",
        delivery_address=user.address,
        eta_minutes=state["eta_minutes"],
        created_at=now,
        updated_at=now,
        next_transition_at=now + timedelta(seconds=15)
    )

    db.add(order)
    db.flush()

    for item in state["items"]:
        db.add(OrderItem(
            order_id=order.id,
            dish_id=item["dish_id"],
            dish_name=item["name"],
            quantity=item["quantity"],
            unit_price=item["price"]
        ))

    preview.consumed_at = now

    db.execute(
        delete(CartItem)
        .where(CartItem.cart_id == cart.id)
    )

    reset_cart(cart)

    cart.version += 1

    db.flush()

    result = order_response(db, order)

    db.commit()

    return result
TRANSITIONS = {
    "PLACED": ("ACCEPTED", 15),
    "ACCEPTED": ("PREPARING", 30),
    "PREPARING": ("OUT_FOR_DELIVERY", 60),
    "OUT_FOR_DELIVERY": ("DELIVERED", None)
}


def advance_order(order):

    now = datetime.now(timezone.utc)

    while (
        order.next_transition_at is not None
        and order.next_transition_at <= now
        and order.status in TRANSITIONS
    ):

        previous_transition = order.next_transition_at

        next_status, delay = TRANSITIONS[order.status]

        order.status = next_status
        order.updated_at = previous_transition

        order.next_transition_at = (
            previous_transition + timedelta(seconds=delay)
            if delay is not None
            else None
        )


def get_owned_order(db, user, order_id):

    order = db.scalar(
        select(Order)
        .where(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .with_for_update()
    )

    if order is None:
        raise HTTPException(404, "Order not found")

    return order


def track_order(db, user, order_id):

    order = get_owned_order(db, user, order_id)

    advance_order(order)

    result = order_response(db, order)

    db.commit()

    return result
def cancel_order(db, user, order_id):

    order = get_owned_order(db, user, order_id)

    advance_order(order)

    if order.status == "CANCELLED":
        result = order_response(db, order)
        db.commit()
        return result

    if order.status not in (
        "PLACED", "ACCEPTED", "PREPARING"
    ):
        db.commit()
        raise HTTPException(
            409, "Order can no longer be cancelled"
        )

    order.status = "CANCELLED"
    order.updated_at = datetime.now(timezone.utc)
    order.next_transition_at = None

    result = order_response(db, order)

    db.commit()

    return result
