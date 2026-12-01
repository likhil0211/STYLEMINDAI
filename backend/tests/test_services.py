import io

import numpy as np
import pytest
from PIL import Image

from app.services import assistant, image_analysis
from app.services.catalog import Catalog
from app.utils.errors import ApiError

from conftest import write_catalogue


@pytest.fixture
def cat(tmp_path):
    return Catalog(write_catalogue(tmp_path))


def png(img: Image.Image, fmt="PNG") -> bytes:
    b = io.BytesIO(); img.save(b, fmt); return b.getvalue()


# ---- catalogue -----------------------------------------------------------
def test_invalid_records_are_skipped_and_reported(cat):
    assert len(cat.products) == 7
    assert cat.skipped and "price" in cat.skipped[0]["reason"]


def test_discount_only_when_original_price_is_higher(cat):
    assert cat.by_id["d1"]["discount_percent"] == 25
    assert cat.by_id["d2"]["discount_percent"] is None


def test_filters_budget_and_category(cat):
    r = cat.search(category="dress", max_price=2000)
    assert {p["id"] for p in r["items"]} == {"d1", "d2"}
    assert cat.search(min_price=3000)["total"] == 1


def test_text_search_and_sorting(cat):
    assert cat.search(q="black dress")["items"][0]["id"] in {"d1", "d3"}
    prices = [p["price"] for p in cat.search(category="dress", sort="price_asc")["items"]]
    assert prices == sorted(prices)
    assert cat.search(q="zebra spaceship")["total"] == 0


def test_pagination(cat):
    r = cat.search(page=1, page_size=3)
    assert len(r["items"]) == 3 and r["has_more"] and r["total"] == 7
    assert not cat.search(page=3, page_size=3)["has_more"]


def test_match_requires_category_and_ranks_by_attributes(cat):
    r = cat.match({"category": "dress", "colours": ["black"], "occasion": ["wedding"]})
    assert [p["id"] for p in r["items"]][0] == "d3"
    assert all(p["category"] == "dress" for p in r["items"])
    assert all(p["score_method"] == "attribute_match" for p in r["items"])


def test_unknown_attributes_do_not_count_as_matches(cat):
    s_known = cat.match({"category": "dress", "pattern": "floral"})["items"]
    assert s_known[0]["id"] == "d2" and s_known[0]["score"] == 1.0
    assert [p["score"] for p in s_known if p["id"] == "d3"] == [0.4 / 0.5 * 0.0 + 0.4 / 0.5]  # category matches, pattern unknown -> 0.8


def test_cheaper_alternatives_are_actually_cheaper(cat):
    alts = cat.similar("d3", "cheaper")
    assert alts and all(a["price"] < 3200 for a in alts)


def test_embedding_cosine_used_only_when_both_have_embeddings(tmp_path):
    prods = [dict(p) for p in __import__("conftest").TEST_PRODUCTS[:3]]
    prods[0]["embedding"] = [1, 0]; prods[1]["embedding"] = [0.9, 0.1]; prods[2]["embedding"] = [0, 1]
    c = Catalog(write_catalogue(tmp_path, prods))
    res = c.similar("d1", "visual")
    assert res[0]["id"] == "d2" and res[0]["score_method"] == "embedding_cosine"


def test_complete_look_returns_other_groups(cat):
    groups = {g["group"] for g in cat.complete_look("d1")}
    assert groups == {"footwear", "accessory"} and "full" not in groups


# ---- assistant -----------------------------------------------------------
@pytest.mark.parametrize("text,expect", [("black formal dress under ₹2,000", (None, 2000)), ("jeans below rs 1.5k", (None, 1500)),
                                          ("tops between 500 and 1500", (500, 1500)), ("kurta above 3000", (3000, None)), ("something nice", (None, None))])
def test_budget_parsing(text, expect):
    assert assistant.parse_budget(text) == expect


def test_assistant_filters_from_message(cat):
    r = assistant.answer(cat, "Find a black dress under ₹2,000")
    assert r["state"] == "ok" and r["filters"]["category"] == "dress" and r["filters"]["colours"] == ["black"]
    assert [i["id"] for g in r["groups"] for i in g["items"]] == ["d1"]


def test_assistant_no_result_reports_real_relaxed_counts(cat):
    r = assistant.answer(cat, "Find a black formal dress under ₹2,000")  # the only black formal dress costs 3200
    assert r["state"] == "no_results" and "1 item without the budget" in r["reply"]


def test_ui_selection_overrides_parsed_budget(cat):
    r = assistant.answer(cat, "black dress under 1000", budget_max=2000)
    assert r["filters"]["max_price"] == 2000 and r["state"] == "ok"


def test_assistant_reports_no_results_honestly(cat):
    r = assistant.answer(cat, "red saree under 100")
    assert r["state"] == "no_results" and "No catalogue items" in r["reply"]


def test_assistant_says_when_catalogue_empty(tmp_path):
    r = assistant.answer(Catalog(write_catalogue(tmp_path, [])), "black dress")
    assert r["state"] == "catalogue_empty" and r["groups"] == []


def test_assistant_outfit_intent_spans_groups(cat):
    r = assistant.answer(cat, "wedding guest outfit")
    labels = {g["label"] for g in r["groups"]}
    assert "Footwear" in labels and "Dresses & ethnic wear" in labels


def test_indian_number_format():
    assert assistant._fmt(1234567) == "12,34,567" and assistant._fmt(2000) == "2,000" and assistant._fmt(950) == "950"


# ---- image analysis (real pixels, no model) -------------------------------
def solid_on_white(rgb, size=200):
    img = Image.new("RGB", (size, size), (255, 255, 255))
    img.paste(Image.new("RGB", (100, 140), rgb), (50, 30)); return img


def test_dominant_colour_of_red_garment_on_white():
    out = image_analysis.dominant_colours(solid_on_white((200, 30, 40)))
    assert out["background_removed"] and out["colours"][0]["name"] == "red" and out["colours"][0]["share"] > 0.9


def test_navy_and_black_are_distinguished():
    assert image_analysis.dominant_colours(solid_on_white((25, 35, 90)))["colours"][0]["name"] == "navy"
    assert image_analysis.dominant_colours(solid_on_white((20, 20, 22)))["colours"][0]["name"] == "black"


def test_two_colour_garment_reports_both():
    img = Image.new("RGB", (200, 200), (255, 255, 255))
    img.paste(Image.new("RGB", (100, 70), (200, 30, 40)), (50, 30)); img.paste(Image.new("RGB", (100, 70), (50, 100, 200)), (50, 100))
    names = {c["name"] for c in image_analysis.dominant_colours(img)["colours"]}
    assert {"red", "blue"} <= names


def test_pattern_heuristic_solid_vs_striped():
    assert image_analysis.pattern_heuristic(solid_on_white((200, 30, 40)))["label"] == "solid"
    img = Image.new("RGB", (200, 200), (255, 255, 255)); garment = Image.new("RGB", (100, 140), (20, 20, 20))
    for x in range(0, 100, 10): garment.paste((240, 240, 240), (x, 0, x + 5, 140))
    img.paste(garment, (50, 30))
    assert image_analysis.pattern_heuristic(img)["label"] == "multi-colour / patterned"


def test_load_image_validation():
    ok = png(Image.new("RGB", (100, 100), "red"))
    assert image_analysis.load_image(ok, 10**6).size == (100, 100)
    for bad, code in ((b"", "empty_file"), (b"not an image at all", "invalid_image"), (png(Image.new("RGB", (100, 100)), "GIF"), "unsupported_format"),
                      (png(Image.new("RGB", (20, 20))), "image_too_small"), (ok * 1, "file_too_large")):
        with pytest.raises(ApiError) as e:
            image_analysis.load_image(bad, 10 if code == "file_too_large" else 10**6)
        assert e.value.code == code
    assert image_analysis.load_image(png(Image.new("RGB", (100, 100), "blue"), "WEBP"), 10**6).mode == "RGB"
    assert image_analysis.load_image(png(Image.new("RGBA", (100, 100), (255, 0, 0, 0))), 10**6).getpixel((5, 5)) == (255, 255, 255)
