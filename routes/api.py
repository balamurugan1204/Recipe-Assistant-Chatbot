from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import or_
from services.database import get_db
from models import Recipe, UserFavorite, ChatLog, MealPlan
from services.nutrition_service import NutritionService

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")

@api_bp.route("/recipes", methods=["GET"])
def get_recipes():
    """Paginated recipe search and filtering."""
    query_text = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    diet = request.args.get("diet", "").strip()
    max_time = request.args.get("max_time", type=int)
    page = max(1, request.args.get("page", 1, type=int))
    limit = min(50, max(1, request.args.get("limit", 12, type=int)))

    with get_db() as db:
        query = db.query(Recipe)

        if query_text:
            search_pattern = f"%{query_text}%"
            query = query.filter(
                or_(
                    Recipe.food_name.ilike(search_pattern),
                    Recipe.ingredients.ilike(search_pattern),
                    Recipe.category.ilike(search_pattern)
                )
            )

        if category and category.lower() != "all":
            query = query.filter(Recipe.category.ilike(f"%{category}%"))

        if diet and diet.lower() != "all":
            query = query.filter(Recipe.dietary_preference.ilike(f"%{diet}%"))

        if max_time:
            query = query.filter(Recipe.cooking_time <= max_time)

        total_count = query.count()
        recipes = query.offset((page - 1) * limit).limit(limit).all()

        return jsonify({
            "status": "success",
            "page": page,
            "limit": limit,
            "total": total_count,
            "total_pages": (total_count + limit - 1) // limit,
            "recipes": [r.to_dict() for r in recipes]
        })

@api_bp.route("/recipes/<int:recipe_id>", methods=["GET"])
def get_recipe(recipe_id: int):
    """Fetch complete details for a single recipe."""
    with get_db() as db:
        recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
        if not recipe:
            return jsonify({"status": "error", "message": "Recipe not found"}), 404

        data = recipe.to_dict()
        data["health_badges"] = NutritionService.evaluate_health_badges(data)
        data["macro_ratios"] = NutritionService.get_macro_ratios(
            data["calories"], data["protein"], data["carbohydrates"], data["fats"]
        )
        return jsonify({"status": "success", "recipe": data})

@api_bp.route("/recipes/autocomplete", methods=["GET"])
def autocomplete():
    """Trie-powered prefix autocomplete in O(L) time."""
    prefix = request.args.get("q", "").strip()
    limit = min(10, request.args.get("limit", 6, type=int))
    if not prefix:
        return jsonify({"status": "success", "matches": []})

    dsa_engine = current_app.config["DSA_ENGINE"]
    matches = dsa_engine.search_prefix(prefix, limit=limit)
    return jsonify({
        "status": "success",
        "prefix": prefix,
        "matches": matches
    })

@api_bp.route("/pantry/match", methods=["POST"])
def match_pantry():
    """Inverted Index pantry ingredient matching with Jaccard similarity."""
    data = request.get_json(silent=True) or {}
    ingredients = data.get("ingredients", [])
    if isinstance(ingredients, str):
        ingredients = [i.strip() for i in ingredients.split(",") if i.strip()]

    if not ingredients:
        return jsonify({"status": "error", "message": "No ingredients provided"}), 400

    min_match = float(data.get("min_match", 20.0))
    diet_filter = data.get("diet", "all")
    limit = min(30, int(data.get("limit", 15)))

    dsa_engine = current_app.config["DSA_ENGINE"]
    results = dsa_engine.match_pantry(
        user_pantry=ingredients,
        min_match_percent=min_match,
        dietary_filter=diet_filter,
        limit=limit
    )

    return jsonify({
        "status": "success",
        "user_ingredients": ingredients,
        "total_matches": len(results),
        "matches": results
    })

@api_bp.route("/mealplan/generate", methods=["POST"])
def generate_meal_plan():
    """Heuristic optimizer for macro-balanced meal planning."""
    data = request.get_json(silent=True) or {}
    target_cal = float(data.get("target_calories", 2000.0))
    target_pro = float(data.get("target_protein", 75.0))
    diet_filter = data.get("diet", "all")

    dsa_engine = current_app.config["DSA_ENGINE"]
    plan = dsa_engine.generate_meal_plan(
        target_calories=target_cal,
        target_protein=target_pro,
        dietary_filter=diet_filter
    )

    return jsonify({
        "status": "success",
        "plan": plan
    })

@api_bp.route("/chat", methods=["POST"])
def chat():
    """Conversational AI Assistant endpoint."""
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()
    session_id = data.get("session_id", "default")

    if not message:
        return jsonify({"status": "error", "message": "Message cannot be empty"}), 400

    ai_assistant = current_app.config["AI_ASSISTANT"]
    response = ai_assistant.process_message(message, session_id=session_id)

    # Persist interaction in ChatLog
    try:
        with get_db() as db:
            db.add(ChatLog(session_id=session_id, role="user", content=message, intent=response.get("intent")))
            db.add(ChatLog(session_id=session_id, role="assistant", content=response.get("reply", ""), intent=response.get("intent")))
    except Exception as e:
        print(f"[Chat] Warning: Failed to log chat: {e}")

    return jsonify({
        "status": "success",
        "response": response
    })

@api_bp.route("/favorites", methods=["GET"])
def get_favorites():
    """Fetch persistent saved favorite recipes."""
    with get_db() as db:
        favs = db.query(UserFavorite).all()
        return jsonify({
            "status": "success",
            "total": len(favs),
            "favorites": [f.to_dict() for f in favs]
        })

@api_bp.route("/favorites/toggle", methods=["POST"])
def toggle_favorite():
    """Toggle recipe in persistent SQLite favorites."""
    data = request.get_json(silent=True) or {}
    recipe_id = data.get("recipe_id")
    recipe_name = data.get("recipe_name", "")

    if not recipe_id:
        return jsonify({"status": "error", "message": "recipe_id is required"}), 400

    with get_db() as db:
        existing = db.query(UserFavorite).filter(UserFavorite.recipe_id == recipe_id).first()
        if existing:
            db.delete(existing)
            db.commit()
            return jsonify({
                "status": "success",
                "is_favorite": False,
                "message": f"Removed '{recipe_name}' from favorites"
            })
        else:
            new_fav = UserFavorite(recipe_id=recipe_id, recipe_name=recipe_name)
            db.add(new_fav)
            db.commit()
            return jsonify({
                "status": "success",
                "is_favorite": True,
                "message": f"Added '{recipe_name}' to favorites!"
            })

@api_bp.route("/nutrition/scale", methods=["GET"])
def scale_nutrition():
    """Real-time serving size macro and ingredient scaler."""
    recipe_id = request.args.get("recipe_id", type=int)
    servings = request.args.get("servings", default=2, type=int)

    if not recipe_id or servings <= 0:
        return jsonify({"status": "error", "message": "Invalid parameters"}), 400

    with get_db() as db:
        recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
        if not recipe:
            return jsonify({"status": "error", "message": "Recipe not found"}), 404

        scaled = NutritionService.scale_recipe(recipe.to_dict(), servings)
        return jsonify({"status": "success", "scaled_recipe": scaled})

@api_bp.route("/stats", methods=["GET"])
def get_stats():
    """System statistics for dashboard."""
    with get_db() as db:
        from sqlalchemy import func
        total_recipes = db.query(Recipe).count()
        total_favorites = db.query(UserFavorite).count()
        avg_cook_time = db.query(func.avg(Recipe.cooking_time)).scalar() or 30

        # Unique categories
        categories = [c[0] for c in db.query(Recipe.category).distinct().all() if c[0]]
        diets = [d[0] for d in db.query(Recipe.dietary_preference).distinct().all() if d[0]]

        return jsonify({
            "status": "success",
            "total_recipes": total_recipes,
            "total_favorites": total_favorites,
            "average_cooking_time": round(float(avg_cook_time), 1),
            "categories_count": len(categories),
            "categories": categories,
            "dietary_options": diets
        })

