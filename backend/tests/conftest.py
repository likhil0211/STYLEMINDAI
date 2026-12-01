import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _p(i, **kw):
    base = dict(id=i, title=f"Test item {i}", category="dress", price=1500, image_url="https://example.test/i.jpg", product_url="https://example.test/p")
    return base | kw


# Synthetic records used ONLY by the test-suite to exercise the logic. They are never shipped in data/.
TEST_PRODUCTS = [
    _p("d1", title="Black midi dress", colours=["black"], price=1800, original_price=2400, occasion=["party"], style="party", silhouette="fitted", pattern="solid"),
    _p("d2", title="Red floral dress", colours=["red"], price=1200, occasion=["casual", "date"], pattern="floral", silhouette="a-line"),
    _p("d3", title="Black formal maxi dress", colours=["black"], price=3200, occasion=["wedding", "formal"], style="formal", silhouette="a-line", pattern="solid"),
    _p("s1", title="Gold block heels", category="heels", colours=["beige"], price=900, occasion=["party", "wedding"], style="party"),
    _p("b1", title="Tan leather handbag", category="handbag", colours=["brown"], price=2100, occasion=["casual", "party"]),
    _p("j1", title="Blue slim jeans", category="jeans", colours=["blue"], price=1400, occasion=["casual", "college"], style="casual"),
    _p("t1", title="White cotton tee", category="t-shirt", colours=["white"], price=500, occasion=["casual", "college"], style="casual", fabric="cotton"),
    {"id": "bad1", "title": "No price", "category": "dress", "image_url": "https://example.test/i.jpg", "product_url": "https://example.test/p"},
]


def write_catalogue(tmp_path: Path, products=TEST_PRODUCTS) -> Path:
    p = tmp_path / "products.json"; p.write_text(json.dumps(products)); return p
