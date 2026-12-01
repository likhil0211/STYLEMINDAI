from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile

from ..config import settings
from ..models.schemas import AssistantRequest, MatchRequest
from ..services import assistant as assistant_svc
from ..services import image_analysis
from ..services.catalog import public
from ..services.taxonomy import CATEGORY_BY_SLUG, OCCASIONS
from ..utils.errors import ApiError

router = APIRouter(prefix="/api")


def _cat(request: Request):
    return request.app.state.catalog


def _check_category(c: Optional[str]):
    if c and c not in CATEGORY_BY_SLUG:
        raise ApiError("unknown_category", f"Unknown category '{c}'.", 422)


def _price_check(lo, hi):
    if lo is not None and hi is not None and lo > hi:
        raise ApiError("bad_price_range", "Minimum price is higher than maximum price.", 422)


async def _read_upload(file: UploadFile) -> bytes:
    limit, buf = settings.max_upload_mb * 1024 * 1024, bytearray()
    while chunk := await file.read(1024 * 256):
        buf += chunk
        if len(buf) > limit:
            raise ApiError("file_too_large", f"Image is larger than {settings.max_upload_mb} MB.", 413)
    return bytes(buf)


@router.get("/health")
def health(request: Request):
    cat = _cat(request); cat.reload()
    clip = request.app.state.clip.status()
    return {"status": "ok", "catalogue": {"products": len(cat.products), "skipped_records": len(cat.skipped), "skipped_sample": cat.skipped[:5]},
            "capabilities": {"colour_analysis": True, "garment_recognition": clip["loaded"] or clip["enabled"], "clip": clip, "external_ai_provider": None,
                             "assistant": "rule-based parser over the local catalogue"}}


@router.get("/facets")
def facets(request: Request):
    return _cat(request).facets() | {"all_categories": [{"slug": s, "label": v["label"], "group": v["group"]} for s, v in CATEGORY_BY_SLUG.items()], "all_occasions": OCCASIONS}


@router.get("/products")
def products(request: Request, q: Optional[str] = Query(None, max_length=120), category: Optional[str] = None, min_price: Optional[float] = Query(None, ge=0),
             max_price: Optional[float] = Query(None, ge=0), colour: Optional[str] = None, occasion: Optional[str] = None, store: Optional[str] = None,
             sort: str = "relevance", page: int = Query(1, ge=1), page_size: int = Query(24, ge=1, le=60)):
    _check_category(category); _price_check(min_price, max_price)
    if sort not in {"relevance", "price_asc", "price_desc", "discount"}:
        raise ApiError("bad_sort", "sort must be relevance, price_asc, price_desc or discount.", 422)
    res = _cat(request).search(q=q, category=category, min_price=min_price, max_price=max_price, colours=[colour] if colour else None, occasion=occasion, store=store,
                               sort=sort, page=page, page_size=page_size)
    if q and sort == "relevance":
        res["score_note"] = "Text relevance is used for ordering only; no match percentage is shown for text search."
    return res


@router.get("/products/{product_id}")
def product(request: Request, product_id: str):
    p = _cat(request).by_id.get(product_id)
    if not p:
        raise ApiError("not_found", "Product not found.", 404)
    return public(p)


@router.get("/products/{product_id}/similar")
def similar(request: Request, product_id: str, mode: str = Query("visual", pattern="^(visual|cheaper|premium|colour|pattern|silhouette)$"), limit: int = Query(12, ge=1, le=30)):
    try:
        items = _cat(request).similar(product_id, mode, limit)
    except KeyError:
        raise ApiError("not_found", "Product not found.", 404)
    return {"mode": mode, "items": items, "method_note": "Scores use image embeddings when both products have one, otherwise the documented attribute-match score."}


@router.get("/products/{product_id}/complete-look")
def complete_look(request: Request, product_id: str):
    try:
        return {"groups": _cat(request).complete_look(product_id)}
    except KeyError:
        raise ApiError("not_found", "Product not found.", 404)


@router.post("/analyze")
async def analyze(request: Request, file: UploadFile = File(...)):
    img = image_analysis.load_image(await _read_upload(file), settings.max_upload_mb * 1024 * 1024)
    return _analysis(request, img)


def _analysis(request: Request, img) -> dict:
    from ..services import clip_engine
    base = image_analysis.basic_analysis(img)
    clip = request.app.state.clip
    notes, items = [], []
    if clip.ensure_loaded():
        mode = "clip"
        items = clip_engine.detect_items(clip, img)
        if not items:
            notes.append("The model did not find a garment above its confidence threshold. Try a clearer, full-length photo.")
        notes.append("Accessories (bags, jewellery) are not detected. Footwear detection is low reliability.")
    else:
        mode = "colour_only"
        if clip.enabled and clip.error:
            notes.append(f"Garment recognition is enabled but the model failed to load: {clip.error}")
        else:
            notes.append("Garment recognition is not configured. Colours below are measured from the image; pick a category yourself to search. See README, \"Enable garment recognition\".")
    return {"mode": mode, **base, "items": items, "notes": notes}


@router.post("/search/image")
async def search_image(request: Request, file: UploadFile = File(...), category: Optional[str] = Form(None), min_price: Optional[float] = Form(None),
                       max_price: Optional[float] = Form(None), sort: str = Form("relevance"), page_size: int = Form(24)):
    _check_category(category); _price_check(min_price, max_price)
    img = image_analysis.load_image(await _read_upload(file), settings.max_upload_mb * 1024 * 1024)
    analysis = _analysis(request, img); cat = _cat(request)
    filt = dict(min_price=min_price, max_price=max_price, sort=sort, page_size=min(max(page_size, 1), 60))
    results = {}
    if analysis["items"]:
        for it in analysis["items"]:
            prof = {"category": it["category"], "colours": [c["name"] for c in it["colours"][:3]], **{k: v["label"] for k, v in it["attributes"].items() if k in ("pattern", "style", "silhouette")},
                    "occasion": [it["attributes"]["occasion"]["label"]] if "occasion" in it["attributes"] else []}
            it["profile"] = prof
            results[it["id"]] = cat.match(prof, embedding=it.pop("embedding", None), **filt)
    else:
        prof = {"category": category, "colours": [c["name"] for c in analysis["colours"][:3]]}
        analysis["items"] = [{"id": "colour-only", "category": category, "category_label": CATEGORY_BY_SLUG[category]["label"] if category else None, "group": None,
                              "confidence": None, "confidence_basis": None, "region": "whole image", "colours": analysis["colours"], "attributes": {}, "profile": prof}]
        results["colour-only"] = cat.match(prof, strict_category=bool(category), **filt)
    return {"analysis": analysis, "results": results, "catalogue_size": len(cat.products)}


@router.post("/match")
def match(request: Request, body: MatchRequest):
    _check_category(body.category); _price_check(body.min_price, body.max_price)
    return _cat(request).match(body.profile.model_dump(), embedding=body.embedding, category=body.category, min_price=body.min_price, max_price=body.max_price,
                               sort=body.sort, page=body.page, page_size=body.page_size)


@router.post("/assistant")
def assistant(request: Request, body: AssistantRequest):
    _check_category(body.category)
    if body.occasion and body.occasion not in OCCASIONS:
        raise ApiError("bad_occasion", "Unknown occasion.", 422)
    return assistant_svc.answer(_cat(request), body.message, budget_max=body.budget_max, occasion=body.occasion, category=body.category)
