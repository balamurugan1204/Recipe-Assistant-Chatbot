import unittest
from services.dsa_engine import RecipeTrie, PantryInvertedIndex, MacroMealOptimizer

class TestDSAEngine(unittest.TestCase):
    def setUp(self):
        self.sample_recipes = [
            {
                "id": 1,
                "food_name": "Paneer Tikka",
                "category": "North Indian",
                "dietary_preference": "Vegetarian",
                "ingredients": "Paneer, yogurt, chili powder, garam masala, salt",
                "cooking_time": 25,
                "calories": 280,
                "protein": 18,
                "carbohydrates": 10,
                "fats": 18
            },
            {
                "id": 2,
                "food_name": "Dosa",
                "category": "South Indian",
                "dietary_preference": "Vegetarian",
                "ingredients": "Rice, urad dal, salt, water",
                "cooking_time": 20,
                "calories": 160,
                "protein": 8,
                "carbohydrates": 28,
                "fats": 2
            },
            {
                "id": 3,
                "food_name": "Idli",
                "category": "South Indian",
                "dietary_preference": "Vegetarian",
                "ingredients": "Rice, urad dal, salt",
                "cooking_time": 15,
                "calories": 130,
                "protein": 6,
                "carbohydrates": 24,
                "fats": 1
            },
            {
                "id": 4,
                "food_name": "Chicken Curry",
                "category": "North Indian",
                "dietary_preference": "Non-Vegetarian",
                "ingredients": "Chicken, onion, tomato, ginger, garlic, spices, salt",
                "cooking_time": 40,
                "calories": 380,
                "protein": 32,
                "carbohydrates": 12,
                "fats": 22
            }
        ]

    def test_trie_prefix_search(self):
        trie = RecipeTrie()
        for r in self.sample_recipes:
            trie.insert(r["food_name"], r)

        # Search prefix 'pan' -> Paneer Tikka
        matches = trie.search_prefix("pan")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["food_name"], "Paneer Tikka")

        # Search prefix 'd' -> Dosa
        matches_d = trie.search_prefix("do")
        self.assertEqual(len(matches_d), 1)
        self.assertEqual(matches_d[0]["food_name"], "Dosa")

        # Non-matching prefix
        no_matches = trie.search_prefix("xyz")
        self.assertEqual(len(no_matches), 0)

    def test_pantry_inverted_index(self):
        index = PantryInvertedIndex()
        index.build_index(self.sample_recipes)

        # Match with 'rice' and 'urad dal'
        matches = index.match_pantry(["rice", "urad dal"], min_match_percent=20.0)
        self.assertTrue(len(matches) >= 2)

        # Idli & Dosa should be top matches
        top_recipe_names = [m["recipe"]["food_name"] for m in matches[:2]]
        self.assertIn("Idli", top_recipe_names)
        self.assertIn("Dosa", top_recipe_names)

        # Check match percentage calculation
        top_match = matches[0]
        self.assertGreaterEqual(top_match["match_percentage"], 50.0)

    def test_macro_meal_optimizer(self):
        plan = MacroMealOptimizer.generate_plan(
            self.sample_recipes,
            target_calories=1000,
            target_protein=40,
            dietary_filter="all"
        )
        self.assertIn("morning", plan)
        self.assertIn("afternoon", plan)
        self.assertIn("night", plan)
        self.assertIn("totals", plan)
        self.assertGreater(plan["totals"]["calories"], 0)
        self.assertGreater(plan["totals"]["protein"], 0)

if __name__ == "__main__":
    unittest.main()

