import os
import tempfile
import unittest

# Tests always use a throwaway SQLite file, never your real database.
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient

from twiggy.api import app

PROFILE = {"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500}


class ApiTests(unittest.TestCase):
    client = TestClient(app)

    def profile(self, token):
        return self.client.get("/api/profile", headers={"Authorization": f"Bearer {token}"})

    def test_eval_token(self):
        token = self.client.post("/api/eval/token", json=PROFILE).json()["token"]
        self.assertEqual(self.profile(token).json()["allergens"], ["peanut"])
        self.assertEqual(self.profile("wrong").status_code, 401)

    def test_signup_and_login(self):
        body = {"email": "a@example.com", "password": "long-password", "profile": PROFILE}
        self.assertEqual(self.client.post("/api/signup", json=body).status_code, 200)
        self.assertEqual(self.client.post("/api/signup", json=body).status_code, 409)
        self.assertEqual(self.client.post("/api/login", json=body).status_code, 200)
        body["password"] = "wrong-password"
        self.assertEqual(self.client.post("/api/login", json=body).status_code, 401)
