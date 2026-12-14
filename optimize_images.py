"""Resize linked PNG photos to WebP and update their recipe records."""

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
IMAGES = DATA / "images"
SIZE = 1024
QUALITY = 82


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main():
    records = []
    for catalog_path in sorted(DATA.glob("recipes-*-*.json")):
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        for item in catalog["Results"]:
            url = item["PhotoUrl"]
            if not url.endswith(".png"):
                continue
            source = IMAGES / Path(url).name
            target = source.with_suffix(".webp")
            detail_path = DATA / "recipes" / f'{item["RecipeID"]}.json'
            detail = json.loads(detail_path.read_text(encoding="utf-8"))
            if not source.is_file() or detail["PhotoUrl"] != url or detail["ImageURL"] != url:
                raise ValueError(f'Image or detail mismatch for {item["RecipeID"]}')
            records.append((catalog_path, catalog, item, detail_path, detail, source, target))

    if not records:
        raise ValueError("No linked PNG images found")
    if len({source for *_, source, target in records}) != len(records):
        raise ValueError("A PNG image is linked to multiple recipes")

    # Finish and verify every image before changing any record or removing a PNG.
    for *_, source, target in records:
        with Image.open(source) as original:
            image = original.convert("RGB")
            image.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
            if image.width != image.height:
                raise ValueError(f"Expected a square image: {source}")
            image.save(target, "WEBP", quality=QUALITY, method=6)
        with Image.open(target) as converted:
            converted.load()
            if converted.format != "WEBP" or converted.size != (SIZE, SIZE):
                raise ValueError(f"Invalid converted image: {target}")

    changed_catalogs = {}
    for catalog_path, catalog, item, detail_path, detail, source, target in records:
        relative = f"/images/{target.name}"
        item["PhotoUrl"] = relative
        detail["PhotoUrl"] = relative
        detail["ImageURL"] = relative
        detail["MaxImageSquare"] = SIZE
        detail["ImageSquares"] = [SIZE]
        save_json(detail_path, detail)
        changed_catalogs[catalog_path] = catalog
    for path, catalog in changed_catalogs.items():
        save_json(path, catalog)

    # Only remove the original files that were linked and successfully converted.
    for *_, source, target in records:
        source.unlink()

    print(f"Converted and relinked {len(records)} images to {SIZE}px WebP (quality {QUALITY}).")


if __name__ == "__main__":
    main()
