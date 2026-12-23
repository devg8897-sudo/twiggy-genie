import unittest
from datetime import datetime

from twiggy import catalog

NOON = datetime(2026, 12, 23, 12, 0, tzinfo=catalog.IST)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.restaurants, self.dishes = catalog.load()

    def test_counts(self):
        self.assertEqual((len(self.restaurants), len(self.dishes)), (120, 3000))

    def test_past_midnight(self):
        place = {"is_open": True, "open_hours": "18:00-02:00"}
        self.assertTrue(catalog.is_open(place, NOON.replace(hour=1)))
        self.assertFalse(catalog.is_open(place, NOON))

    def test_first_sample_intent(self):
        found = catalog.search_dishes(
            self.restaurants, self.dishes, city="Bengaluru", diet="veg",
            allergens=["peanut"], max_price=300, max_eta=30, min_spice=3, now=NOON)
        self.assertTrue(found)
        for d in found:
            self.assertEqual(d["veg_type"], "veg")
            self.assertNotIn("peanut", d["allergens"])
            self.assertLessEqual(d["price"], 300)
            self.assertLessEqual(d["eta_minutes"], 30)


if __name__ == "__main__":
    unittest.main()
