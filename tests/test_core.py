import sqlite3
import unittest

from twiggy import confirmation as c
from twiggy.safety import normalise,unsafe_reason

CART = [(1, 2, 12000)]  # made-up test values, not dataset records



class SafetyTests(unittest.TestCase):
    def test_diets(self):
        self.assertIsNotNone(unsafe_reason("veg", [], "egg", False, []))
        self.assertIsNone(unsafe_reason("eggetarian", [], "egg", False, []))
        self.assertIsNotNone(unsafe_reason("jain", [], "veg", None, []))

    def test_allergens(self):
        self.assertIsNotNone(
            unsafe_reason("veg", ["peanuts"], "veg", False, ["Groundnut"])
        )
        self.assertIsNotNone(
            unsafe_reason("veg", ["peanuts"], "veg", False, None)
        )
        self.assertIsNone(
            unsafe_reason("veg", ["peanuts"], "veg", False, [])
        )

    def test_allergen_aliases(self):
        self.assertEqual(normalise("milk"), "dairy")
        self.assertEqual(normalise("butter"), "dairy")
        self.assertEqual(normalise("ghee"), "dairy")
        self.assertEqual(normalise("soya"), "soy")
        self.assertEqual(normalise("groundnuts"), "peanut")
        self.assertEqual(normalise("wheat"), "gluten")
        self.assertEqual(normalise("nuts"), "tree_nut")
        self.assertEqual(normalise("tree nuts"), "tree_nut")

    def test_allergen_alias_safety(self):
        self.assertIsNotNone(
            unsafe_reason("veg", ["milk"], "veg", False, ["dairy"])
        )
        self.assertIsNotNone(
            unsafe_reason("veg", ["soya"], "veg", False, ["soy"])
        )
        self.assertIsNotNone(
            unsafe_reason("veg", ["wheat"], "veg", False, ["gluten"])
        )
        self.assertIsNotNone(
            unsafe_reason("veg", ["nuts"], "veg", False, ["tree_nut"])
        )
        self.assertIsNone(
            unsafe_reason("veg", ["milk"], "veg", False, ["gluten"])
        )

class ConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute(c.SCHEMA)
        self.cid = c.issue(self.db, 1, 7, CART, now=1000)

    def rejected(self, user=1, items=CART, now=1001):
        with self.assertRaises(ValueError):
            c.consume(self.db, self.cid, user, 7, items, now=now)

    def test_works_only_once(self):
        c.consume(self.db, self.cid, 1, 7, CART, now=1001)
        self.rejected()

    def test_other_user(self):
        self.rejected(user=2)

    def test_changed_cart(self):
        self.rejected(items=[(1, 3, 12000)])

    def test_expired(self):
        self.rejected(now=1000 + c.TTL_SECONDS)

    def test_high_value(self):
        items = [(1, 1, 250000)]
        self.cid = c.issue(self.db, 1, 7, items, now=1000)
        self.rejected(items=items)
        c.consume(self.db, self.cid, 1, 7, items, high_value_ok=True, now=1001)


if __name__ == "__main__":
    unittest.main()
