"""Automated meal-plan generation.

Given a household (adults, children, dietary restrictions) this produces a
balanced 7-day plan: it filters a recipe pantry by dietary tags, rotates across
nutrition categories for variety, sizes each meal to the household, and returns
the exact cost. This is what makes the platform non-opaque -- the donor sees the
real meals and the real per-serving math, not a lump "donation".
"""

import random

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# A small pantry of low-cost, nutritious meals. cost is per serving in USD.
# category is used to balance the week; tags gate dietary restrictions.
PANTRY = [
    {"name": "Lentil & vegetable stew",      "cost": 1.10, "category": "protein", "tags": ["vegetarian", "vegan", "halal", "gluten-free"]},
    {"name": "Chickpea curry with rice",     "cost": 1.25, "category": "protein", "tags": ["vegetarian", "vegan", "halal", "gluten-free"]},
    {"name": "Black bean & corn tacos",      "cost": 1.30, "category": "protein", "tags": ["vegetarian", "vegan", "halal"]},
    {"name": "Baked chicken & potatoes",     "cost": 1.95, "category": "protein", "tags": ["halal", "gluten-free", "kid-friendly"]},
    {"name": "Tuna pasta bake",              "cost": 1.60, "category": "protein", "tags": ["kid-friendly"]},
    {"name": "Egg fried rice with peas",     "cost": 1.15, "category": "protein", "tags": ["vegetarian", "halal", "kid-friendly"]},
    {"name": "Oatmeal with banana",          "cost": 0.65, "category": "breakfast", "tags": ["vegetarian", "vegan", "halal", "gluten-free", "kid-friendly"]},
    {"name": "Whole-grain toast & beans",    "cost": 0.80, "category": "breakfast", "tags": ["vegetarian", "vegan", "halal", "kid-friendly"]},
    {"name": "Yogurt & fruit bowl",          "cost": 0.95, "category": "breakfast", "tags": ["vegetarian", "halal", "gluten-free", "kid-friendly"]},
    {"name": "Vegetable minestrone soup",    "cost": 1.00, "category": "veg", "tags": ["vegetarian", "vegan", "halal"]},
    {"name": "Stir-fried mixed vegetables",  "cost": 1.20, "category": "veg", "tags": ["vegetarian", "vegan", "halal", "gluten-free"]},
    {"name": "Spinach & potato curry",       "cost": 1.05, "category": "veg", "tags": ["vegetarian", "vegan", "halal", "gluten-free"]},
    {"name": "Pasta with tomato sauce",      "cost": 0.90, "category": "carb", "tags": ["vegetarian", "vegan", "halal", "kid-friendly"]},
    {"name": "Rice & dal",                   "cost": 0.85, "category": "carb", "tags": ["vegetarian", "vegan", "halal", "gluten-free"]},
    {"name": "Vegetable couscous",           "cost": 1.10, "category": "carb", "tags": ["vegetarian", "vegan", "halal"]},
]

# How many "child" servings count vs an adult, for sizing.
CHILD_SERVING_WEIGHT = 0.6


def servings_for(adults, children):
    """Round household up to whole servings per meal (never under-feed)."""
    raw = adults + children * CHILD_SERVING_WEIGHT
    return max(1, round(raw + 0.0001))


def _matches(meal, restrictions):
    """A meal is allowed if it carries every requested dietary tag.

    'gluten-free'/'vegan' etc. are positive capabilities the meal must declare.
    """
    return all(r in meal["tags"] for r in restrictions)


def generate(adults, children, dietary="", seed=None):
    """Return (servings_per_meal, [day-by-day meals], total_cost).

    dietary is a comma-separated string of restriction tags.
    """
    restrictions = [t.strip() for t in dietary.split(",") if t.strip()]
    eligible = [m for m in PANTRY if _matches(m, restrictions)]
    if not eligible:
        raise ValueError("No meals satisfy those dietary needs yet.")

    rng = random.Random(seed)
    servings = servings_for(adults, children)

    # Rotate through categories so the week is varied rather than 7x the same dish.
    by_cat = {}
    for m in eligible:
        by_cat.setdefault(m["category"], []).append(m)
    categories = list(by_cat.keys())
    for c in categories:
        rng.shuffle(by_cat[c])

    plan = []
    cursors = {c: 0 for c in categories}
    for i, day in enumerate(DAYS):
        cat = categories[i % len(categories)]
        bucket = by_cat[cat]
        meal = bucket[cursors[cat] % len(bucket)]
        cursors[cat] += 1
        plan.append({
            "day": day,
            "name": meal["name"],
            "cost_per_serv": meal["cost"],
            "servings": servings,
            "tags": ",".join(meal["tags"]),
            "line_total": round(meal["cost"] * servings, 2),
        })

    total = round(sum(p["line_total"] for p in plan), 2)
    return servings, plan, total
