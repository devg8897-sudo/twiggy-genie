"""Loads the dataset and searches it: city, opening hours, ETA, price, safety."""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .safety import unsafe_reason

DATA = Path(__file__).resolve().parent.parent / "data"
IST = timezone(timedelta(hours=5, minutes=30))
SPEED_KMH = 20      # assumed average rider speed
ROAD_FACTOR = 1.3   # roads are longer than a straight line


def load():
    def read(name):
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    return {r["id"]: r for r in read("restaurants.json")}, read("dishes.json")


def is_open(restaurant, now=None):
    if not restaurant["is_open"]:
        return False
    clock = (now or datetime.now(IST)).strftime("%H:%M")
    start, end = restaurant["open_hours"].split("-")
    if start < end:
        return start <= clock < end
    return clock >= start or clock < end  # runs past midnight


def city_centre(restaurants, city):
    """Fallback location until the user saves real coordinates."""
    points = [(r["lat"], r["lng"]) for r in restaurants.values() if r["city"] == city]
    if not points:
        raise ValueError(f"No restaurants in {city}")
    return tuple(sum(values) / len(points) for values in zip(*points))


def distance_km(a, b):
    """Haversine distance between two (lat, lng) points."""
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(h))


def eta_minutes(restaurant, dish, location):
    km = distance_km((restaurant["lat"], restaurant["lng"]), location) * ROAD_FACTOR
    return math.ceil(dish["prep_minutes"] + km / SPEED_KMH * 60)


def search_dishes(restaurants, dishes, *, city, diet, allergens, max_price=None,
                  max_eta=None, min_spice=None, location=None, now=None, limit=10):
    location = location or city_centre(restaurants, city)
    results = []
    for dish in dishes:
        place = restaurants[dish["restaurant_id"]]
        if place["city"] != city or not is_open(place, now):
            continue
        if unsafe_reason(diet, allergens, dish["veg_type"],
                         dish["jain_friendly"], dish["allergens"]):
            continue
        if max_price is not None and dish["price"] > max_price:
            continue
        if min_spice is not None and dish["spice_level"] < min_spice:
            continue
        eta = eta_minutes(place, dish, location)
        if max_eta is not None and eta > max_eta:
            continue
        results.append({**dish, "restaurant": place["name"], "eta_minutes": eta})
    results.sort(key=lambda d: (-d["rating"], d["price"], d["id"]))
    return results[:limit]
