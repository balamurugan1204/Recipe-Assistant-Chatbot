import re
from typing import Dict, Any, List

class NutritionService:
    @staticmethod
    def scale_recipe(recipe: Dict[str, Any], target_servings: int) -> Dict[str, Any]:
        """
        Dynamically scales ingredient quantities and nutritional values
        based on the user's requested serving size.
        """
        base_servings = recipe.get("serving_size", 2) or 2
        if target_servings <= 0:
            target_servings = base_servings

        ratio = target_servings / float(base_servings)

        # Scale ingredients list
        scaled_ingredients = []
        raw_ingredients = recipe.get("ingredients_list", [])
        if not raw_ingredients and recipe.get("ingredients"):
            raw_ingredients = [i.strip() for i in recipe["ingredients"].split(",") if i.strip()]

        for ing in raw_ingredients:
            scaled_ingredients.append(NutritionService._scale_ingredient_string(ing, ratio))

        # Scale macros
        scaled_calories = round(recipe.get("calories", 0.0) * ratio, 1)
        scaled_protein = round(recipe.get("protein", 0.0) * ratio, 1)
        scaled_carbs = round(recipe.get("carbohydrates", 0.0) * ratio, 1)
        scaled_fats = round(recipe.get("fats", 0.0) * ratio, 1)

        result = dict(recipe)
        result["serving_size"] = target_servings
        result["scale_ratio"] = round(ratio, 2)
        result["scaled_ingredients"] = scaled_ingredients
        result["calories"] = scaled_calories
        result["protein"] = scaled_protein
        result["carbohydrates"] = scaled_carbs
        result["fats"] = scaled_fats
        result["macro_ratios"] = NutritionService.get_macro_ratios(
            scaled_calories, scaled_protein, scaled_carbs, scaled_fats
        )
        return result

    @staticmethod
    def _scale_ingredient_string(ingredient_text: str, ratio: float) -> str:
        """Scales numeric values in ingredient strings (e.g., '2 cups' -> '4 cups')."""
        if abs(ratio - 1.0) < 0.01:
            return ingredient_text

        def replace_fraction_or_num(match):
            val_str = match.group(0)
            try:
                if '/' in val_str:
                    num, denom = val_str.split('/')
                    val = float(num) / float(denom)
                else:
                    val = float(val_str)
                new_val = val * ratio
                if new_val.is_integer():
                    return str(int(new_val))
                return f"{new_val:.1f}".rstrip('0').rstrip('.')
            except Exception:
                return val_str

        # Match numbers or simple fractions like 1/2, 3/4, 2.5
        pattern = r'\b\d+/\d+|\b\d+\.?\d*'
        return re.sub(pattern, replace_fraction_or_num, ingredient_text, count=1)

    @staticmethod
    def get_macro_ratios(calories: float, protein: float, carbs: float, fats: float) -> Dict[str, float]:
        """Calculates caloric percentage contributions: 4 kcal/g protein, 4 kcal/g carbs, 9 kcal/g fat."""
        protein_kcal = protein * 4.0
        carbs_kcal = carbs * 4.0
        fats_kcal = fats * 9.0
        total_macro_kcal = protein_kcal + carbs_kcal + fats_kcal

        if total_macro_kcal <= 0:
            return {"protein_pct": 20.0, "carbs_pct": 50.0, "fats_pct": 30.0}

        return {
            "protein_pct": round((protein_kcal / total_macro_kcal) * 100, 1),
            "carbs_pct": round((carbs_kcal / total_macro_kcal) * 100, 1),
            "fats_pct": round((fats_kcal / total_macro_kcal) * 100, 1)
        }

    @staticmethod
    def evaluate_health_badges(recipe: Dict[str, Any]) -> List[str]:
        """Returns descriptive dietary and nutritional badges."""
        badges = []
        diet = recipe.get("dietary_preference", "").title()
        if diet:
            badges.append(diet)

        protein = recipe.get("protein", 0)
        calories = recipe.get("calories", 0)
        carbs = recipe.get("carbohydrates", 0)
        time = recipe.get("cooking_time", 30)

        if protein >= 20:
            badges.append("High Protein")
        if calories > 0 and calories <= 250:
            badges.append("Low Calorie")
        if carbs <= 15:
            badges.append("Low Carb")
        if time <= 20:
            badges.append("Quick & Easy")

        return list(dict.fromkeys(badges))

