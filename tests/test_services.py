import unittest
from services.nutrition_service import NutritionService

class TestNutritionService(unittest.TestCase):
    def setUp(self):
        self.sample_recipe = {
            "id": 10,
            "food_name": "Vegetable Pulao",
            "serving_size": 2,
            "calories": 250.0,
            "protein": 6.0,
            "carbohydrates": 45.0,
            "fats": 5.0,
            "ingredients": "1 cup basmati rice, 2 cups water, 1/2 tsp salt, 1 tbsp oil",
            "cooking_time": 25
        }

    def test_scale_double_servings(self):
        scaled = NutritionService.scale_recipe(self.sample_recipe, target_servings=4)
        self.assertEqual(scaled["serving_size"], 4)
        self.assertEqual(scaled["calories"], 500.0)
        self.assertEqual(scaled["protein"], 12.0)
        self.assertEqual(scaled["carbohydrates"], 90.0)
        self.assertEqual(scaled["fats"], 10.0)

        # Check that '1 cup' became '2 cup'
        self.assertIn("2 cup basmati rice", scaled["scaled_ingredients"])
        # Check that '2 cups' became '4 cups'
        self.assertIn("4 cups water", scaled["scaled_ingredients"])
        # Check that '1/2 tsp' became '1 tsp'
        self.assertIn("1 tsp salt", scaled["scaled_ingredients"])

    def test_macro_ratios(self):
        ratios = NutritionService.get_macro_ratios(calories=250, protein=10, carbs=30, fats=5)
        total_pct = ratios["protein_pct"] + ratios["carbs_pct"] + ratios["fats_pct"]
        self.assertAlmostEqual(total_pct, 100.0, places=0)

    def test_health_badges(self):
        badges = NutritionService.evaluate_health_badges({
            "dietary_preference": "Vegetarian",
            "protein": 25.0,
            "calories": 220.0,
            "carbohydrates": 10.0,
            "cooking_time": 15
        })
        self.assertIn("Vegetarian", badges)
        self.assertIn("High Protein", badges)
        self.assertIn("Low Calorie", badges)
        self.assertIn("Low Carb", badges)
        self.assertIn("Quick & Easy", badges)

if __name__ == "__main__":
    unittest.main()

