"""Single-use confirmation IDs, stored in the database."""
import hashlib
import json
import secrets
import time

TTL_SECONDS = 300
HIGH_VALUE_PAISE = 2000 * 100

SCHEMA = """CREATE TABLE IF NOT EXISTS confirmations (
    id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, cart_hash TEXT NOT NULL,
    expires_at REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0)"""


def fingerprint(restaurant_id, items):
    """items = [(dish_id, quantity, unit_price_paise), ...]"""
    text = json.dumps([restaurant_id, sorted(items)])
    return hashlib.sha256(text.encode()).hexdigest()


def total_paise(items):
    return sum(quantity * price for _, quantity, price in items)


def issue(db, user_id, restaurant_id, items, now=None):
    """Called by preview_order, after the safety checks pass."""
    now = time.time() if now is None else now
    confirmation_id = secrets.token_urlsafe(24)

    db.execute(
        "INSERT INTO confirmations (id, user_id, cart_hash, expires_at, used) "
        "VALUES (:id, :user, :hash, :expires, :used)",
        {
            "id": confirmation_id,
            "user": user_id,
            "hash": fingerprint(restaurant_id, items),
            "expires": now + TTL_SECONDS,
            "used": 0,
        },
    )

    return confirmation_id


def consume(db, confirmation_id, user_id, restaurant_id, items,
            high_value_ok=False, now=None):
    """Called by place_order, in the same transaction that creates the order."""
    now = time.time() if now is None else now
    if total_paise(items) > HIGH_VALUE_PAISE and not high_value_ok:
        raise ValueError("Total is above Rs 2000: ask the user to confirm again")
    # One UPDATE both checks and marks the ID, so two requests cannot both win.
    cursor = db.execute(
        "UPDATE confirmations SET used = 1 WHERE id = :id AND user_id = :user "
        "AND cart_hash = :hash AND expires_at > :now AND used = 0",
        {"id": confirmation_id, "user": user_id,
         "hash": fingerprint(restaurant_id, items), "now": now},
    )
    if cursor.rowcount != 1:
        raise ValueError("Confirmation is invalid, expired or already used")
