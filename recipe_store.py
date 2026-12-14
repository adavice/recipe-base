"""Load private recipe content and project it into BigOven response shapes."""

import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
RECIPE_DIR = ROOT / "data" / "recipes"
IMAGE_DIR = ROOT / "data" / "images"
CATALOG_DIR = ROOT / "data"
REFERENCE_DIR = ROOT / "bigOven"

DETAIL_KEYS = set(json.loads((REFERENCE_DIR / "198644.json").read_text(encoding="utf-8")))
DETAIL_EXAMPLES = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(REFERENCE_DIR.glob("[0-9]*.json"))]
SEARCH_EXAMPLE = json.loads((REFERENCE_DIR / "bigoven.1-250.json").read_text(encoding="utf-8"))["Results"][0]
SEARCH_KEYS = tuple(SEARCH_EXAMPLE)
POSTER_KEYS = tuple(SEARCH_EXAMPLE["Poster"])


def image_name(value):
    path = urlparse(value or "").path
    if not path.startswith("/images/"):
        return None
    name = path.removeprefix("/images/")
    return name if name and name == Path(name).name else None


def check_shape(value, examples, location):
    """Require the same object keys at every populated fixture level."""
    populated = [example for example in examples if example is not None]
    if value is None or not populated:
        return
    example = populated[0]
    if isinstance(example, dict):
        if not isinstance(value, dict) or set(value) != set(example):
            raise ValueError(f"{location}: object fields differ from fixture")
        for key, child in value.items():
            check_shape(child, [item.get(key) for item in populated if isinstance(item, dict)], f"{location}.{key}")
    elif isinstance(example, list):
        if not isinstance(value, list):
            raise ValueError(f"{location}: expected an array")
        children = [child for item in populated if isinstance(item, list) for child in item]
        for index, child in enumerate(value):
            check_shape(child, children, f"{location}[{index}]")


def validate_recipe(recipe, source):
    if not isinstance(recipe, dict):
        raise ValueError(f"{source}: recipe must be a JSON object")
    missing, extra = DETAIL_KEYS - recipe.keys(), recipe.keys() - DETAIL_KEYS
    if missing or extra:
        raise ValueError(f"{source}: detail keys differ; missing={sorted(missing)}, extra={sorted(extra)}")
    check_shape(recipe, DETAIL_EXAMPLES, source)
    if not isinstance(recipe["RecipeID"], int) or isinstance(recipe["RecipeID"], bool):
        raise ValueError(f"{source}: RecipeID must be an integer")
    if not isinstance(recipe["Poster"], dict) or not set(POSTER_KEYS) <= recipe["Poster"].keys():
        raise ValueError(f"{source}: Poster is missing search fields")
    if not isinstance(recipe["Ingredients"], list):
        raise ValueError(f"{source}: Ingredients must be an array")
    for field in ("ImageURL", "PhotoUrl"):
        if recipe[field] == "":
            continue  # Images have not been produced for this recipe yet.
        name = image_name(recipe[field])
        if name is None or not (IMAGE_DIR / name).is_file():
            raise ValueError(f"{source}: {field} must point to an existing /images/<filename> file")
    return recipe


def load_recipes():
    recipes = {}
    for path in sorted(RECIPE_DIR.glob("*.json")):
        recipe = validate_recipe(json.loads(path.read_text(encoding="utf-8")), path.name)
        recipe_id = recipe["RecipeID"]
        if recipe_id in recipes:
            raise ValueError(f"Duplicate RecipeID {recipe_id}")
        recipes[recipe_id] = recipe
    return recipes


def load_catalog():
    catalog = {}
    for catalog_file in sorted(CATALOG_DIR.glob("recipes-*-*.json")):
        data = json.loads(catalog_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or set(data) != {"ResultCount", "Results", "SpellSuggest"}:
            raise ValueError(f"{catalog_file.name}: invalid search response fields")
        if not isinstance(data["Results"], list) or data["ResultCount"] != len(data["Results"]):
            raise ValueError(f"{catalog_file.name}: ResultCount must equal Results length")
        for item in data["Results"]:
            if not isinstance(item, dict) or set(item) != set(SEARCH_KEYS):
                raise ValueError(f"{catalog_file.name}: search result fields differ from fixture")
            if not isinstance(item["Poster"], dict) or set(item["Poster"]) != set(POSTER_KEYS):
                raise ValueError(f"{catalog_file.name}: poster fields differ from fixture")
            recipe_id = item["RecipeID"]
            if not isinstance(recipe_id, int) or isinstance(recipe_id, bool) or recipe_id in catalog:
                raise ValueError(f"{catalog_file.name}: duplicate or invalid RecipeID {recipe_id}")
            catalog[recipe_id] = item
    return catalog


def public_recipe(recipe, base_url):
    result = dict(recipe)
    for field in ("ImageURL", "PhotoUrl", "WebURL"):
        value = result.get(field)
        if isinstance(value, str) and value.startswith("/"):
            result[field] = base_url + value
    return result


def search_item(recipe):
    if "YieldNumber" not in recipe:
        return {key: recipe[key] for key in SEARCH_KEYS}
    values = dict(recipe)
    values["Poster"] = {key: recipe["Poster"].get(key) for key in POSTER_KEYS}
    values["Servings"] = recipe["YieldNumber"]
    values["TotalTries"] = 0
    for key in ("IsPrivate", "IsRecipeScan", "IsBookmark"):
        values[key] = bool(values[key])
    values["Microcategory"] = values["Microcategory"] or ""
    return {key: values[key] for key in SEARCH_KEYS}


def search(recipes, params):
    matches = list(recipes.values())
    for query_key, fields in (("title_kw", ("Title",)), ("any_kw", ("Title", "Description", "Instructions")),
                              ("include_primarycat", ("Category",)), ("cuisine", ("Cuisine",))):
        query = params.get(query_key, [""])[0].strip().casefold()
        if query:
            matches = [r for r in matches if any(query in str(r.get(field) or "").casefold() for field in fields)]
    for query_key, include in (("include_ing", True), ("exclude_ing", False)):
        names = [x.strip().casefold() for x in params.get(query_key, [""])[0].split(",") if x.strip()]
        if names:
            def has_ingredients(recipe):
                haystack = " ".join(str(i.get("Name") or "") for i in recipe.get("Ingredients", [])).casefold()
                return all(name in haystack for name in names) if include else not any(name in haystack for name in names)
            matches = [r for r in matches if has_ingredients(r)]
    if params.get("photos", [""])[0] == "1":
        matches = [r for r in matches if r.get("PhotoUrl")]
    matches.sort(key=lambda r: r["RecipeID"])
    return matches
