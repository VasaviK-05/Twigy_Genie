import math

from fastapi import HTTPException
from sqlalchemy import select

from .models import Restaurant, Dish
def matches_diet(dish, diet):
    if diet == "jain":
        return dish.veg_type == "veg" and dish.jain_friendly

    if diet == "veg":
        return dish.veg_type == "veg"

    if diet == "eggetarian":
        return dish.veg_type in ("veg", "egg")

    if diet == "nonveg":
        return True

    return False


def dish_allowed(user, dish, requested_diet=None,
                 exclude_allergens=()):

    if not matches_diet(dish, user.diet):
        return False

    if requested_diet:
        if not matches_diet(dish, requested_diet):
            return False

    blocked_allergens = (
        set(user.allergens) | set(exclude_allergens)
    )

    if blocked_allergens.intersection(dish.allergens):
        return False

    return True
def calculate_distance(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(
        math.radians, [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlng / 2) ** 2
    )

    return 6371 * 2 * math.asin(
        math.sqrt(min(1, max(0, a)))
    )


def calculate_eta(distance, prep_minutes):
    travel_minutes = (distance / 20) * 60

    return math.ceil(
        prep_minutes + travel_minutes + 5
    )
def matching_rows(db, user, filters, restaurant_id=None):
    statement = (
        select(Restaurant, Dish)
        .join(Dish, Dish.restaurant_id == Restaurant.id)
        .where(
            Restaurant.city == user.city,
            Restaurant.is_open.is_(True)
        )
    )

    if restaurant_id:
        statement = statement.where(
            Restaurant.id == restaurant_id
        )

    results = []

    for restaurant, dish in db.execute(statement):

        if filters.restaurant_name:
            if filters.restaurant_name.casefold() not in restaurant.name.casefold():
                continue

        if filters.dish_name:
            if filters.dish_name.casefold() not in dish.name.casefold():
                continue

        if filters.cuisine:
            if filters.cuisine.casefold() not in restaurant.cuisine.casefold():
                continue

        if not dish_allowed(
            user,
            dish,
            filters.diet,
            filters.exclude_allergens
        ):
            continue

        if filters.max_price is not None:
            if dish.price > filters.max_price:
                continue

        if filters.min_rating is not None:
            if float(restaurant.rating) < filters.min_rating:
                continue

        if filters.max_spice is not None:
            if dish.spice_level > filters.max_spice:
                continue
        if filters.min_spice is not None:
            if dish.spice_level < filters.min_spice:
                continue

        distance = calculate_distance(
            user.lat, user.lng,
            restaurant.lat, restaurant.lng
        )

        eta = calculate_eta(distance, dish.prep_minutes)

        if filters.max_eta_minutes is not None:
            if eta > filters.max_eta_minutes:
                continue

        results.append((restaurant, dish, distance, eta))

    return results
def restaurant_details(restaurant, distance):
    return {
        "restaurant_id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "rating": float(restaurant.rating),
        "distance_km": round(distance, 2),
        "is_open": restaurant.is_open
    }


def dish_details(dish, eta):
    return {
        "dish_id": dish.id,
        "name": dish.name,
        "price": dish.price,
        "veg_type": dish.veg_type,
        "jain_friendly": dish.jain_friendly,
        "allergens": dish.allergens,
        "spice_level": dish.spice_level,
        "rating": float(dish.rating),
        "prep_minutes": dish.prep_minutes,
        "eta_minutes": eta
    }
def search_restaurants(db, user, filters):
    groups = {}

    for restaurant, dish, distance, eta in matching_rows(
        db, user, filters
    ):
        if restaurant.id not in groups:
            groups[restaurant.id] = restaurant_details(
                restaurant, distance
            )
            groups[restaurant.id]["dishes"] = []

        groups[restaurant.id]["dishes"].append(
            dish_details(dish, eta)
        )

    results = list(groups.values())

    for restaurant in results:
        dishes = restaurant["dishes"]

        restaurant["min_price"] = min(
            d["price"] for d in dishes
        )

        restaurant["min_eta_minutes"] = min(
            d["eta_minutes"] for d in dishes
        )

        restaurant["matching_dish_count"] = len(dishes)

        if filters.sort_by == "eta":
            dishes.sort(key=lambda d: (
                d["eta_minutes"], d["price"], d["dish_id"]
            ))
        elif filters.sort_by == "rating":
            dishes.sort(key=lambda d: (
                -d["rating"], d["price"], d["dish_id"]
            ))
        else:
            dishes.sort(key=lambda d: (
                d["price"], d["dish_id"]
            ))

        restaurant["dishes"] = dishes[:5]

    if filters.sort_by == "price":
        results.sort(key=lambda r: (
            r["min_price"], r["restaurant_id"]
        ))
    elif filters.sort_by == "eta":
        results.sort(key=lambda r: (
            r["min_eta_minutes"], r["restaurant_id"]
        ))
    else:
        results.sort(key=lambda r: (
            -r["rating"], r["restaurant_id"]
        ))

    return {
        "total_matches": len(results),
        "location_is_estimated": user.location_is_estimated,
        "restaurants": results[:filters.limit]
    }
def get_menu(db, user, restaurant_id, filters):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None or restaurant.city != user.city:
        raise HTTPException(404, "Restaurant not found")

    if not restaurant.is_open:
        raise HTTPException(409, "Restaurant is closed")

    distance = calculate_distance(
        user.lat, user.lng,
        restaurant.lat, restaurant.lng
    )

    dishes = [
        dish_details(dish, eta)
        for _, dish, _, eta in matching_rows(
            db, user, filters, restaurant_id
        )
    ]

    dishes.sort(key=lambda d: (d["price"], d["dish_id"]))

    return {
        "restaurant": restaurant_details(
            restaurant, distance
        ),
        "location_is_estimated": user.location_is_estimated,
        "total_matches": len(dishes),
        "dishes": dishes
    }