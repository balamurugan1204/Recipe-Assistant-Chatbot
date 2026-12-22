import re
from typing import List, Dict, Any, Set, Tuple

class TrieNode:
    def __init__(self):
        self.children: Dict[str, 'TrieNode'] = {}
        self.is_end_of_word: bool = False
        self.recipe_payloads: List[Dict[str, Any]] = []

class RecipeTrie:
    """
    Prefix Tree (Trie) for O(L) fast autocompletion of recipe titles and ingredients.
    L = length of search prefix.
    """
    def __init__(self):
        self.root = TrieNode()
        self.total_words = 0

    def _normalize(self, text: str) -> str:
        return re.sub(r'[^a-zA-Z0-9\s]', '', text.lower()).strip()

    def insert(self, word: str, payload: Dict[str, Any]):
        cleaned = self._normalize(word)
        if not cleaned:
            return

        node = self.root
        for char in cleaned:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
            # Keep up to 10 recipe references at each node for fast prefix retrieval
            if len(node.recipe_payloads) < 10:
                if not any(r['id'] == payload['id'] for r in node.recipe_payloads):
                    node.recipe_payloads.append(payload)

        node.is_end_of_word = True
        self.total_words += 1

    def search_prefix(self, prefix: str, limit: int = 6) -> List[Dict[str, Any]]:
        cleaned = self._normalize(prefix)
        if not cleaned:
            return []

        node = self.root
        for char in cleaned:
            if char not in node.children:
                return []
            node = node.children[char]

        return node.recipe_payloads[:limit]

class PantryInvertedIndex:
    """
    Inverted Index data structure mapping ingredient tokens to recipe IDs.
    Enables sub-millisecond pantry lookup & Jaccard ingredient matching.
    """
    def __init__(self):
        self.index: Dict[str, Set[int]] = {}
        self.recipe_map: Dict[int, Dict[str, Any]] = {}
        self.recipe_ingredients_map: Dict[int, List[str]] = {}

    def _clean_token(self, token: str) -> str:
        token = token.lower().strip()
        # Remove common measurement and qualifier words
        stopwords = {
            'powder', 'seeds', 'fresh', 'chopped', 'sliced', 'ground', 'paste',
            'leaves', 'boiled', 'grated', 'dry', 'crushed', 'oil', 'water', 'salt', 'to', 'taste'
        }
        words = [w for w in re.findall(r'[a-zA-Z]+', token) if w not in stopwords and len(w) > 2]
        return " ".join(words) if words else token

    def build_index(self, recipes: List[Dict[str, Any]]):
        self.index.clear()
        self.recipe_map.clear()
        self.recipe_ingredients_map.clear()

        for r in recipes:
            r_id = r['id']
            self.recipe_map[r_id] = r
            raw_ingredients = r.get('ingredients', '').split(',')
            cleaned_list = []

            for raw_ing in raw_ingredients:
                token = self._clean_token(raw_ing)
                if token:
                    cleaned_list.append(token)
                    if token not in self.index:
                        self.index[token] = set()
                    self.index[token].add(r_id)

                    # Also index individual constituent words (e.g., 'paneer', 'chili')
                    for word in token.split():
                        if len(word) > 2:
                            if word not in self.index:
                                self.index[word] = set()
                            self.index[word].add(r_id)

            self.recipe_ingredients_map[r_id] = cleaned_list

    def match_pantry(
        self,
        user_pantry: List[str],
        min_match_percent: float = 20.0,
        dietary_filter: str = None,
        limit: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Calculates pantry overlap percentage:
        Match% = (|Pantry ∩ Recipe Ingredients| / |Recipe Ingredients|) * 100
        """
        if not user_pantry:
            return []

        cleaned_pantry = set()
        for item in user_pantry:
            c = self._clean_token(item)
            if c:
                cleaned_pantry.add(c)
                for word in c.split():
                    if len(word) > 2:
                        cleaned_pantry.add(word)

        # Candidate recipe IDs that have at least one ingredient match
        candidate_ids: Set[int] = set()
        for item in cleaned_pantry:
            if item in self.index:
                candidate_ids.update(self.index[item])

        results = []
        for r_id in candidate_ids:
            recipe = self.recipe_map[r_id]

            if dietary_filter and dietary_filter.lower() != 'all':
                recipe_diet = recipe.get('dietary_preference', '').lower()
                if dietary_filter.lower() not in recipe_diet:
                    continue

            recipe_ings = self.recipe_ingredients_map.get(r_id, [])
            if not recipe_ings:
                continue

            matched_ings = []
            missing_ings = []

            for ing in recipe_ings:
                ing_words = set(ing.split())
                if ing in cleaned_pantry or bool(ing_words.intersection(cleaned_pantry)):
                    matched_ings.append(ing)
                else:
                    missing_ings.append(ing)

            # Deduplicate
            matched_ings = list(dict.fromkeys(matched_ings))
            missing_ings = list(dict.fromkeys(missing_ings))
            total_unique = len(matched_ings) + len(missing_ings)

            if total_unique == 0:
                continue

            match_pct = round((len(matched_ings) / total_unique) * 100, 1)

            if match_pct >= min_match_percent:
                results.append({
                    "recipe": recipe,
                    "match_percentage": match_pct,
                    "matched_count": len(matched_ings),
                    "missing_count": len(missing_ings),
                    "matched_ingredients": matched_ings,
                    "missing_ingredients": missing_ings
                })

        # Sort primarily by match percentage DESC, then by fewest missing ingredients ASC
        results.sort(key=lambda x: (-x['match_percentage'], x['missing_count']))
        return results[:limit]

class MacroMealOptimizer:
    """
    Heuristic optimizer for macro-balanced meal planning.
    Selects Morning, Afternoon, and Night meals to satisfy target calories and protein.
    """
    @staticmethod
    def generate_plan(
        recipes: List[Dict[str, Any]],
        target_calories: float = 2000.0,
        target_protein: float = 75.0,
        dietary_filter: str = None
    ) -> Dict[str, Any]:
        filtered = recipes
        if dietary_filter and dietary_filter.lower() != 'all':
            filtered = [
                r for r in recipes
                if dietary_filter.lower() in r.get('dietary_preference', '').lower()
            ]

        if len(filtered) < 3:
            filtered = recipes

        import random

        # Categorize by meals
        morning_pool = [
            r for r in filtered
            if any(term in r['food_name'].lower() or term in r.get('category', '').lower()
                   for term in ['idli', 'dosa', 'toast', 'oats', 'upma', 'poha', 'pancake', 'egg', 'paratha', 'sandwich', 'breakfast', 'smoothie'])
        ] or filtered

        afternoon_pool = [
            r for r in filtered
            if any(term in r['food_name'].lower() or term in r.get('category', '').lower()
                   for term in ['rice', 'biryani', 'curry', 'roti', 'dal', 'paneer', 'chicken', 'pasta', 'thali', 'lunch', 'pulao'])
        ] or filtered

        night_pool = [
            r for r in filtered
            if any(term in r['food_name'].lower() or term in r.get('category', '').lower()
                   for term in ['soup', 'salad', 'khichdi', 'curry', 'dinner', 'stew', 'wrap', 'chapati'])
        ] or filtered

        best_combo: Tuple[Dict, Dict, Dict] = None
        best_score = float('inf')

        # Run random heuristic sampling to find combo closest to macro targets
        trials = min(150, len(morning_pool) * len(afternoon_pool))
        for _ in range(trials):
            m = random.choice(morning_pool)
            a = random.choice(afternoon_pool)
            n = random.choice(night_pool)

            if m['id'] == a['id'] or a['id'] == n['id'] or m['id'] == n['id']:
                continue

            tot_cal = m.get('calories', 0) + a.get('calories', 0) + n.get('calories', 0)
            tot_pro = m.get('protein', 0) + a.get('protein', 0) + n.get('protein', 0)

            # Score = Caloric deviation penalty + Protein shortage penalty
            cal_diff = abs(tot_cal - target_calories)
            pro_shortage = max(0.0, target_protein - tot_pro) * 8.0  # weighted heavier
            score = cal_diff + pro_shortage

            if score < best_score:
                best_score = score
                best_combo = (m, a, n)

        if not best_combo:
            # Fallback to random 3 recipes
            sampled = random.sample(filtered, min(3, len(filtered)))
            best_combo = (sampled[0], sampled[1 % len(sampled)], sampled[2 % len(sampled)])

        m, a, n = best_combo
        total_calories = round(m.get('calories', 0) + a.get('calories', 0) + n.get('calories', 0), 1)
        total_protein = round(m.get('protein', 0) + a.get('protein', 0) + n.get('protein', 0), 1)
        total_carbs = round(m.get('carbohydrates', 0) + a.get('carbohydrates', 0) + n.get('carbohydrates', 0), 1)
        total_fats = round(m.get('fats', 0) + a.get('fats', 0) + n.get('fats', 0), 1)

        return {
            "morning": m,
            "afternoon": a,
            "night": n,
            "totals": {
                "calories": total_calories,
                "protein": total_protein,
                "carbohydrates": total_carbs,
                "fats": total_fats
            },
            "targets": {
                "calories": target_calories,
                "protein": target_protein
            }
        }

class DSAEngine:
    """
    Facade providing a unified interface to the Trie, Inverted Index,
    and Macro Optimizer data structures.
    """
    def __init__(self):
        self.trie = RecipeTrie()
        self.pantry_index = PantryInvertedIndex()
        self.optimizer = MacroMealOptimizer()
        self._recipes: List[Dict[str, Any]] = []

    def init_engine(self, recipes: List[Dict[str, Any]]):
        self._recipes = recipes
        self.pantry_index.build_index(recipes)
        for r in recipes:
            self.trie.insert(r['food_name'], r)

    def match_pantry(
        self,
        user_pantry: List[str],
        min_match_percent: float = 20.0,
        dietary_filter: str = None,
        limit: int = 15
    ) -> List[Dict[str, Any]]:
        return self.pantry_index.match_pantry(user_pantry, min_match_percent, dietary_filter, limit)

    def search_prefix(self, prefix: str, limit: int = 6) -> List[Dict[str, Any]]:
        return self.trie.search_prefix(prefix, limit)

    def generate_meal_plan(
        self,
        target_calories: float = 2000.0,
        target_protein: float = 75.0,
        dietary_filter: str = None
    ) -> Dict[str, Any]:
        return self.optimizer.generate_plan(self._recipes, target_calories, target_protein, dietary_filter)

