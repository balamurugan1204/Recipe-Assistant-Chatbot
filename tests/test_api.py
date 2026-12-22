import unittest
import json
from app import create_app
from config import Config

class TestAPIConfig(Config):
    TESTING = True
    DEBUG = False

class TestRecipeAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestAPIConfig)
        cls.client = cls.app.test_client()

    def test_get_recipes_paginated(self):
        res = self.client.get("/api/v1/recipes?page=1&limit=5")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(len(data["recipes"]), 5)
        self.assertGreater(data["total"], 300)

    def test_recipe_autocomplete(self):
        res = self.client.get("/api/v1/recipes/autocomplete?q=pan&limit=5")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertTrue(len(data["matches"]) > 0)
        self.assertTrue(any("Paneer" in m["food_name"] for m in data["matches"]))

    def test_pantry_match_api(self):
        payload = {
            "ingredients": ["rice", "urad dal", "salt"],
            "min_match": 20.0,
            "diet": "all"
        }
        res = self.client.post("/api/v1/pantry/match", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertGreater(data["total_matches"], 0)

    def test_mealplan_generate_api(self):
        payload = {
            "target_calories": 1800,
            "target_protein": 70,
            "diet": "all"
        }
        res = self.client.post("/api/v1/mealplan/generate", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("morning", data["plan"])
        self.assertIn("afternoon", data["plan"])
        self.assertIn("night", data["plan"])

    def test_ai_chat_api(self):
        payload = {"message": "What can I substitute for buttermilk?"}
        res = self.client.post("/api/v1/chat", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("lemon juice", data["response"]["reply"].lower())

    def test_favorites_toggle_api(self):
        payload = {"recipe_id": 1, "recipe_name": "Dosa"}
        # First toggle: add
        res1 = self.client.post("/api/v1/favorites/toggle", json=payload)
        self.assertEqual(res1.status_code, 200)
        # Second toggle: remove
        res2 = self.client.post("/api/v1/favorites/toggle", json=payload)
        self.assertEqual(res2.status_code, 200)

    def test_stats_api(self):
        res = self.client.get("/api/v1/stats")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertGreaterEqual(data["total_recipes"], 330)

if __name__ == "__main__":
    unittest.main()

