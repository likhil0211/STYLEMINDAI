"""Convert a product feed CSV that YOU are permitted to use (affiliate feed, a retailer/partner export,
your own store) into data/products.json.

Usage:  python scripts/import_feed.py feed.csv [--out data/products.json] [--append]

Required columns: id,title,category,price,image_url,product_url
Optional columns: brand,store,original_price,currency,colours,pattern,fabric,style,silhouette,occasion,gender,tags
List columns (colours, occasion, tags) are separated by '|'.  `category` must be one of the slugs in
app/services/taxonomy.py (e.g. dress, kurta, jeans, sneakers). Invalid rows are reported, not silently fixed.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.services.catalog import normalise_product  # noqa: E402

LIST_COLS = ("colours", "occasion", "tags")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path"); ap.add_argument("--out", default="data/products.json"); ap.add_argument("--append", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    existing = json.loads(out.read_text(encoding="utf-8")) if a.append and out.exists() else []
    seen = {str(p["id"]) for p in existing}
    good, bad = [], []
    with open(a.csv_path, newline="", encoding="utf-8-sig") as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            rec = {k: (v.strip() if isinstance(v, str) else v) for k, v in row.items() if v not in (None, "")}
            for c in LIST_COLS:
                if c in rec: rec[c] = [x for x in rec[c].split("|") if x.strip()]
            try:
                p = normalise_product(rec)
                if p["id"] in seen: raise ValueError("duplicate id")
                seen.add(p["id"]); good.append({k: v for k, v in rec.items()})
            except ValueError as e:
                bad.append((n, str(e)))
    out.write_text(json.dumps(existing + good, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"imported {len(good)} products -> {out}  (skipped {len(bad)})")
    for n, why in bad[:25]: print(f"  row {n}: {why}")
    return 0 if good or not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
