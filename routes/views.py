from flask import Blueprint, render_template, request, redirect, url_for, current_app
from services.database import get_db
from models import Recipe, UserFavorite
from services.nutrition_service import NutritionService

views_bp = Blueprint("views", __name__)

@views_bp.route("/")
@views_bp.route("/home")
def home():
    """Home landing page with hero, search, trending recipes, and live stats."""
    with get_db() as db:
        # Get 4 curated trending recipes
        trending_names = ["Butter Chicken", "Dosa", "Paneer Tikka", "Biryani"]
        trending = []
        for name in trending_names:
            r = db.query(Recipe).filter(Recipe.food_name.ilike(f"%{name}%")).first()
            if r:
                trending.append(r.to_dict())

        total_recipes = db.query(Recipe).count()
        total_favorites = db.query(UserFavorite).count()

        return render_template(
            "home.html",
            trending_recipes=trending,
            total_recipes=total_recipes,
            total_favorites=total_favorites
        )

@views_bp.route("/recipe/<int:recipe_id>")
def recipe_details(recipe_id: int):
    """Detailed recipe page with dynamic scaler and macro nutrition visualizer."""
    with get_db() as db:
        recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
        if not recipe:
            return render_template("no_recipe_found.html", message="Recipe not found!"), 404

        data = recipe.to_dict()
        badges = NutritionService.evaluate_health_badges(data)
        macros = NutritionService.get_macro_ratios(
            data["calories"], data["protein"], data["carbohydrates"], data["fats"]
        )

        is_fav = db.query(UserFavorite).filter(UserFavorite.recipe_id == recipe_id).first() is not None

        # Similar recipes
        similar = db.query(Recipe).filter(
            Recipe.category == recipe.category,
            Recipe.id != recipe_id
        ).limit(3).all()

        return render_template(
            "recipe_details.html",
            recipe=data,
            badges=badges,
            macros=macros,
            is_favorite=is_fav,
            similar_recipes=[s.to_dict() for s in similar]
        )

@views_bp.route("/recipe/<int:recipe_id>/cook")
def cooking_mode(recipe_id: int):
    """Distraction-free, hands-free cooking assistant with voice navigation & step timers."""
    with get_db() as db:
        recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
        if not recipe:
            return render_template("no_recipe_found.html", message="Recipe not found!"), 404

        return render_template("cooking_mode.html", recipe=recipe.to_dict())

@views_bp.route("/pantry", methods=["GET", "POST"])
@views_bp.route("/ingredient_search", methods=["GET", "POST"])
@views_bp.route("/smart_suggestions", methods=["GET", "POST"])
def pantry_search():
    """Cook with what's in your fridge (Inverted Index matching)."""
    return render_template("ingredient_search.html")

@views_bp.route("/meal_planner")
@views_bp.route("/meal-planner")
def meal_planner():
    """Smart macro-targeted meal planner."""
    return render_template("meal_planner.html")

@views_bp.route("/quick_recipes", methods=["GET", "POST"])
@views_bp.route("/quick-recipes", methods=["GET", "POST"])
def quick_recipes():
    """Time-based recipe filter with non-overlapping distinct intervals."""
    bucket = request.args.get("bucket", "").strip().lower()
    time_param = request.args.get("time", type=int)

    # Map legacy time param or bucket to clean ranges
    if time_param == 15 or bucket == "under-15":
        active_bucket = "under-15"
        bucket_label = "Under 15 Minutes (Quick Bites)"
    elif time_param == 45 or bucket == "30-45":
        active_bucket = "30-45"
        bucket_label = "30 – 45 Minutes (Hearty Cooking)"
    elif time_param == 60 or bucket == "over-45":
        active_bucket = "over-45"
        bucket_label = "Over 45 Minutes (Slow Cooked Feasts)"
    else:
        # Default bucket: 15 to 30 mins
        active_bucket = "15-30"
        bucket_label = "15 – 30 Minutes (Everyday Meals)"

    with get_db() as db:
        # Fetch counts for each bucket to display on tabs
        count_15 = db.query(Recipe).filter(Recipe.cooking_time <= 15).count()
        count_30 = db.query(Recipe).filter(Recipe.cooking_time > 15, Recipe.cooking_time <= 30).count()
        count_45 = db.query(Recipe).filter(Recipe.cooking_time > 30, Recipe.cooking_time <= 45).count()
        count_over = db.query(Recipe).filter(Recipe.cooking_time > 45).count()

        query = db.query(Recipe)
        if active_bucket == "under-15":
            query = query.filter(Recipe.cooking_time <= 15)
        elif active_bucket == "15-30":
            query = query.filter(Recipe.cooking_time > 15, Recipe.cooking_time <= 30)
        elif active_bucket == "30-45":
            query = query.filter(Recipe.cooking_time > 30, Recipe.cooking_time <= 45)
        elif active_bucket == "over-45":
            query = query.filter(Recipe.cooking_time > 45)

        recipes = query.order_by(Recipe.cooking_time.asc()).limit(30).all()

        counts = {
            "under-15": count_15,
            "15-30": count_30,
            "30-45": count_45,
            "over-45": count_over
        }

        return render_template(
            "quick_recipes.html",
            recipes=[r.to_dict() for r in recipes],
            active_bucket=active_bucket,
            bucket_label=bucket_label,
            counts=counts
        )

@views_bp.route("/dietary_filter", methods=["GET", "POST"])
@views_bp.route("/dietary", methods=["GET", "POST"])
def dietary_filter():
    """Filter recipes exclusively by Vegetarian or Non-Vegetarian."""
    raw_diet = request.args.get("diet", "Vegetarian").strip()
    # Restrict strictly to Vegetarian or Non-Vegetarian
    if "non" in raw_diet.lower():
        selected_diet = "Non-Vegetarian"
    else:
        selected_diet = "Vegetarian"

    with get_db() as db:
        veg_count = db.query(Recipe).filter(Recipe.dietary_preference.ilike("%Vegetarian%"), ~Recipe.dietary_preference.ilike("%Non-Vegetarian%")).count()
        non_veg_count = db.query(Recipe).filter(Recipe.dietary_preference.ilike("%Non-Vegetarian%")).count()

        if selected_diet == "Non-Vegetarian":
            query = db.query(Recipe).filter(Recipe.dietary_preference.ilike("%Non-Vegetarian%"))
        else:
            query = db.query(Recipe).filter(Recipe.dietary_preference.ilike("%Vegetarian%"), ~Recipe.dietary_preference.ilike("%Non-Vegetarian%"))

        recipes = query.limit(30).all()

        return render_template(
            "dietary_filter.html",
            recipes=[r.to_dict() for r in recipes],
            selected_diet=selected_diet,
            veg_count=veg_count,
            non_veg_count=non_veg_count
        )

@views_bp.route("/favourite_recipes")
@views_bp.route("/favorites")
def favourite_recipes():
    """View saved favorite recipes with persistent SQLite storage."""
    with get_db() as db:
        favs = db.query(UserFavorite).all()
        recipes = []
        for f in favs:
            if f.recipe:
                recipes.append(f.recipe.to_dict())
        return render_template("favourite_recipes.html", favorites=recipes)

@views_bp.route("/features")
def features():
    """Features overview page."""
    return render_template("features.html")

@views_bp.route("/blog")
def blog():
    """Culinary tips and blog page."""
    return render_template("blog.html")

# Backwards compatibility routes for legacy form submissions
@views_bp.route("/search_recipe", methods=["POST", "GET"])
def search_recipe():
    query_text = request.form.get("recipe_name") or request.args.get("q", "")
    query_text = query_text.strip()
    with get_db() as db:
        recipe = db.query(Recipe).filter(Recipe.food_name.ilike(f"%{query_text}%")).first()
        if recipe:
            return redirect(url_for("views.recipe_details", recipe_id=recipe.id))
        else:
            return render_template("no_recipe_found.html", message=f"No recipes found matching '{query_text}'. Try our AI Chef for suggestions!"), 404

@views_bp.route("/add_to_favorites", methods=["POST"])
def add_to_favorites():
    recipe_id = request.form.get("recipe_id", type=int)
    dish_name = request.form.get("dish_name", "")
    with get_db() as db:
        if recipe_id:
            exists = db.query(UserFavorite).filter(UserFavorite.recipe_id == recipe_id).first()
            if not exists:
                db.add(UserFavorite(recipe_id=recipe_id, recipe_name=dish_name))
                db.commit()
    return redirect(url_for("views.favourite_recipes"))

@views_bp.route("/remove_from_favorites", methods=["POST"])
def remove_from_favorites():
    recipe_id = request.form.get("recipe_id", type=int)
    with get_db() as db:
        if recipe_id:
            fav = db.query(UserFavorite).filter(UserFavorite.recipe_id == recipe_id).first()
            if fav:
                db.delete(fav)
                db.commit()
    return redirect(url_for("views.favourite_recipes"))
