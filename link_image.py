"""Optimize one generated PNG and link its recipe records."""

import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def main(recipe_id, source):
    source = Path(source)
    if not source.is_file():
        raise ValueError(f"Image not found: {source}")
    with Image.open(source) as image:
        if image.format != "PNG":
            raise ValueError("Expected a PNG image")
        width, height = image.size
    if width != height or width < 512:
        raise ValueError(f"Expected a square image, got {width}x{height}")

    found = []
    for catalog_path in sorted(DATA.glob("recipes-*-*.json")):
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        item = next((item for item in catalog["Results"] if item["RecipeID"] == recipe_id), None)
        if item is not None:
            found.append((catalog_path, catalog, item))
    if len(found) != 1:
        raise ValueError(f"Recipe ID {recipe_id} is not in the catalog")
    catalog_path, catalog, item = found[0]
    detail_path = DATA / "recipes" / f"{recipe_id}.json"
    detail = json.loads(detail_path.read_text(encoding="utf-8"))
    if detail["RecipeID"] != recipe_id or detail["Title"] != item["Title"]:
        raise ValueError(f"Catalog/detail mismatch for {recipe_id}")
    if item["PhotoUrl"] or detail["PhotoUrl"] or detail["ImageURL"]:
        raise ValueError(f"Recipe {recipe_id} already has an image")

    slug = re.sub(r"[^a-z0-9]+", "-", item["Title"].lower()).strip("-")
    filename = f"{recipe_id}-{slug}.webp"
    destination = DATA / "images" / filename
    if destination.exists():
        raise ValueError(f"Destination already exists: {destination}")
    with Image.open(source) as original:
        optimized = original.convert("RGB")
        optimized.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        optimized.save(destination, "WEBP", quality=82, method=6)
    relative = f"/images/{filename}"
    item["PhotoUrl"] = relative
    detail["PhotoUrl"] = relative
    detail["ImageURL"] = relative
    detail["MaxImageSquare"] = optimized.width
    detail["ImageSquares"] = [optimized.width]
    detail_path.write_text(json.dumps(detail, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(f"Linked {recipe_id}: {relative}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python link_image.py RECIPE_ID SOURCE_PNG")
    main(int(sys.argv[1]), sys.argv[2])
