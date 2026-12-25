"""Web API: accounts, profile and evaluation tokens."""
import logging
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from . import agent, commerce
from .auth import check_password, hash_password, hash_token
from .db import Base, Session, User, engine
from .mcp_server import mcp, mcp_app, user_for_header
from .safety import normalise

Base.metadata.create_all(engine)


@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)
bearer = HTTPBearer()


class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]
    budget: int = Field(500, gt=0)
    address: str = ""
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)


class Login(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)


class Signup(Login):
    profile: Profile


def new_token(user: User) -> dict:
    token = secrets.token_urlsafe(32)
    user.token_hash = hash_token(token)
    return {"token": token}


def create_user(profile: Profile, **login) -> dict:
    data = profile.model_dump()
    data["allergens"] = [normalise(a) for a in data["allergens"]]
    with Session.begin() as session:
        user = User(**data, **login)
        session.add(user)
        return new_token(user)


def current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> User:
    with Session() as session:
        user = session.query(User).filter_by(token_hash=hash_token(creds.credentials)).first()
    if not user:
        raise HTTPException(401, "Invalid token")
    return user


@app.post("/api/eval/token")
def eval_token(profile: Profile):
    return create_user(profile)


@app.post("/api/signup")
def signup(body: Signup):
    try:
        return create_user(body.profile, email=body.email.lower(),
                           password_hash=hash_password(body.password))
    except IntegrityError:
        raise HTTPException(409, "Email already registered")


@app.post("/api/login")
def login(body: Login):
    with Session.begin() as session:
        user = session.query(User).filter_by(email=body.email.lower()).first()
        if not user or not check_password(body.password, user.password_hash):
            raise HTTPException(401, "Wrong email or password")
        return new_token(user)  # a new login replaces the old token


@app.get("/api/profile", response_model=Profile)
def get_profile(user: User = Depends(current_user)):
    return Profile.model_validate(user, from_attributes=True)


@app.put("/api/profile", response_model=Profile)
def update_profile(profile: Profile, user: User = Depends(current_user)):
    profile.allergens = [normalise(a) for a in profile.allergens]
    with Session.begin() as session:
        for key, value in profile.model_dump().items():
            setattr(session.get(User, user.id), key, value)
    return profile


# ---- commerce endpoints ----

@app.exception_handler(commerce.CommerceError)
def commerce_error(request, error):
    return JSONResponse({"detail": str(error)}, status_code=400)


class Quantity(BaseModel):
    quantity: int


class CartAdd(Quantity):
    dish_id: str


class PlaceOrder(BaseModel):
    confirmation_id: str
    extra_confirmed: bool = False


@app.get("/api/restaurants")
def restaurants(cuisine: str | None = None, min_rating: float = 0, veg_only: bool = False,
                max_price: int | None = None, max_eta: int | None = None,
                user: User = Depends(current_user)):
    return commerce.search_restaurants(
        user, cuisine=cuisine, min_rating=min_rating, veg_only=veg_only,
        max_price=max_price, max_eta=max_eta)


@app.get("/api/restaurants/{restaurant_id}")
def details(restaurant_id: str, user: User = Depends(current_user)):
    return commerce.restaurant_details(user, restaurant_id)


@app.get("/api/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, max_price: int | None = None, min_spice: int | None = None,
         user: User = Depends(current_user)):
    return commerce.search_dishes(user, restaurant_id=restaurant_id,
                                  max_price=max_price, min_spice=min_spice, limit=25)


@app.get("/api/cart")
def cart(user: User = Depends(current_user)):
    return commerce.view_cart(user)


@app.post("/api/cart/items")
def add_item(body: CartAdd, user: User = Depends(current_user)):
    return commerce.set_quantity(user, body.dish_id, body.quantity, add=True)


@app.put("/api/cart/items/{dish_id}")
def update_item(dish_id: str, body: Quantity, user: User = Depends(current_user)):
    return commerce.set_quantity(user, dish_id, body.quantity)


@app.delete("/api/cart/items/{dish_id}")
def remove_item(dish_id: str, user: User = Depends(current_user)):
    return commerce.set_quantity(user, dish_id, 0)


@app.post("/api/cart/preview")
def preview(user: User = Depends(current_user)):
    return commerce.preview_order(user)


@app.post("/api/orders")
def place(body: PlaceOrder, user: User = Depends(current_user)):
    return commerce.place_order(user, body.confirmation_id, body.extra_confirmed)


@app.get("/api/orders/{order_id}")
def track(order_id: int, user: User = Depends(current_user)):
    return commerce.track_order(user, order_id)


@app.post("/api/orders/{order_id}/cancel")
def cancel(order_id: int, user: User = Depends(current_user)):
    return commerce.cancel_order(user, order_id)


# ---- Genie chat ----

class Message(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@app.post("/api/chat")
def chat(body: Message, user: User = Depends(current_user),
         creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        return agent.chat(user.id, creds.credentials, body.message)
    except Exception:
        logging.exception("Chat failed")
        raise HTTPException(502, "Genie is unavailable. Please try again")


@app.post("/api/chat/confirm")
def chat_confirm(body: PlaceOrder, user: User = Depends(current_user),
                 creds: HTTPAuthorizationCredentials = Depends(bearer)):
    return agent.confirm(user.id, creds.credentials, body.confirmation_id, body.extra_confirmed)


@app.get("/")
def home():
    return FileResponse(Path(__file__).resolve().parent.parent / "static" / "index.html")


# ---- MCP server at /mcp ----

@app.middleware("http")
async def require_mcp_token(request, call_next):
    if request.url.path.startswith("/mcp"):
        if not user_for_header(request.headers.get("authorization", "")):
            return JSONResponse({"detail": "Invalid or missing bearer token"}, 401)
    return await call_next(request)


app.mount("/", mcp_app)  # keep last: it serves /mcp
