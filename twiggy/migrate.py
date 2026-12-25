"""Adds the lat/lng columns to an existing users table. Safe to run twice."""
from sqlalchemy import inspect, text

from .db import engine

have = {column["name"] for column in inspect(engine).get_columns("users")}
with engine.begin() as connection:
    for name in ("lat", "lng"):
        if name not in have:
            connection.execute(text(f"ALTER TABLE users ADD COLUMN {name} DOUBLE PRECISION"))
            print("Added", name)
print("Database is up to date")
