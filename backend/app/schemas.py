
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, model_validator

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

City = Literal[
    "Bengaluru", "Mumbai", "Delhi",
    "Hyderabad", "Chennai", "Pune"
]

Allergen = Literal[
    "dairy", "gluten", "soy", "peanut",
    "tree_nut", "egg", "shellfish"
]


class ProfileInput(BaseModel):
    diet: Diet
    allergens: list[Allergen] = Field(default_factory=list)
    city: City
    budget: int | None = Field(default=None, gt=0)


class RegisterRequest(ProfileInput):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    address: str = Field(min_length=1, max_length=250)

    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide both latitude and longitude")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
class CatalogueFilters(BaseModel):
    restaurant_name: str | None = None
    dish_name: str | None = None
    cuisine: str | None = None
    diet: Diet | None = None

    exclude_allergens: list[Allergen] = Field(
        default_factory=list
    )
    min_spice: int | None = Field(default=None, ge=0, le=5)

    max_price: int | None = Field(default=None, gt=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)

    max_spice: int | None = Field(default=None, ge=0, le=5)
    max_eta_minutes: int | None = Field(default=None, gt=0)


class SearchRequest(CatalogueFilters):
    sort_by: Literal["rating", "price", "eta"] = "rating"
    limit: int = Field(default=10, ge=1, le=20)
class AddToCartRequest(BaseModel):
    dish_id: str

    quantity: int = Field(
        default=1, ge=1, le=50, strict=True
    )

    hard_budget: int | None = Field(default=None, gt=0)

    diet: Diet | None = None

    exclude_allergens: list[Allergen] = Field(
        default_factory=list
    )
    max_eta_minutes: int | None = Field(default=None, gt=0)


class UpdateCartRequest(BaseModel):
    quantity: int = Field(ge=0, le=50, strict=True)


class PlaceOrderRequest(BaseModel):
    confirmation_id: UUID

    approve_over_budget: bool = Field(
        default=False, strict=True
    )

    confirm_high_value: bool = Field(
        default=False, strict=True
    )