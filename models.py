from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime, ForeignKey, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship

class Base(DeclarativeBase):
    pass

class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    food_name = Column(String(255), nullable=False, index=True)
    category = Column(String(100), nullable=True, index=True)
    dietary_preference = Column(String(100), nullable=True, index=True)
    ingredients = Column(Text, nullable=False)
    cooking_instructions = Column(Text, nullable=False)
    spice_level = Column(String(50), default="Medium")
    cooking_time = Column(Integer, default=30, index=True)
    serving_size = Column(Integer, default=2)
    calories = Column(Float, default=0.0)
    protein = Column(Float, default=0.0)
    carbohydrates = Column(Float, default=0.0)
    fats = Column(Float, default=0.0)
    step_guide = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    favorites = relationship("UserFavorite", back_populates="recipe", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_recipe_diet_time", "dietary_preference", "cooking_time"),
    )

    def get_ingredients_list(self):
        if not self.ingredients:
            return []
        return [ing.strip() for ing in self.ingredients.split(",") if ing.strip()]

    def get_steps_list(self):
        if not self.step_guide:
            if not self.cooking_instructions:
                return []
            return [s.strip() for s in self.cooking_instructions.split(".") if s.strip()]
        
        # Split numbered steps like "1. Soak ... 2. Grind ..."
        raw = self.step_guide.strip()
        steps = []
        import re
        parts = re.split(r'\d+\.\s*', raw)
        for part in parts:
            cleaned = part.strip()
            if cleaned:
                steps.append(cleaned)
        if not steps and raw:
            steps = [s.strip() for s in raw.split(". ") if s.strip()]
        return steps

    def to_dict(self):
        return {
            "id": self.id,
            "food_name": self.food_name,
            "category": self.category or "General",
            "dietary_preference": self.dietary_preference or "Any",
            "ingredients": self.ingredients,
            "ingredients_list": self.get_ingredients_list(),
            "cooking_instructions": self.cooking_instructions,
            "spice_level": self.spice_level or "Medium",
            "cooking_time": self.cooking_time,
            "serving_size": self.serving_size,
            "calories": round(self.calories, 1),
            "protein": round(self.protein, 1),
            "carbohydrates": round(self.carbohydrates, 1),
            "fats": round(self.fats, 1),
            "step_guide": self.step_guide,
            "steps": self.get_steps_list(),
            "image_url": self.image_url or "/static/recipe.png"
        }

class UserFavorite(Base):
    __tablename__ = "user_favorites"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=False, index=True)
    recipe_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    recipe = relationship("Recipe", back_populates="favorites")

    def to_dict(self):
        return {
            "id": self.id,
            "recipe_id": self.recipe_id,
            "recipe_name": self.recipe_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "recipe": self.recipe.to_dict() if self.recipe else None
        }

class MealPlan(Base):
    __tablename__ = "meal_plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    plan_name = Column(String(120), default="My Daily Plan")
    target_calories = Column(Float, default=2000.0)
    target_protein = Column(Float, default=75.0)
    morning_recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=True)
    afternoon_recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=True)
    night_recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    morning_recipe = relationship("Recipe", foreign_keys=[morning_recipe_id])
    afternoon_recipe = relationship("Recipe", foreign_keys=[afternoon_recipe_id])
    night_recipe = relationship("Recipe", foreign_keys=[night_recipe_id])

    def to_dict(self):
        return {
            "id": self.id,
            "plan_name": self.plan_name,
            "target_calories": self.target_calories,
            "target_protein": self.target_protein,
            "morning": self.morning_recipe.to_dict() if self.morning_recipe else None,
            "afternoon": self.afternoon_recipe.to_dict() if self.afternoon_recipe else None,
            "night": self.night_recipe.to_dict() if self.night_recipe else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

class ChatLog(Base):
    __tablename__ = "chat_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100), default="default", index=True)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    intent = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "intent": self.intent,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

