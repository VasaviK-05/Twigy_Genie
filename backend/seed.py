
import json
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from backend.app.database import SessionLocal
from backend.app.models import Restaurant, Dish

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

ALLERGENS = {
    "dairy", "gluten", "soy", "peanut",
    "tree_nut", "egg", "shellfish"
}


def load_json(filename):
    with open(DATA_DIR / filename, encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    restaurant_ids = {r["id"] for r in restaurants}
    dish_ids = {d["id"] for d in dishes}

    if len(restaurants) != 120 or len(restaurant_ids) != 120:
        raise ValueError("Invalid restaurant dataset")

    if len(dishes) != 3000 or len(dish_ids) != 3000:
        raise ValueError("Invalid dish dataset")

    for dish in dishes:
        if dish["restaurant_id"] not in restaurant_ids:
            raise ValueError("Invalid restaurant reference")

        if not isinstance(dish["allergens"], list):
            raise ValueError("Invalid allergen data")

        if not set(dish["allergens"]).issubset(ALLERGENS):
            raise ValueError("Unknown allergen category")

    with SessionLocal.begin() as db:
        db.execute(
            insert(Restaurant).on_conflict_do_nothing(
                index_elements=["id"]
            ),
            restaurants
        )

        db.execute(
            insert(Dish).on_conflict_do_nothing(
                index_elements=["id"]
            ),
            dishes
        )

        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        if restaurant_count != 120 or dish_count != 3000:
            raise RuntimeError("Unexpected database record counts")

    print("Database seeding successful")
    print("Restaurants:", restaurant_count)
    print("Dishes:", dish_count)


if __name__ == "__main__":
    seed_database()
