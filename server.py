"""Small dependency-free HTTP server for the replacement recipe API."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from recipe_store import IMAGE_DIR, image_name, load_catalog, load_recipes, public_recipe, search, search_item


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-BigOven-API-Key")
        self.end_headers()

    def do_GET(self):
        url = urlsplit(self.path)
        path = unquote(url.path)
        params = parse_qs(url.query)
        base = os.getenv("PUBLIC_BASE_URL", f"http://{self.headers.get('Host', '127.0.0.1:8000')}").rstrip("/")

        if path.startswith("/images/"):
            name = image_name(path)
            file = IMAGE_DIR / name if name else None
            if file is None or not file.is_file():
                return self.send_json(404, {"Message": "Image not found"})
            mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(file.suffix.lower())
            if mime is None:
                return self.send_json(404, {"Message": "Image not found"})
            body = file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return

        try:
            recipes = load_recipes()
            catalog = load_catalog()
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return self.send_json(500, {"Message": f"Invalid recipe catalog: {exc}"})

        if path == "/recipes":
            try:
                page = int(params.get("pg", ["1"])[0])
                per_page = int(params.get("rpp", ["25"])[0])
                if page < 1 or not 1 <= per_page <= 250:
                    raise ValueError
            except ValueError:
                return self.send_json(400, {"Message": "pg must be >= 1 and rpp must be 1..250"})
            matches = search({**catalog, **recipes}, params)
            offset = (page - 1) * per_page
            results = [search_item(public_recipe(r, base)) for r in matches[offset:offset + per_page]]
            return self.send_json(200, {"ResultCount": len(matches), "Results": results, "SpellSuggest": None})

        parts = path.strip("/").split("/")
        if len(parts) == 2 and parts[0] in ("recipe", "recipes") and parts[1].isdigit():
            recipe = recipes.get(int(parts[1]))
            if recipe is None:
                return self.send_json(404, {"Message": "Recipe not found"})
            return self.send_json(200, public_recipe(recipe, base))
        return self.send_json(404, {"Message": "Not found"})


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    print(f"Recipe API listening on http://{host}:{port}", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
