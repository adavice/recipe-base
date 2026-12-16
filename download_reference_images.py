"""Download the photo URLs in the BigOven reference catalog for local inspection."""

import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "bigOven" / "bigoven.1-250.json"
DESTINATION = ROOT / "bigOven" / "images"


def download(item):
    url = item["PhotoUrl"]
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "photos.bigoven.com":
        raise ValueError(f"Unexpected image host: {url}")
    filename = f'{item["RecipeID"]}-{Path(parsed.path).name}'
    path = DESTINATION / filename
    if path.is_file():
        try:
            with Image.open(path) as image:
                image.verify()
            return item["RecipeID"], filename, url, path.stat().st_size
        except Exception:
            pass

    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.headers.get_content_type() != "image/jpeg":
                    raise ValueError(f"Unexpected content type for {url}")
                content = response.read(25_000_001)
                if len(content) > 25_000_000:
                    raise ValueError(f"Image too large: {url}")
            temporary = path.with_suffix(".download")
            temporary.write_bytes(content)
            with Image.open(temporary) as image:
                image.verify()
            temporary.replace(path)
            return item["RecipeID"], filename, url, len(content)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


def main():
    items = json.loads(CATALOG.read_text(encoding="utf-8"))["Results"]
    DESTINATION.mkdir(exist_ok=True)
    results = []
    failures = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(download, item): item for item in items}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:
                failures.append((futures[future]["RecipeID"], str(error)))
            if (len(results) + len(failures)) % 25 == 0:
                print(f"Processed {len(results) + len(failures)}/{len(items)}; failed {len(failures)}", flush=True)

    manifest = [
        {"RecipeID": recipe_id, "PhotoUrl": url, "LocalImage": f"images/{filename}", "Bytes": size}
        for recipe_id, filename, url, size in sorted(results)
    ]
    (ROOT / "bigOven" / "image-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Downloaded {len(results)}/{len(items)} images; {sum(row['Bytes'] for row in manifest) / 1048576:.1f} MiB total.")
    if failures:
        print("Failures:", failures)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
