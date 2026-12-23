
from typing import Literal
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
