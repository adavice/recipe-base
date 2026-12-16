# Recipe API replacement

This project provides BigOven-compatible **read** endpoints using your own recipe records and locally served images. The `bigOven/` files are reference responses only; the server never returns their recipes or photos.

## Run

Requires Python 3.10 or newer. The API server needs no third-party packages. Image conversion tools require Pillow (`pip install Pillow`).

```powershell
python server.py
```

The default address is `http://127.0.0.1:8000`. Set `HOST`, `PORT`, and `PUBLIC_BASE_URL` as needed when deploying. Point the old client’s BigOven API base URL to this server. The `api_key` query parameter is accepted and ignored for compatibility.

## Supported endpoints

- `GET /recipes?pg=1&rpp=25`: response shape `{ "ResultCount": number, "Results": [...], "SpellSuggest": null }`.
- `GET /recipe/{id}`: full recipe response with the same keys and nested objects as the supplied detail fixtures.
- `GET /recipes/{id}`: alias for clients that use the newer route.
- `GET /images/{filename}`: locally hosted recipe image.

Search supports `title_kw`, `any_kw`, `include_primarycat`, `cuisine`, `include_ing`, `exclude_ing`, and `photos`. `pg` starts at 1. Unknown search parameters are ignored. This is a read-only replacement; BigOven account, grocery, review, and recipe mutation endpoints are not implemented.

## Catalog and details

`data/recipes-1-250.json` and `data/recipes-251-500.json` each contain 250 original catalog entries in the same structure as the supplied BigOven search response. Matching full recipe records are in `data/recipes/{RecipeID}.json`. Each record has ingredients and instructions, and `GET /recipe/{id}` serves it. These are original recipe drafts generated from the catalog titles using `generate_details.py`; review and test the cooking directions and quantities before publishing them as finished recipes.

Recipes 1–250 have generated 1024px WebP food photos in `data/images/`. Their catalog `PhotoUrl` and detail `PhotoUrl`/`ImageURL` fields contain relative `/images/<filename>` paths. Recipes 251–500 still have empty photo fields. All 500 recipes include estimated per-serving calories, protein, fat, carbohydrates, and sugar in their detail `NutritionInfo` objects. Ratings, reviews, favorites, and tries are zero because there is no user activity yet. The server converts local image paths to absolute URLs in responses. Use `python link_image.py RECIPE_ID SOURCE_PNG` to optimize and link each new photo.

Nutrition estimates are calculated by `estimate_nutrition.py` from ingredient amounts, the listed yield, and USDA FoodData Central SR Legacy values in `nutrition_usda_sr_legacy.zip`. `data/nutrition-reference.json` records the ingredient-to-food matches. Generic ingredient names, assumed piece weights, and a few proxy foods make these approximate. Review ingredient amounts and nutrition before publishing or using them for dietary decisions. The search catalogs have no nutrition fields because the supplied BigOven search response has none.

The full records are the source for search responses, so title and ingredient filters use their content. `WebURL` is `/recipe/<id>` until a public site URL is chosen. The `bigoven/` files remain examples for field structure only. Downloaded reference photos in `bigoven/images/` are excluded from Git by `.gitignore`.

Run `python validate.py` to check the catalog and any full detail records. The validation uses the fixture as a shape reference only. It does not add the fixture content to the API.
