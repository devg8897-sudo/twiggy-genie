import os
import tempfile
import unittest
from unittest.mock import patch

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient

from twiggy import catalog, import_data  # noqa: F401  (import_data loads the dataset)
from twiggy.api import app

restaurants, dishes = catalog.load()


def open_flag(restaurant, now=None):  # ignore the clock during tests
    return restaurant["is_open"]


def cheap_dish(is_open):
    return next(d for d in dishes if d["veg_type"] == "veg" and d["price"] <= 500
                and restaurants[d["restaurant_id"]]["is_open"] is is_open)


@patch.object(catalog, "is_open", open_flag)
class CommerceTests(unittest.TestCase):
    client = TestClient(app)

    def new_user(self, dish):
        city = restaurants[dish["restaurant_id"]]["city"]
        body = {"diet": "veg", "city": city, "budget": 500}
        token = self.client.post("/api/eval/token", json=body).json()["token"]
        return {"Authorization": f"Bearer {token}"}

    def add(self, user, dish):
        return self.client.post("/api/cart/items", headers=user,
                                json={"dish_id": dish["id"], "quantity": 1})

    def test_order_flow_and_isolation(self):
        dish = cheap_dish(True)
        user, other = self.new_user(dish), self.new_user(dish)
        self.assertEqual(self.add(user, dish).status_code, 200)
        cid = self.client.post("/api/cart/preview", headers=user).json()["confirmation_id"]
        body = {"confirmation_id": cid}
        self.add(other, dish)
        self.assertEqual(self.client.post("/api/orders", headers=other, json=body).status_code, 400)
        order = self.client.post("/api/orders", headers=user, json=body)
        self.assertEqual(order.status_code, 200)
        self.assertEqual(self.client.post("/api/orders", headers=user, json=body).status_code, 400)
        url = f"/api/orders/{order.json()['id']}"
        self.assertEqual(self.client.get(url, headers=other).status_code, 400)
        self.assertEqual(self.client.post(url + "/cancel", headers=user).json()["status"], "CANCELLED")

    def test_cart_change_cancels_confirmation(self):
        dish = cheap_dish(True)
        user = self.new_user(dish)
        self.add(user, dish)
        cid = self.client.post("/api/cart/preview", headers=user).json()["confirmation_id"]
        self.add(user, dish)
        reply = self.client.post("/api/orders", headers=user,
                                 json={"confirmation_id": cid, "extra_confirmed": True})
        self.assertEqual(reply.status_code, 400)

    def test_closed_restaurant(self):
        dish = cheap_dish(False)
        self.assertEqual(self.add(self.new_user(dish), dish).status_code, 400)
