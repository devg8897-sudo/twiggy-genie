import unittest
from unittest.mock import patch

from tests.test_commerce import cheap_dish, open_flag, restaurants  # sets up the test database
from fastapi.testclient import TestClient

from twiggy import catalog
from twiggy.api import app

NAMES = {"search_restaurants", "get_menu", "add_to_cart", "view_cart",
         "preview_order", "place_order", "track_order", "cancel_order"}


@patch.object(catalog, "is_open", open_flag)
class McpTests(unittest.TestCase):
    def rpc(self, client, token, method, params):
        headers = {"Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": "2025-06-18",
                   "Authorization": f"Bearer {token}"}
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        return client.post("/mcp", headers=headers, json=body)

    def test_tools(self):
        dish = cheap_dish(True)
        profile = {"diet": "veg", "city": restaurants[dish["restaurant_id"]]["city"]}
        with TestClient(app, base_url="http://localhost:8000") as client:
            token = client.post("/api/eval/token", json=profile).json()["token"]
            self.assertEqual(self.rpc(client, "wrong", "tools/list", {}).status_code, 401)
            tools = self.rpc(client, token, "tools/list", {}).json()["result"]["tools"]
            self.assertEqual({t["name"] for t in tools}, NAMES)

            def call(name, arguments):
                params = {"name": name, "arguments": arguments}
                return self.rpc(client, token, "tools/call", params).json()["result"]

            self.assertFalse(call("add_to_cart", {"dish_id": dish["id"]}).get("isError"))
            self.assertTrue(call("place_order", {"confirmation_id": "made-up"}).get("isError"))
            preview = call("preview_order", {})["structuredContent"]
            order = call("place_order", {"confirmation_id": preview["confirmation_id"]})
            self.assertEqual(order["structuredContent"]["status"], "PLACED")
