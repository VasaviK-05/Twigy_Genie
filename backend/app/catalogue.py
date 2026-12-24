from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .auth import get_db, get_current_user
from .schemas import SearchRequest, CatalogueFilters
from .commerce import search_restaurants, get_menu


router = APIRouter(prefix="/api", tags=["Catalogue"])


@router.post("/restaurants/search")
def search(
    filters: SearchRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return search_restaurants(db, user, filters)


@router.post("/restaurants/{restaurant_id}/menu")
def menu(
    restaurant_id: str,
    filters: CatalogueFilters,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return get_menu(db, user, restaurant_id, filters)