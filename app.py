import os
import sys
from flask import Flask, render_template
from config import Config
from services.database import init_db, get_db
from models import Recipe
from services.dsa_engine import DSAEngine
from services.ai_assistant import AIAssistant
from routes.views import views_bp
from routes.api import api_bp

def create_app(config_class=Config):
    """Application factory for Recipe Assistant AI."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 1. Initialize and seed SQLite database
    init_db()

    # 2. Build In-Memory Data Structures (DSA Engine)
    dsa_engine = DSAEngine()
    with get_db() as db:
        all_recipes = [r.to_dict() for r in db.query(Recipe).all()]
        dsa_engine.init_engine(all_recipes)
        print(f"[DSA Engine] Indexed {len(all_recipes)} recipes into Trie and Inverted Index.")

    # 3. Initialize AI Assistant
    ai_assistant = AIAssistant(dsa_engine=dsa_engine, db_session_factory=get_db)

    # 4. Attach engines to application config for blueprint access
    app.config["DSA_ENGINE"] = dsa_engine
    app.config["AI_ASSISTANT"] = ai_assistant

    # 5. Register Blueprints
    app.register_blueprint(views_bp)
    app.register_blueprint(api_bp)

    # 6. Health check endpoint for cloud platforms (Render, Docker)
    @app.route("/health")
    def health_check():
        return {"status": "ok"}, 200

    # 7. Global Error Handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template("no_recipe_found.html", message="Page or recipe not found!"), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template("no_recipe_found.html", message="Internal Server Error occurred. Please try again!"), 500

    return app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"🚀 Recipe Assistant AI running on http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=app.config.get("DEBUG", False))