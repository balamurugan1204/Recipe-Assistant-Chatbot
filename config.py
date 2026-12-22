import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _normalize_database_url(url: str) -> str:
    """Ensure postgres:// URLs (e.g. from Render) use the postgresql:// scheme for SQLAlchemy 2.0."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "recipe-assistant-super-secret-key-2026")
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(
        os.environ.get("DATABASE_URL", f"sqlite:///{BASE_DIR / 'recipes.db'}")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DATASET_PATH = BASE_DIR / "datasets" / "All_Recipes_Cleaned.csv"
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    DEBUG = os.environ.get("FLASK_DEBUG", "True").lower() in ("true", "1")

