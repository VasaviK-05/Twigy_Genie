
import os
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import User, Restaurant
from .schemas import RegisterRequest, LoginRequest, ProfileInput

router = APIRouter(prefix="/api")

JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is missing")

password_hasher = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def get_db():
    with SessionLocal() as db:
        yield db


def create_token(user_id):
    now = datetime.now(timezone.utc)

    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(hours=24),
            "iss": "twiggy-genie"
        },
        JWT_SECRET,
        algorithm="HS256"
    )


def resolve_token(token, db):
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"],
            issuer="twiggy-genie",
            options={"require": ["sub", "exp", "iat"]}
        )

        user_id = UUID(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(401, "User not found")

    return user


def get_current_user(
    credentials=Depends(bearer),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(401, "Authentication required")

    return resolve_token(credentials.credentials, db)


def city_coordinates(city, db):
    lat, lng = db.execute(
        select(
            func.avg(Restaurant.lat),
            func.avg(Restaurant.lng)
        ).where(Restaurant.city == city)
    ).one()

    if lat is None:
        raise HTTPException(400, "Unsupported city")

    return float(lat), float(lng)


@router.post("/auth/register", status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    estimated = data.lat is None

    if estimated:
        lat, lng = city_coordinates(data.city, db)
    else:
        lat, lng = data.lat, data.lng

    user = User(
        name=data.name,
        email=str(data.email).lower(),
        password_hash=password_hasher.hash(data.password),
        diet=data.diet,
        allergens=data.allergens,
        city=data.city,
        address=data.address,
        lat=lat,
        lng=lng,
        location_is_estimated=estimated,
        default_budget=data.budget
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Account could not be created")

    return {"token": create_token(user.id)}


@router.post("/auth/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(
        select(User).where(User.email == str(data.email).lower())
    )

    if (
        user is None
        or user.password_hash is None
        or not password_hasher.verify(data.password, user.password_hash)
    ):
        raise HTTPException(401, "Invalid email or password")

    return {"token": create_token(user.id)}


@router.get("/profile")
def profile(user: User = Depends(get_current_user)):
    return {
        "id": str(user.id),
        "name": user.name,
        "email": user.email,
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "address": user.address,
        "budget": user.default_budget,
        "location_is_estimated": user.location_is_estimated
    }


@router.post("/eval/token")
def evaluation_token(
    data: ProfileInput,
    db: Session = Depends(get_db)
):
    lat, lng = city_coordinates(data.city, db)

    user = User(
        name="Evaluation User",
        email=f"eval-{uuid4().hex}@example.invalid",
        password_hash=None,
        diet=data.diet,
        allergens=data.allergens,
        city=data.city,
        address="Estimated city location",
        lat=lat,
        lng=lng,
        location_is_estimated=True,
        default_budget=data.budget
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {"token": create_token(user.id)}
