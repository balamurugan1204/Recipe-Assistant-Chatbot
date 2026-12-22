# 🍳 RecipeAI Assistant — Intelligent Full-Stack Culinary & Nutrition Engine

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0-black.svg?logo=flask&logoColor=white)](https://palletsprojects.com/p/flask/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red.svg?logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)
[![Chart.js](https://img.shields.io/badge/Chart.js-Interactive-FF6384.svg?logo=chartdotjs&logoColor=white)](https://www.chartjs.org/)
[![Live Demo](https://img.shields.io/badge/Live-Demo-success.svg?logo=render&logoColor=white)](https://recipeai-nvv7.onrender.com/)

---

## 📌 Overview

**RecipeAI Assistant** is a full-stack web application that combines:
- **Data Structures & Algorithms** (Prefix Trie for instant search, Inverted Index for pantry matching)
- **Database Management** (SQLAlchemy ORM with normalized relational schema)
- **Conversational AI** (Google Gemini API + offline NLP engine)
- **Web Speech Technologies** (Voice input and output for hands-free cooking)

---

## ✨ Key Features

### 🎤 Voice-Powered Cooking
- **Speech-to-Text:** Use your microphone to search recipes and control the app
- **Text-to-Speech:** Audio narration of cooking steps and instructions
- **Hands-Free Mode:** Perfect while cooking with messy hands

### 🔍 Smart Recipe Discovery
- **Instant Autocomplete:** Prefix Trie-based search with sub-millisecond response time
- **Pantry Matching:** Enter what ingredients you have, find recipes that match
- **Missing Ingredients:** Automatically identifies what you need to buy

### 🧠 AI Chef Assistant
- **Hybrid AI Architecture:** Supports Google Gemini API or runs offline
- **Culinary Q&A:** Ask about substitutions, cooking techniques, nutrition
- **Conversational Memory:** Remembers your session context

### 📊 Meal Planning & Nutrition
- **Macro-Optimized Meal Plans:** Generates breakfast, lunch, dinner combinations
- **Target Calories & Protein:** Customize your daily nutritional goals
- **Serving Size Scaler:** Adjust recipe portions in real-time

### ⏱️ Interactive Cooking Mode
- **Step-by-Step Guidance:** Audio narration of each cooking step
- **Smart Timers:** Automatically detects durations like "simmer for 10 minutes"
- **Countdown Timer:** Live timer with audio chime on completion

### 💾 Personalization
- **Favorites:** Save your preferred recipes
- **Meal Plans:** Store and retrieve daily meal combinations
- **Chat History:** Persistent conversation logs

---

## 🗄️ Database Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    RECIPES ||--o{ USER_FAVORITES : "bookmarked in"
    RECIPES ||--o{ MEAL_PLANS : "morning meal"
    RECIPES ||--o{ MEAL_PLANS : "afternoon meal"
    RECIPES ||--o{ MEAL_PLANS : "night meal"

    RECIPES {
        int id PK
        string food_name "Indexed"
        string category "Indexed"
        string dietary_preference "Indexed"
        text ingredients
        text cooking_instructions
        string spice_level
        int cooking_time "Indexed"
        int serving_size
        float calories
        float protein
        float carbohydrates
        float fats
        text step_guide
        datetime created_at
    }

    USER_FAVORITES {
        int id PK
        int recipe_id FK
        string recipe_name
        datetime created_at
    }

    MEAL_PLANS {
        int id PK
        string plan_name
        float target_calories
        float target_protein
        int morning_recipe_id FK
        int afternoon_recipe_id FK
        int night_recipe_id FK
        datetime created_at
    }

    CHAT_LOGS {
        int id PK
        string session_id "Indexed"
        string role
        text content
        string intent
        datetime created_at
    }
```

---

## 🔌 RESTful API Specification (v1)

| Method | Endpoint | Description | Query / Body Parameters |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/recipes` | Paginated recipe discovery | `q`, `category`, `diet`, `max_time`, `page`, `limit` |
| `GET` | `/api/v1/recipes/<id>` | Full recipe details & macros | `id` (int) |
| `GET` | `/api/v1/recipes/autocomplete` | Trie-based $O(L)$ autocompletion | `q` (string), `limit` (int) |
| `POST` | `/api/v1/pantry/match` | Inverted Index fridge matcher | `{"ingredients": [...], "min_match": 20.0, "diet": "all"}` |
| `POST` | `/api/v1/mealplan/generate` | Macro-targeted meal optimizer | `{"target_calories": 2000, "target_protein": 75, "diet": "all"}` |
| `POST` | `/api/v1/chat` | AI Chef Conversational endpoint | `{"message": "string", "session_id": "string"}` |
| `GET` | `/api/v1/favorites` | Fetch user's saved recipes | None |
| `POST` | `/api/v1/favorites/toggle` | Add/Remove persistent bookmark | `{"recipe_id": int, "recipe_name": string}` |
| `GET` | `/api/v1/nutrition/scale` | Real-time serving size scaler | `recipe_id` (int), `servings` (int) |
| `GET` | `/api/v1/stats` | System database analytics | None |

---

## 🚀 Quick Start & Installation

### Option 1: Local Development

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Lishanthraa-cse/Recipe-Assistant-Chatbot.git
   cd Recipe-Assistant-Chatbot
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment (Optional):**
   ```bash
   cp .env.example .env
   # Add your optional GEMINI_API_KEY in .env if desired
   ```

4. **Launch the application:**
   ```bash
   python app.py
   ```
   Navigate to `http://127.0.0.1:5000` in your web browser.

---

### Option 2: Docker Deployment

Deploy with a single command:
```bash
docker-compose up --build -d
```
The application will be live at `http://localhost:5000`.

---

## 🧪 Automated Testing

Run the comprehensive unit and integration test suite:
```bash
python -m unittest discover tests
```
* **Test Coverage:** Prefix Trie lookup, Inverted Index pantry matching, Macro meal planner heuristic, Serving size scaling, and REST API endpoints.

---

## 🛠️ Technology Stack

### Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| **Python** | 3.11 | Core programming language |
| **Flask** | 3.0 | Web framework for routing and request handling |
| **SQLAlchemy** | 2.0 | ORM and database abstraction layer |
| **SQLite** | - | Development database |
| **PostgreSQL** | - | Production database (optional) |

### Frontend

| Technology | Purpose |
|------------|---------|
| **Jinja2** | Template engine for dynamic HTML rendering |
| **HTML5 + CSS3** | Responsive UI design and styling |
| **JavaScript ES6** | Client-side interactivity and DOM manipulation |
| **Chart.js** | Interactive nutritional data visualizations |
| **Web Speech API** | Speech recognition (input) and synthesis (output) |

### AI & Algorithms

| Technology | Purpose |
|------------|---------|
| **Google Gemini API** | Optional LLM integration for advanced culinary reasoning |
| **Custom NLP Engine** | Offline culinary intelligence with zero external dependencies |
| **RAG (Retrieval-Augmented Generation)** | Knowledge base retrieval for context-aware responses |
| **Prefix Trie** | O(L) time complexity autocomplete for instant search |
| **Inverted Index** | Fast ingredient-to-recipe lookup for pantry matching |
| **Jaccard Similarity** | Algorithm for calculating pantry overlap percentage |

### Deployment

| Technology | Purpose |
|------------|---------|
| **Docker** | Containerization for consistent deployment |
| **Docker Compose** | Multi-container orchestration and management |

---

## 📦 Dependencies

### Core Dependencies

```txt
Flask==3.0.0
Flask-SQLAlchemy==3.1.0
Flask-CORS==4.0.0
Flask-Migrate==4.0.0
SQLAlchemy==2.0.0
python-dotenv==1.0.0
