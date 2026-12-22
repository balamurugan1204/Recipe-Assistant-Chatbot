#!/usr/bin/env python3
"""
Recipe Assistant AI - Terminal CLI Interface
A conversational command-line companion leveraging the modular DSA & AI engines.
"""

import sys
from services.database import init_db, get_db
from models import Recipe, UserFavorite
from services.dsa_engine import DSAEngine
from services.ai_assistant import AIAssistant

def init_cli():
    print("=" * 60)
    print("🤖 Recipe Assistant AI — Terminal CLI Assistant")
    print("=" * 60)
    
    init_db()
    dsa = DSAEngine()
    with get_db() as db:
        recipes = [r.to_dict() for r in db.query(Recipe).all()]
        dsa.init_engine(recipes)
    
    assistant = AIAssistant(dsa_engine=dsa, db_session_factory=get_db)
    return dsa, assistant

def main():
    dsa, assistant = init_cli()
    print("\n👋 Welcome! Ask any cooking question or choose an option:")
    print("   1. Search Recipe by Name")
    print("   2. What's in my fridge? (Pantry search)")
    print("   3. Generate Balanced Meal Plan")
    print("   4. Ask AI Assistant anything (free text)")
    print("   5. View Saved Favorites")
    print("   6. Exit")

    while True:
        try:
            choice = input("\nEnter choice (1-6) or type query directly: ").strip()
            if not choice or choice.lower() in ("exit", "quit", "6"):
                print("👨‍🍳 Happy cooking! Goodbye!")
                break

            if choice == "1":
                dish = input("Enter dish name: ").strip()
                matches = dsa.search_prefix(dish, limit=3)
                if matches:
                    for m in matches:
                        print(f"\n🍽️  {m['food_name']} ({m['category']} • {m['cooking_time']} mins)")
                        print(f"   Ingredients: {m['ingredients']}")
                        print(f"   Calories: {m['calories']} kcal | Protein: {m['protein']}g")
                else:
                    print("❌ No matching recipe found.")

            elif choice == "2":
                ings = input("Enter ingredients you have (comma-separated): ").strip()
                items = [i.strip() for i in ings.split(",") if i.strip()]
                matches = dsa.match_pantry(items, min_match_percent=20.0, limit=3)
                if matches:
                    print("\n🍳 Matching Dishes from Your Pantry:")
                    for m in matches:
                        r = m['recipe']
                        print(f"   • {r['food_name']} — {m['match_percentage']}% match")
                        if m['missing_ingredients']:
                            print(f"     Missing: {', '.join(m['missing_ingredients'][:3])}")
                else:
                    print("❌ No matches found with these ingredients.")

            elif choice == "3":
                cal = float(input("Target daily calories (default 2000): ").strip() or 2000)
                pro = float(input("Target daily protein in grams (default 75): ").strip() or 75)
                plan = dsa.generate_meal_plan(target_calories=cal, target_protein=pro)
                print("\n🥗 Generated Balanced Daily Schedule:")
                print(f"   🌅 Breakfast: {plan['morning']['food_name']} ({plan['morning']['calories']} kcal)")
                print(f"   ☀️ Lunch:     {plan['afternoon']['food_name']} ({plan['afternoon']['calories']} kcal)")
                print(f"   🌙 Dinner:    {plan['night']['food_name']} ({plan['night']['calories']} kcal)")
                print(f"   📊 Totals:    {plan['totals']['calories']} kcal | {plan['totals']['protein']}g Protein | {plan['totals']['carbohydrates']}g Carbs")

            elif choice == "5":
                with get_db() as db:
                    favs = db.query(UserFavorite).all()
                    if favs:
                        print("\n⭐ Saved Favorites:")
                        for f in favs:
                            print(f"   • {f.recipe_name}")
                    else:
                        print("⭐ No favorites saved yet.")

            else:
                # Direct conversational AI query
                res = assistant.process_message(choice)
                print(f"\n👨‍🍳 Chef: {res['reply']}")

        except (KeyboardInterrupt, EOFError):
            print("\nExiting. Goodbye!")
            break
        except Exception as e:
            print(f"⚠️ Error: {e}")

if __name__ == "__main__":
    main()
