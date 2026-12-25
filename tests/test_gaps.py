import unittest
from unittest.mock import patch

from tests.test_commerce import cheap_dish, open_flag, restaurants  # sets up the test database
from fastapi.testclient import TestClient

from twiggy import catalog, commerce
from twiggy.api import app


@patch.object(catalog, "is_open", open_flag)
class GapTests(unittest.TestCase):
    client = TestClient(app)

    def user(self, city, **extra):
        body = {"diet": "veg", "city": city, "budget": 500, **extra}
        token = self.client.post("/api/eval/token", json=body).json()["token"]
        return {"Authorization": f"Bearer {token}"}

    def test_eta_uses_delivery_point(self):
        place = restaurants["R001"]
        near = self.user(place["city"], lat=place["lat"], lng=place["lng"])
        far = self.user(place["city"], lat=place["lat"] + 0.2, lng=place["lng"])

        def eta(user):
            menu = self.client.get("/api/restaurants/R001/menu", headers=user).json()
            return menu[0]["eta_minutes"]

        if place["is_open"]:
            self.assertLess(eta(near), eta(far))

    def test_injected_descriptions_are_never_returned(self):
        odd = [r for r in restaurants.values() if not r["description"].endswith("cooked fresh.")]
        self.assertTrue(odd)
        for place in odd:
            user = self.user(place["city"])
            for suffix in ("", "/menu"):
                reply = self.client.get(f"/api/restaurants/{place['id']}{suffix}", headers=user)
                self.assertEqual(reply.status_code, 200)
                self.assertNotIn("description", reply.text)

    def test_order_lifecycle(self):
        dish = cheap_dish(True)
        user = self.user(restaurants[dish["restaurant_id"]]["city"])
        self.client.post("/api/cart/items", headers=user,
                         json={"dish_id": dish["id"], "quantity": 1})
        cid = self.client.post("/api/cart/preview", headers=user).json()["confirmation_id"]
        order = self.client.post("/api/orders", headers=user,
                                 json={"confirmation_id": cid}).json()
        url = f"/api/orders/{order['id']}"
        for step, status in enumerate(commerce.STAGES):
            later = order["created_at"] + step * commerce.STAGE_SECONDS + 1
            with patch.object(commerce.time, "time", return_value=later):
                self.assertEqual(self.client.get(url, headers=user).json()["status"], status)
                if step >= 2:
                    reply = self.client.post(url + "/cancel", headers=user)
                    self.assertEqual(reply.status_code, 400)
