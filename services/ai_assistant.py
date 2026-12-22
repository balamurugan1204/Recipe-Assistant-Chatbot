import re
import os
import json
from typing import Dict, Any, List, Optional
from config import Config

class AIAssistant:
    """
    Intelligent Conversational Culinary Assistant.
    Supports hybrid execution: Google Gemini API (if key configured) +
    Built-in Culinary NLP Knowledge & RAG retrieval engine.
    """

    SUBSTITUTIONS = {
        "egg": "For baking, replace 1 egg with: 1/4 cup unsweetened applesauce, OR 1 tbsp ground flaxseed mixed with 3 tbsp water, OR 1/4 cup silken tofu.",
        "eggs": "For baking, replace each egg with: 1/4 cup unsweetened applesauce, OR 1 tbsp ground flaxseed + 3 tbsp water, OR 1/4 cup silken tofu.",
        "butter": "Replace butter 1:1 with coconut oil, OR use 3/4 amount of olive oil/avocado oil. For baking, unsweetened Greek yogurt also works well!",
        "buttermilk": "Mix 1 cup of regular milk (or dairy-free milk) with 1 tablespoon of lemon juice or white vinegar. Let it sit for 5 minutes until slightly curdled.",
        "heavy cream": "Combine 3/4 cup whole milk with 1/4 cup melted butter, OR use canned full-fat coconut cream for a rich dairy-free alternative.",
        "milk": "Use oat milk, almond milk, soy milk, or coconut milk in equal 1:1 proportion.",
        "sugar": "Replace 1 cup white sugar with 3/4 cup pure maple syrup or honey (reduce other liquids slightly), or use erythritol/monk fruit sweetener for keto.",
        "flour": "Use a 1:1 gluten-free baking flour blend, or oat flour for hearty bakes, or almond flour for low-carb recipes.",
        "paneer": "Extra-firm tofu (pressed and lightly sautéed) makes a perfect vegan substitute with similar texture and high protein!",
        "curd": "Use unsweetened almond or coconut yogurt for dairy-free cooking, or plain Greek yogurt for higher protein.",
        "yogurt": "Use unsweetened almond or coconut yogurt for dairy-free cooking, or plain Greek yogurt for higher protein.",
        "soy sauce": "Tamari (for gluten-free) or coconut aminos (for low-sodium and soy-free).",
        "garlic": "Replace 1 clove fresh garlic with 1/8 teaspoon garlic powder.",
        "onion": "Replace 1 medium onion with 1 tablespoon onion powder or chopped leeks/shallots."
    }

    def __init__(self, dsa_engine, db_session_factory):
        self.dsa_engine = dsa_engine
        self.db_session_factory = db_session_factory
        self.has_gemini = bool(Config.GEMINI_API_KEY and len(Config.GEMINI_API_KEY.strip()) > 10)

    def process_message(self, user_text: str, session_id: str = "default") -> Dict[str, Any]:
        """Processes user message and returns structured conversational response."""
        text = user_text.strip()
        lower_text = text.lower()

        # 1. Check for greeting / general help
        if any(lower_text.startswith(w) or lower_text == w for w in ["hi", "hello", "hey", "help", "who are you", "start"]):
            return {
                "reply": "👨‍🍳 Hello! I'm your AI Culinary Assistant. I can help you discover recipes, match dishes with ingredients in your fridge, calculate nutrition, provide step-by-step cooking timers, or suggest ingredient substitutions! What are you craving today?",
                "intent": "greeting",
                "suggestions": [
                    "What can I cook with eggs and tomatoes?",
                    "High-protein vegetarian dinner under 30 mins",
                    "How to make Dosa step by step?",
                    "Vegan substitute for eggs"
                ]
            }

        # 2. Check for substitutions
        for ing_key, sub_advice in self.SUBSTITUTIONS.items():
            if re.search(r'\b(substitute|replace|instead of|alternative for)\b.*\b' + re.escape(ing_key) + r'\b', lower_text) or \
               re.search(r'\b' + re.escape(ing_key) + r'\b.*\b(substitute|replacement|alternative)\b', lower_text):
                return {
                    "reply": f"💡 **Culinary Substitution Tip:**\n{sub_advice}",
                    "intent": "substitution",
                    "suggestions": [
                        f"Find recipes without {ing_key}",
                        "Quick 20-minute recipes",
                        "Show healthy snacks"
                    ]
                }

        # 3. Check for pantry / "cook with what I have" search
        if any(phrase in lower_text for phrase in ["i have", "what can i cook with", "what can i make with", "ingredients:", "cook with"]):
            cleaned_query = re.sub(r'^(what can i (?:cook|make) with|i have|cook with|ingredients:?)\s*', '', lower_text).strip()
            cleaned_query = re.sub(r'\b(what can i (?:make|cook)|what to (?:make|cook)|please|tell me)\b.*$', '', cleaned_query).strip()
            raw_ings = cleaned_query.replace("and", ",").split(",")
            clean_ings = [re.sub(r'[^a-zA-Z\s]', '', i).strip() for i in raw_ings]
            clean_ings = [i for i in clean_ings if len(i) > 2 and i not in ["what", "can", "make", "cook", "some", "with", "have", "dish", "dishes"]]
            if clean_ings:
                matches = self.dsa_engine.match_pantry(clean_ings, min_match_percent=20.0, limit=4)
                if matches:
                    top = matches[0]
                    reply = f"🍳 Based on your ingredients (**{', '.join(clean_ings)}**), you can make **{top['recipe']['food_name']}** with a **{top['match_percentage']}%** ingredient match!"
                    if top['missing_ingredients']:
                        reply += f"\n\nMissing items: _{', '.join(top['missing_ingredients'])}._"
                    return {
                        "reply": reply,
                        "intent": "pantry_search",
                        "recipe_card": top['recipe'],
                        "recipes_list": [m['recipe'] for m in matches],
                        "suggestions": [
                            f"How to cook {top['recipe']['food_name']}?",
                            "Show me nutrition details",
                            "Look for quick 15 min recipes"
                        ]
                    }
                else:
                    return {
                        "reply": f"I couldn't find an exact match for {', '.join(clean_ings)}. Try adding a few staple items like rice, oil, or onions!",
                        "intent": "pantry_search",
                        "suggestions": ["Search all vegetarian recipes", "Quick 20 min meals"]
                    }

        # 4. Check for step-by-step cooking guide
        step_query = re.search(r'(?:how to (?:make|cook|prepare)|steps? for|guide for|instructions for)\s+([a-zA-Z\s]+)', lower_text)
        if step_query:
            dish_name = step_query.group(1).strip()
            dish_name = re.sub(r'\b(step by step|recipe|please)\b', '', dish_name).strip()
            recipe = self._find_recipe_by_name(dish_name)
            if recipe:
                steps = recipe.get("steps", [])
                steps_text = "\n".join([f"**Step {i+1}:** {s}" for i, s in enumerate(steps)]) if steps else recipe.get("cooking_instructions", "")
                return {
                    "reply": f"👩‍🍳 **Step-by-Step Guide for {recipe['food_name']}** ({recipe['cooking_time']} mins):\n\n{steps_text}\n\n*Click 'Hands-Free Cooking' below to hear live voice guidance with countdown timers!*",
                    "intent": "cooking_steps",
                    "recipe_card": recipe,
                    "action": f"/recipe/{recipe['id']}/cook",
                    "suggestions": [
                        f"Start Hands-Free Cooking for {recipe['food_name']}",
                        f"Show ingredients for {recipe['food_name']}",
                        f"Nutrition facts for {recipe['food_name']}"
                    ]
                }

        # 5. Check for nutrition query
        if any(w in lower_text for w in ["calorie", "calories", "protein", "carbs", "nutrition", "macro"]):
            recipe = self._find_recipe_in_text(lower_text)
            if recipe:
                return {
                    "reply": f"📊 **Nutritional Profile for {recipe['food_name']}** (Per {recipe['serving_size']} servings):\n"
                             f"• 🔥 **Calories:** {recipe['calories']} kcal\n"
                             f"• 💪 **Protein:** {recipe['protein']}g\n"
                             f"• 🥔 **Carbohydrates:** {recipe['carbohydrates']}g\n"
                             f"• 🧈 **Fats:** {recipe['fats']}g\n"
                             f"• 🥦 **Diet:** {recipe['dietary_preference']}",
                    "intent": "nutrition_query",
                    "recipe_card": recipe,
                    "suggestions": [
                        f"How to cook {recipe['food_name']}?",
                        "Scale serving size",
                        "Find similar healthy recipes"
                    ]
                }

        # 6. Check for direct recipe search
        recipe = self._find_recipe_in_text(lower_text)
        if recipe:
            return {
                "reply": f"🍽️ Here is the recipe for **{recipe['food_name']}**!\n\n"
                         f"📌 **Category:** {recipe['category']} | **Diet:** {recipe['dietary_preference']}\n"
                         f"⏱️ **Time:** {recipe['cooking_time']} mins | 🔥 **Calories:** {recipe['calories']} kcal\n"
                         f"📝 **Ingredients:** {recipe['ingredients']}",
                "intent": "recipe_lookup",
                "recipe_card": recipe,
                "suggestions": [
                    f"How to cook {recipe['food_name']}?",
                    f"Nutrition breakdown for {recipe['food_name']}",
                    f"Save {recipe['food_name']} to favorites"
                ]
            }

        # 7. Check for dietary preference queries
        diets = ["vegetarian", "vegan", "non-vegetarian", "keto", "gluten-free", "high-protein"]
        for d in diets:
            if d in lower_text:
                recipes = self._filter_recipes_by_diet(d, limit=3)
                if recipes:
                    names = ", ".join([f"**{r['food_name']}**" for r in recipes])
                    return {
                        "reply": f"🥗 Here are some delicious {d.title()} options: {names}. Which one would you like to prepare?",
                        "intent": "dietary_search",
                        "recipes_list": recipes,
                        "suggestions": [f"How to cook {recipes[0]['food_name']}"] + [r['food_name'] for r in recipes[1:3]]
                    }

        # 8. Try Gemini API if key is available
        if self.has_gemini:
            gemini_reply = self._call_gemini(text)
            if gemini_reply:
                return {
                    "reply": gemini_reply,
                    "intent": "gemini_generative",
                    "suggestions": ["Find recipes for lunch", "Quick 15 min snacks", "High protein dinner"]
                }

        # Fallback friendly response
        return {
            "reply": "I'd love to help you cook! You can ask me:\n"
                     "• _'What can I make with paneer, onions and tomatoes?'_\n"
                     "• _'How to make Biryani step by step?'_\n"
                     "• _'What can I substitute for buttermilk?'_\n"
                     "• _'Show me high-protein vegetarian meals under 30 minutes'_",
            "intent": "fallback",
            "suggestions": [
                "What can I cook with rice and lentils?",
                "Quick meals under 20 minutes",
                "Vegetarian high-protein recipes"
            ]
        }

    def _find_recipe_in_text(self, text: str) -> Optional[Dict[str, Any]]:
        """Scans database recipe names against text."""
        # Use Trie autocompletion first for common prefixes
        words = text.split()
        for w in words:
            if len(w) >= 4:
                matches = self.dsa_engine.trie.search_prefix(w, limit=3)
                for m in matches:
                    if m['food_name'].lower() in text or text in m['food_name'].lower():
                        return m

        # Direct exact or containment match via DB
        with self.db_session_factory() as db:
            from models import Recipe
            recipes = db.query(Recipe).all()
            for r in recipes:
                name_clean = r.food_name.lower().strip()
                if name_clean in text or text in name_clean:
                    return r.to_dict()
        return None

    def _find_recipe_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        name_clean = name.lower().strip()
        with self.db_session_factory() as db:
            from models import Recipe
            # Exact match
            r = db.query(Recipe).filter(Recipe.food_name.ilike(name_clean)).first()
            if r:
                return r.to_dict()
            # Substring match
            r = db.query(Recipe).filter(Recipe.food_name.ilike(f"%{name_clean}%")).first()
            if r:
                return r.to_dict()
        return None

    def _filter_recipes_by_diet(self, diet: str, limit: int = 3) -> List[Dict[str, Any]]:
        with self.db_session_factory() as db:
            from models import Recipe
            recipes = db.query(Recipe).filter(Recipe.dietary_preference.ilike(f"%{diet}%")).limit(limit).all()
            return [r.to_dict() for r in recipes]

    def _call_gemini(self, prompt: str) -> Optional[str]:
        """Invokes Google Gemini API if GEMINI_API_KEY is available."""
        try:
            import requests
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={Config.GEMINI_API_KEY}"
            system_prompt = (
                "You are Chef Gusteau, a master culinary AI assistant. "
                "Provide brief, encouraging, practical cooking advice, recipe substitutions, and culinary insights. "
                "Keep responses formatted in clean markdown, friendly, and under 150 words."
            )
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": f"{system_prompt}\n\nUser asked: {prompt}"}
                        ]
                    }
                ]
            }
            resp = requests.post(url, json=payload, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            print(f"[AIAssistant] Gemini API call skipped: {e}")
        return None
