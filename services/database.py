import os
import pandas as pd
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from config import Config
from models import Base, Recipe

engine = create_engine(
    Config.SQLALCHEMY_DATABASE_URI,
    connect_args={"check_same_thread": False} if "sqlite" in Config.SQLALCHEMY_DATABASE_URI else {}
)

SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))

@contextmanager
def get_db():
    """Transactional database session generator."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

def init_db():
    """Create all tables and seed from CSV dataset if empty."""
    Base.metadata.create_all(bind=engine)

    with get_db() as db:
        existing_count = db.query(Recipe).count()
        if existing_count > 0:
            print(f"[Database] Loaded existing database with {existing_count} recipes.")
            return

        dataset_path = Config.DATASET_PATH
        if not os.path.exists(dataset_path):
            print(f"[Database] Warning: Dataset not found at {dataset_path}")
            return

        try:
            df = pd.read_csv(dataset_path, encoding="ISO-8859-1")
            df = df.fillna("")
            print(f"[Database] Seeding database from {dataset_path} ({len(df)} rows)...")

            recipes_to_insert = []
            for _, row in df.iterrows():
                try:
                    cook_time = int(float(row.get("Cooking Time (mins)", 30) or 30))
                except (ValueError, TypeError):
                    cook_time = 30

                try:
                    serving_size = int(float(row.get("Serving Size", 2) or 2))
                except (ValueError, TypeError):
                    serving_size = 2

                def safe_float(val, default=0.0):
                    try:
                        return float(val or default)
                    except (ValueError, TypeError):
                        return default

                recipe = Recipe(
                    food_name=str(row.get("Food Name", "")).strip(),
                    category=str(row.get("Category", "General")).strip(),
                    dietary_preference=str(row.get("Dietary Preference", "General")).strip(),
                    ingredients=str(row.get("Ingredients", "")).strip(),
                    cooking_instructions=str(row.get("Cooking Instructions", "")).strip(),
                    spice_level=str(row.get("Spice Level", "Medium")).strip(),
                    cooking_time=cook_time,
                    serving_size=serving_size,
                    calories=safe_float(row.get("Calories")),
                    protein=safe_float(row.get("Protein (g)")),
                    carbohydrates=safe_float(row.get("Carbohydrates (g)")),
                    fats=safe_float(row.get("Fats (g)")),
                    step_guide=str(row.get("Step-by-Step Cooking Guide", "")).strip()
                )
                recipes_to_insert.append(recipe)

            db.bulk_save_objects(recipes_to_insert)
            db.commit()
            print(f"[Database] Successfully seeded {len(recipes_to_insert)} recipes!")
        except Exception as e:
            print(f"[Database] Error seeding database: {e}")
            db.rollback()

