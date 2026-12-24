from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .auth import get_db, get_current_user
from .schemas import PlaceOrderRequest
from .orders import (
    preview_order,
    place_order,
    track_order,
    cancel_order
)


router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post("/preview")
def preview(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return preview_order(db, user)


@router.post("/place")
def place(
    data: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return place_order(db, user, data)


@router.get("/{order_id}")
def track(
    order_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return track_order(db, user, order_id)


@router.post("/{order_id}/cancel")
def cancel(
    order_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return cancel_order(db, user, order_id)