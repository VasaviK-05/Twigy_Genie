
from decimal import Decimal
from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import Uuid, TIMESTAMP, func

from sqlalchemy import (
    String, Text, Float, Numeric, Integer, Boolean,
    ForeignKey, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from sqlalchemy.dialects.postgresql import JSONB


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(String(4), primary_key=True)
    name: Mapped[str] = mapped_column(String)
    city: Mapped[str] = mapped_column(String)
    cuisine: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text)
    lat: Mapped[float] = mapped_column(Float(53))
    lng: Mapped[float] = mapped_column(Float(53))
    rating: Mapped[Decimal] = mapped_column(Numeric(2, 1))
    open_hours: Mapped[str] = mapped_column(String)
    is_open: Mapped[bool] = mapped_column(Boolean)
    price_band: Mapped[int] = mapped_column(Integer)

    __table_args__ = (
        CheckConstraint("rating BETWEEN 0 AND 5"),
        CheckConstraint("lat BETWEEN -90 AND 90"),
        CheckConstraint("lng BETWEEN -180 AND 180"),
        CheckConstraint("price_band BETWEEN 1 AND 4"),
        Index("ix_restaurant_city_cuisine", "city", "cuisine"),
    )

class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(String(5), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(
        ForeignKey("restaurants.id"), index=True
    )
    name: Mapped[str] = mapped_column(String)
    veg_type: Mapped[str] = mapped_column(String)
    jain_friendly: Mapped[bool] = mapped_column(Boolean)
    spice_level: Mapped[int] = mapped_column(Integer)
    allergens: Mapped[list[str]] = mapped_column(ARRAY(Text))
    price: Mapped[int] = mapped_column(Integer)
    prep_minutes: Mapped[int] = mapped_column(Integer)
    rating: Mapped[Decimal] = mapped_column(Numeric(2, 1))

    __table_args__ = (
        CheckConstraint("veg_type IN ('veg', 'egg', 'nonveg')"),
        CheckConstraint("NOT jain_friendly OR veg_type = 'veg'"),
        CheckConstraint("spice_level BETWEEN 0 AND 5"),
        CheckConstraint("price > 0"),
        CheckConstraint("prep_minutes > 0"),
        CheckConstraint("rating BETWEEN 0 AND 5"),
    )

class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4
    )
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String, unique=True)
    password_hash: Mapped[str | None] = mapped_column(String)

    diet: Mapped[str] = mapped_column(String)
    allergens: Mapped[list[str]] = mapped_column(ARRAY(Text))
    city: Mapped[str] = mapped_column(String)
    address: Mapped[str] = mapped_column(Text)
    lat: Mapped[float] = mapped_column(Float(53))
    lng: Mapped[float] = mapped_column(Float(53))
    location_is_estimated: Mapped[bool] = mapped_column(Boolean)
    default_budget: Mapped[int | None] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("diet IN ('veg', 'jain', 'eggetarian', 'nonveg')"),
        CheckConstraint("default_budget > 0"),
        CheckConstraint("lat BETWEEN -90 AND 90"),
        CheckConstraint("lng BETWEEN -180 AND 180"),
    )
class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"), unique=True
    )

    restaurant_id: Mapped[str | None] = mapped_column(
        ForeignKey("restaurants.id")
    )

    version: Mapped[int] = mapped_column(Integer, default=0)

    hard_budget: Mapped[int | None] = mapped_column(Integer)

    max_eta_minutes: Mapped[int | None] = mapped_column(Integer)

    requested_diet: Mapped[str | None] = mapped_column(String)

    excluded_allergens: Mapped[list[str]] = mapped_column(
        ARRAY(Text), default=list
    )

    __table_args__ = (
        CheckConstraint("version >= 0"),
        CheckConstraint("hard_budget > 0"),
        CheckConstraint("max_eta_minutes > 0"),
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    cart_id: Mapped[UUID] = mapped_column(
        ForeignKey("carts.id", ondelete="CASCADE"),
        primary_key=True
    )

    dish_id: Mapped[str] = mapped_column(
        ForeignKey("dishes.id"),
        primary_key=True
    )

    quantity: Mapped[int] = mapped_column(Integer)

    __table_args__ = (
        CheckConstraint("quantity BETWEEN 1 AND 50"),
    )
max_eta_minutes: Mapped[int | None] = mapped_column(Integer)
class OrderPreview(Base):
    __tablename__ = "order_previews"

    confirmation_id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"), index=True
    )

    cart_id: Mapped[UUID] = mapped_column(
        ForeignKey("carts.id")
    )

    cart_version: Mapped[int] = mapped_column(Integer)

    total_price: Mapped[int] = mapped_column(Integer)

    snapshot: Mapped[dict] = mapped_column(JSONB)

    expires_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True)
    )

    consumed_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True)
    )

    first_confirmed_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True)
    )

    high_value_ack_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True)
    )

    __table_args__ = (
        CheckConstraint("total_price > 0"),
    )
class Order(Base):
    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"), index=True
    )

    restaurant_id: Mapped[str] = mapped_column(
        ForeignKey("restaurants.id")
    )

    confirmation_id: Mapped[UUID] = mapped_column(
        ForeignKey("order_previews.confirmation_id"),
        unique=True
    )

    total_price: Mapped[int] = mapped_column(Integer)

    status: Mapped[str] = mapped_column(String)

    delivery_address: Mapped[str] = mapped_column(Text)

    eta_minutes: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )

    next_transition_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True)
    )

    __table_args__ = (
        CheckConstraint("total_price > 0"),
        CheckConstraint("eta_minutes > 0"),
        CheckConstraint(
            "status IN ('PLACED', 'ACCEPTED', 'PREPARING', "
            "'OUT_FOR_DELIVERY', 'DELIVERED', 'CANCELLED')"
        ),
    )
class OrderItem(Base):
    __tablename__ = "order_items"

    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id"), primary_key=True
    )

    dish_id: Mapped[str] = mapped_column(
        ForeignKey("dishes.id"), primary_key=True
    )

    dish_name: Mapped[str] = mapped_column(String)

    quantity: Mapped[int] = mapped_column(Integer)

    unit_price: Mapped[int] = mapped_column(Integer)

    __table_args__ = (
        CheckConstraint("quantity > 0"),
        CheckConstraint("unit_price > 0"),
    )
