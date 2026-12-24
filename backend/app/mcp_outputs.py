from typing import Any, Generic, TypeVar
from pydantic import BaseModel


T = TypeVar("T")


class ToolErrorDetails(BaseModel):
    status_code: int
    detail: str | dict[str, Any]


class ToolResponse(BaseModel, Generic[T]):
    ok: bool
    data: T | None = None
    error: ToolErrorDetails | None = None


class DishOutput(BaseModel):
    dish_id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    allergens: list[str]
    spice_level: int
    rating: float
    prep_minutes: int
    eta_minutes: int


class RestaurantOutput(BaseModel):
    restaurant_id: str
    name: str
    city: str
    cuisine: str
    rating: float
    distance_km: float
    is_open: bool


class RestaurantMatch(RestaurantOutput):
    dishes: list[DishOutput]
    min_price: int
    min_eta_minutes: int
    matching_dish_count: int


class SearchOutput(BaseModel):
    total_matches: int
    location_is_estimated: bool
    restaurants: list[RestaurantMatch]


class MenuOutput(BaseModel):
    restaurant: RestaurantOutput
    location_is_estimated: bool
    total_matches: int
    dishes: list[DishOutput]


class CartItemOutput(BaseModel):
    dish_id: str
    name: str
    price: int
    quantity: int
    line_total: int
    allowed: bool


class CartOutput(BaseModel):
    cart_id: str | None
    version: int
    restaurant_id: str | None
    items: list[CartItemOutput]
    total: int
    currency: str
    hard_budget: int | None
    profile_budget: int | None
    over_profile_budget: bool
    eligible: bool
    can_checkout: bool
    eta_minutes: int | None
    max_eta_minutes: int | None
    over_eta_limit: bool


class PreviewOutput(CartOutput):
    confirmation_id: str
    expires_at: str
    restaurant_name: str
    delivery_address: str
    requires_confirmation: bool
    requires_budget_approval: bool
    requires_second_confirmation: bool


class OrderItemOutput(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price: int
    line_total: int


class OrderOutput(BaseModel):
    order_id: str
    restaurant_id: str
    status: str
    total_price: int
    currency: str
    delivery_address: str
    eta_minutes: int
    created_at: str
    items: list[OrderItemOutput]


class SecondConfirmationOutput(BaseModel):
    status: str
    confirmation_id: str
    total: int
    message: str