"""HTTP-level tests (need fastapi + httpx: `pip install -r requirements-dev.txt`)."""
import io

import pytest
from PIL import Image

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.services.catalog import Catalog  # noqa: E402

from conftest import write_catalogue  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app.state.catalog = Catalog(write_catalogue(tmp_path))
    return TestClient(app)


def img_bytes(fmt="PNG", size=(200, 200), color="red"):
    b = io.BytesIO(); Image.new("RGB", size, color).save(b, fmt); return b.getvalue()


def test_health(client):
    j = client.get("/api/health").json()
    assert j["status"] == "ok" and j["catalogue"]["products"] == 7 and j["capabilities"]["clip"]["loaded"] is False


def test_products_filtering_and_validation(client):
    assert client.get("/api/products", params={"category": "dress", "max_price": 2000}).json()["total"] == 2
    assert client.get("/api/products", params={"category": "nope"}).status_code == 422
    assert client.get("/api/products", params={"min_price": 5000, "max_price": 100}).json()["error"]["code"] == "bad_price_range"
    assert client.get("/api/products", params={"sort": "magic"}).status_code == 422
    assert client.get("/api/products/zzz").status_code == 404


def test_upload_validation(client):
    r = client.post("/api/analyze", files={"file": ("x.gif", img_bytes("GIF"), "image/gif")}); assert r.status_code == 415
    r = client.post("/api/analyze", files={"file": ("x.png", b"garbage", "image/png")}); assert r.json()["error"]["code"] == "invalid_image"
    r = client.post("/api/analyze", files={"file": ("x.png", img_bytes(size=(20, 20)), "image/png")}); assert r.status_code == 422


def test_analyze_is_honest_without_clip(client):
    j = client.post("/api/analyze", files={"file": ("x.png", img_bytes(), "image/png")}).json()
    assert j["mode"] == "colour_only" and j["items"] == [] and j["colours"][0]["name"] == "red"
    assert any("not configured" in n for n in j["notes"])


def test_image_search_colour_only_with_chosen_category(client):
    j = client.post("/api/search/image", files={"file": ("x.png", img_bytes(color=(200, 30, 40)), "image/png")}, data={"category": "dress"}).json()
    res = j["results"]["colour-only"]
    assert res["items"][0]["id"] == "d2" and res["items"][0]["score_method"] == "attribute_match"


def test_assistant_and_cors(client):
    j = client.post("/api/assistant", json={"message": "black dress under 2000"}).json()
    assert j["state"] == "ok" and j["groups"][0]["items"][0]["id"] == "d1"
    assert client.post("/api/assistant", json={"message": "x"}).status_code == 422
    h = client.options("/api/health", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"}).headers
    assert h.get("access-control-allow-origin") == "http://localhost:5173"
