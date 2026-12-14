"""Validate the future content catalog without importing fixture recipes."""

from recipe_store import load_catalog, load_recipes

if __name__ == "__main__":
    recipes = load_recipes()
    catalog = load_catalog()
    print(f"Validated {len(catalog)} catalog item(s) and {len(recipes)} full recipe(s).")
