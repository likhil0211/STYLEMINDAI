"""Add CLIP image embeddings to products.json so image search can rank by real visual similarity.

Needs: pip install -r requirements-clip.txt, internet access to fetch product images, and the right to
download those images (use your own feed's image URLs). Run with the SAME CLIP_MODEL used by the API.

Usage: python scripts/embed_catalog.py [--only-missing]
"""
import argparse
import io
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image  # noqa: E402

from app.config import settings  # noqa: E402
from app.services.clip_engine import ClipEngine  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--only-missing", action="store_true"); a = ap.parse_args()
    engine = ClipEngine(settings.clip_model, settings.clip_pretrained, True)
    if not engine.ensure_loaded():
        print("Could not load the CLIP model:", engine.error); return 1
    path = settings.catalog_path
    data = json.loads(path.read_text(encoding="utf-8")); ok = fail = 0
    for rec in data:
        if a.only_missing and rec.get("embedding"): continue
        try:
            req = urllib.request.Request(rec["image_url"], headers={"User-Agent": "StylemindEmbedder/1.0"})
            img = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=20).read())).convert("RGB")
            rec["embedding"] = [round(x, 5) for x in engine.embed(img)]; ok += 1
        except Exception as e:
            fail += 1; print(f"  {rec.get('id')}: {type(e).__name__}: {e}")
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"embedded {ok}, failed {fail}"); return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
