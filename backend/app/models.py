
from decimal import Decimal

from sqlalchemy import (
    String, Text, Float, Numeric, Integer, Boolean,
    ForeignKey, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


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
