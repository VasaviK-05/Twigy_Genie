from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .auth import get_db, get_current_user
from .schemas import AddToCartRequest, UpdateCartRequest
from .cart import (
    add_to_cart,
    view_cart,
    update_cart,
    clear_cart
)


router = APIRouter(prefix="/api/cart", tags=["Cart"])


@router.get("")
def get_cart(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return view_cart(db, user)


@router.post("/items")
def add_item(
    data: AddToCartRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return add_to_cart(db, user, data)


@router.put("/items/{dish_id}")
def update_item(
    dish_id: str,
    data: UpdateCartRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return update_cart(
        db, user, dish_id, data.quantity
    )


@router.delete("")
def empty_cart(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return clear_cart(db, user)