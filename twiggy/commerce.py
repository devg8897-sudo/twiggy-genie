"""All business rules. The web API (and later MCP) call only these functions."""
import time

from sqlalchemy import text

from . import catalog, confirmation
from .db import CartItem, Confirmation, Dish, Order, Restaurant, Session, User
from .safety import unsafe_reason

STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
STAGE_SECONDS = 60  # simulator speed
MAX_QUANTITY = 50


class CommerceError(ValueError):
    pass


def as_dict(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def lock_user(session, user_id):
    """Locks the user's row, so their cart and order requests run one at a time."""
    return session.get(User, user_id, with_for_update=True)


def check_dish(user, dish, restaurant):
    reason = unsafe_reason(user.diet, user.allergens, dish.veg_type,
                           dish.jain_friendly, dish.allergens)
    if reason:
        raise CommerceError(f"{dish.name}: {reason}")
    if restaurant.city != user.city:
        raise CommerceError("This restaurant does not deliver to your city")
    if not catalog.is_open(as_dict(restaurant)):
        raise CommerceError("This restaurant is closed")


# ---- search ----

def search_dishes(user, restaurant_id=None, cuisine=None, min_rating=0,
                  veg_only=False, max_price=None, max_eta=None, min_spice=None, limit=20,
                  name=None):
    with Session() as session:
        query = session.query(Restaurant).filter(
            Restaurant.city == user.city, Restaurant.rating >= min_rating)
        if name:
            query = query.filter(Restaurant.name.ilike(f"%{name}%"))
        if restaurant_id:
            query = query.filter(Restaurant.id == restaurant_id)
        if cuisine:
            query = query.filter(Restaurant.cuisine.ilike(cuisine))
        places = {r.id: as_dict(r) for r in query}
        dishes = [as_dict(d) for d in
                  session.query(Dish).filter(Dish.restaurant_id.in_(places))]
        location = user_location(session, user) if places else None
    if not places:
        return []
    if veg_only:
        dishes = [d for d in dishes if d["veg_type"] == "veg"]
    return catalog.search_dishes(
        places, dishes, city=user.city, diet=user.diet, allergens=user.allergens,
        max_price=max_price, max_eta=max_eta, min_spice=min_spice, limit=limit,
        location=location)


def search_restaurants(user, **filters):
    found = {}
    for dish in search_dishes(user, limit=None, **filters):
        found.setdefault(dish["restaurant_id"], {
            "id": dish["restaurant_id"], "name": dish["restaurant"],
            "eta_minutes": dish["eta_minutes"], "sample_dish": dish["name"]})
    return list(found.values())[:10]


def restaurant_details(user, restaurant_id):
    """No description: it is untrusted text that may hold injected instructions."""
    with Session() as session:
        place = session.get(Restaurant, restaurant_id)
        if not place or place.city != user.city:
            raise CommerceError("Restaurant not found")
        data = as_dict(place)
    keys = ["id", "name", "city", "cuisine", "rating", "open_hours", "price_band"]
    return {**{k: data[k] for k in keys}, "is_open_now": catalog.is_open(data)}


# ---- cart ----

def read_cart(session, user):
    rows = (session.query(CartItem, Dish).join(Dish, Dish.id == CartItem.dish_id)
            .filter(CartItem.user_id == user.id).order_by(CartItem.id).all())
    items = [{"dish_id": d.id, "name": d.name, "quantity": c.quantity,
              "price": d.price} for c, d in rows]
    restaurant_id = rows[0][1].restaurant_id if rows else None
    return {"restaurant_id": restaurant_id, "items": items,
            "total": sum(i["price"] * i["quantity"] for i in items)}


def view_cart(user):
    with Session() as session:
        return read_cart(session, user)


def set_quantity(user, dish_id, quantity, add=False):
    """add=True increases the quantity. Otherwise it is replaced; 0 removes."""
    with Session.begin() as session:
        user = lock_user(session, user.id)
        row = session.query(CartItem).filter_by(user_id=user.id, dish_id=dish_id).first()
        if add:
            if quantity < 1:
                raise CommerceError("Quantity must be at least 1")
            quantity += row.quantity if row else 0
        if not 0 <= quantity <= MAX_QUANTITY:
            raise CommerceError(f"Quantity must be from 0 to {MAX_QUANTITY}")
        if quantity == 0:
            if row:
                session.delete(row)
        else:
            dish = session.get(Dish, dish_id)
            if not dish:
                raise CommerceError("Dish not found")
            check_dish(user, dish, session.get(Restaurant, dish.restaurant_id))
            current = read_cart(session, user)["restaurant_id"]
            if current and current != dish.restaurant_id:
                raise CommerceError("Your cart has another restaurant's food. Empty it first")
            if row:
                row.quantity = quantity
            else:
                session.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=quantity))
        # Any cart change cancels earlier confirmation IDs.
        session.query(Confirmation).filter_by(user_id=user.id).delete()
        session.flush()
        return read_cart(session, user)


# ---- orders ----

class SqlRunner:
    """Lets confirmation.py run its SQL through SQLAlchemy."""
    def __init__(self, session):
        self.session = session

    def execute(self, sql, params):
        return self.session.execute(text(sql), params)


def checked_cart(session, user):
    """Re-runs every safety check on the whole cart."""
    cart = read_cart(session, user)
    if not cart["items"]:
        raise CommerceError("Your cart is empty")
    restaurant = session.get(Restaurant, cart["restaurant_id"])
    dishes = [session.get(Dish, i["dish_id"]) for i in cart["items"]]
    for dish in dishes:
        check_dish(user, dish, restaurant)
    cart["restaurant"] = restaurant.name
    cart["eta_minutes"] = catalog.eta_minutes(
        as_dict(restaurant), {"prep_minutes": max(d.prep_minutes for d in dishes)},
        user_location(session, user))
    cart["over_budget"] = cart["total"] > user.budget
    cart["needs_extra_confirmation"] = cart["over_budget"] or cart["total"] > 2000
    return cart


def user_location(session, user):
    """The saved delivery point, or the city centre if there is none."""
    if user.lat is not None and user.lng is not None:
        return (user.lat, user.lng)
    places = {r.id: as_dict(r) for r in session.query(Restaurant).filter_by(city=user.city)}
    return catalog.city_centre(places, user.city)


def hash_items(cart):
    return [(i["dish_id"], i["quantity"], i["price"] * 100) for i in cart["items"]]


def preview_order(user):
    with Session.begin() as session:
        user = lock_user(session, user.id)
        cart = checked_cart(session, user)
        cart["confirmation_id"] = confirmation.issue(
            SqlRunner(session), user.id, cart["restaurant_id"], hash_items(cart))
        return cart


def place_order(user, confirmation_id, extra_confirmed=False):
    with Session.begin() as session:
        user = lock_user(session, user.id)
        cart = checked_cart(session, user)
        if cart["needs_extra_confirmation"] and not extra_confirmed:
            raise CommerceError("Over budget or above Rs 2000: ask the user to confirm again")
        try:
            confirmation.consume(
                SqlRunner(session), confirmation_id, user.id, cart["restaurant_id"],
                hash_items(cart), high_value_ok=extra_confirmed)
        except ValueError as error:
            raise CommerceError(str(error))
        order = Order(user_id=user.id, restaurant_id=cart["restaurant_id"],
                      items=cart["items"], total=cart["total"], created_at=time.time())
        session.add(order)
        session.query(CartItem).filter_by(user_id=user.id).delete()
        session.flush()
        return as_dict(order)


def find_order(session, user, order_id=None):
    lock_user(session, user.id)

    query = session.query(Order).filter_by(user_id=user.id)

    if order_id is not None:
        query = query.filter_by(id=order_id)

    order = query.order_by(
        Order.created_at.desc(),
        Order.id.desc()
    ).first()

    if not order:
        raise CommerceError("Order not found")

    if order.status != "CANCELLED":
        step = int((time.time() - order.created_at) // STAGE_SECONDS)
        order.status = STAGES[min(step, len(STAGES) - 1)]

    return order

def track_order(user, order_id=None):
    with Session.begin() as session:
        return as_dict(find_order(session, user, order_id))

def cancel_order(user, order_id):
    with Session.begin() as session:
        order = find_order(session, user, order_id)
        if order.status not in ("PLACED", "ACCEPTED"):
            raise CommerceError(f"Cannot cancel an order that is {order.status}")
        order.status = "CANCELLED"
        return as_dict(order)
