"""Food safety rules. Pure functions: no database, no LLM."""

# Which food types each diet may eat. Jain is checked with its own flag.
ALLOWED_TYPES = {
    "veg": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}
ALIASES = {
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "milk": "dairy",
    "butter": "dairy",
    "cheese": "dairy",
    "cream": "dairy",
    "ghee": "dairy",
    "soya": "soy",
    "wheat": "gluten",
    "nuts": "tree_nut",
    "tree nuts": "tree_nut",
}

def normalise(allergen: str) -> str:
    word = allergen.strip().lower()
    return ALIASES.get(word, word)


def unsafe_reason(diet, user_allergens, food_type, is_jain, dish_allergens):
    """Return why a dish is unsafe, or None if it is allowed.

    dish_allergens=None means "unknown"; [] means "declared as none".
    """
    if diet == "jain":
        if is_jain is not True:
            return "not marked Jain-friendly"
    elif food_type not in ALLOWED_TYPES.get(diet, set()):
        return f"not suitable for a {diet} diet"

    mine = {normalise(a) for a in user_allergens}
    if mine:
        if dish_allergens is None:
            return "allergen information is missing"
        found = mine & {normalise(a) for a in dish_allergens}
        if found:
            return "contains " + ", ".join(sorted(found))
    return None
