from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, StrictBool

from .auth import bearer, get_current_user
from .genie import run_genie, confirm_order


router = APIRouter(
    prefix="/api/genie",
    tags=["Genie"]
)


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=2000
    )


class ConfirmRequest(BaseModel):

    confirmation_id: UUID
    confirmed: StrictBool
    approve_over_budget: StrictBool = False
    second_confirmation: StrictBool = False


@router.post("/chat")
async def chat(
    data: ChatRequest,
    user=Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer)
):

    profile = {
        "city": user.city,
        "diet": user.diet,
        "allergens": user.allergens,
        "default_budget": user.default_budget
    }

    return await run_genie(
        user_id=str(user.id),
        token=credentials.credentials,
        profile=profile,
        message=data.message
    )


@router.post("/confirm")
async def confirm(
    data: ConfirmRequest,
    user=Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer)
):

    if not data.confirmed:

        raise HTTPException(
            status_code=400,
            detail="Explicit confirmation is required."
        )

    return await confirm_order(
        user_id=str(user.id),
        token=credentials.credentials,
        confirmation_id=data.confirmation_id,
        approved_budget=data.approve_over_budget,
        second_confirmation=data.second_confirmation
    )