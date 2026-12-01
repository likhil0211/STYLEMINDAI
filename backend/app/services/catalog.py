"""JSON product catalogue: validation, text search, filtering, similarity and Complete the Look.

Nothing here invents data. Scores are computed from the attributes stored in products.json
(or from embeddings, when they have been added with scripts/embed_catalog.py) and every result
states how its score was computed.
"""
from __future__ import annotations

import json
import math
import re
import threading
from pathlib import Path
from typing import Any, Iterable

from .taxonomy import CATEGORY_BY_SLUG, COLOUR_ALIASES, COLOURS, COMPLEMENTS, GROUP_LABELS, NEUTRAL_COLOURS

REQUIRED = ("id", "title", "category", "price", "image_url", "product_url")
# Weights of the documented attribute-match score (see README, "How scores are calculated").
WEIGHTS = {"category": 0.40, "colours": 0.25, "pattern": 0.10, "silhouette": 0.10, "style": 0.10, "occasion": 0.05}
SORTS = {"relevance", "price_asc", "price_desc", "discount"}


def norm_colour(c: str) -> str:
    c = c.strip().lower()
    c = COLOUR_ALIASES.get(c, c)
    return c


def _as_list(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        v = [v]
    return [str(x).strip().lower() for x in v if str(x).strip()]


def normalise_product(raw: dict) -> dict:
    """Validate one raw record. Raises ValueError with a reason if unusable."""
    missing = [k for k in REQUIRED if raw.get(k) in (None, "")]
    if missing:
        raise ValueError(f"missing {', '.join(missing)}")
    if raw["category"] not in CATEGORY_BY_SLUG:
        raise ValueError(f"unknown category '{raw['category']}'")
    try:
        price = float(raw["price"])
    except (TypeError, ValueError):
        raise ValueError("price is not a number")
    if price <= 0:
        raise ValueError("price must be positive")
    for k in ("image_url", "product_url"):
        if not re.match(r"^https?://", str(raw[k])):
            raise ValueError(f"{k} must be an http(s) URL")
    orig = raw.get("original_price")
    orig = float(orig) if orig not in (None, "") else None
    p = {
        "id": str(raw["id"]), "title": str(raw["title"]).strip(), "brand": raw.get("brand") or None, "store": raw.get("store") or None,
        "category": raw["category"], "group": CATEGORY_BY_SLUG[raw["category"]]["group"],
        "price": price, "original_price": orig if orig and orig > price else None, "currency": raw.get("currency") or "INR",
        "image_url": raw["image_url"], "product_url": raw["product_url"],
        "colours": sorted({norm_colour(c) for c in _as_list(raw.get("colours"))}),
        "pattern": (raw.get("pattern") or "").strip().lower() or None, "fabric": (raw.get("fabric") or "").strip().lower() or None,
        "style": (raw.get("style") or "").strip().lower() or None, "silhouette": (raw.get("silhouette") or "").strip().lower() or None,
        "occasion": _as_list(raw.get("occasion")), "gender": (raw.get("gender") or "").strip().lower() or None,
        "tags": _as_list(raw.get("tags")), "embedding": raw.get("embedding") or None,
    }
    p["discount_percent"] = round(100 * (1 - price / p["original_price"])) if p["original_price"] else None
    return p


def public(p: dict) -> dict:
    return {k: v for k, v in p.items() if k != "embedding"} | {"has_embedding": bool(p.get("embedding"))}


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\-]+", text.lower())


def _jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def _cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def profile_score(profile: dict, product: dict) -> tuple[float, list[str]]:
    """Attribute-match score in [0,1].

    Only attributes present in the *query profile* count (weights are renormalised over them).
    If the product lacks an attribute the profile has, that attribute scores 0 — unknown is not a match.
    Returns (score, names of attributes that matched).
    """
    got, total, matched = 0.0, 0.0, []
    if profile.get("category"):
        total += WEIGHTS["category"]
        if profile["category"] == product["category"]:
            got += WEIGHTS["category"]; matched.append("category")
    if profile.get("colours"):
        total += WEIGHTS["colours"]
        s = _jaccard({norm_colour(c) for c in profile["colours"]}, product["colours"])
        got += WEIGHTS["colours"] * s
        if s > 0: matched.append("colours")
    for k in ("pattern", "silhouette", "style"):
        if profile.get(k):
            total += WEIGHTS[k]
            if product.get(k) == str(profile[k]).lower():
                got += WEIGHTS[k]; matched.append(k)
    if profile.get("occasion"):
        total += WEIGHTS["occasion"]
        s = _jaccard(_as_list(profile["occasion"]), product["occasion"])
        got += WEIGHTS["occasion"] * s
        if s > 0: matched.append("occasion")
    return (got / total if total else 0.0), matched


class Catalog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._mtime = None
        self._lock = threading.Lock()
        self.products: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.skipped: list[dict] = []
        self._df: dict[str, int] = {}
        self._docs: dict[str, set[str]] = {}
        self.reload(force=True)

    # ---- loading -------------------------------------------------------
    def reload(self, force: bool = False) -> None:
        with self._lock:
            mtime = self.path.stat().st_mtime if self.path.exists() else None
            if not force and mtime == self._mtime:
                return
            self._mtime = mtime
            self.products, self.skipped = [], []
            raw: list = []
            if self.path.exists():
                try:
                    raw = json.loads(self.path.read_text(encoding="utf-8"))
                except json.JSONDecodeError as e:
                    self.skipped.append({"id": None, "reason": f"products.json is not valid JSON: {e}"})
            seen = set()
            for i, r in enumerate(raw if isinstance(raw, list) else []):
                try:
                    p = normalise_product(r)
                    if p["id"] in seen:
                        raise ValueError("duplicate id")
                    seen.add(p["id"]); self.products.append(p)
                except (ValueError, AttributeError, TypeError) as e:
                    self.skipped.append({"id": (r or {}).get("id") if isinstance(r, dict) else i, "reason": str(e)})
            self.by_id = {p["id"]: p for p in self.products}
            self._docs = {p["id"]: set(self._doc_tokens(p)) for p in self.products}
            self._df = {}
            for toks in self._docs.values():
                for t in toks:
                    self._df[t] = self._df.get(t, 0) + 1

    @staticmethod
    def _doc_tokens(p: dict) -> list[str]:
        cat = CATEGORY_BY_SLUG[p["category"]]
        parts = [p["title"], p.get("brand") or "", p.get("store") or "", cat["label"], *cat["synonyms"], *p["colours"], p.get("pattern") or "",
                 p.get("fabric") or "", p.get("style") or "", p.get("silhouette") or "", *p["occasion"], *p["tags"], p.get("gender") or ""]
        return _tokens(" ".join(parts))

    # ---- querying ------------------------------------------------------
    def text_score(self, q: str, p: dict) -> float:
        toks = _tokens(q)
        if not toks:
            return 0.0
        n, doc, score = max(len(self.products), 1), self._docs[p["id"]], 0.0
        for t in toks:
            idf = math.log(1 + n / (1 + self._df.get(t, 0)))
            if t in doc:
                score += idf
            elif len(t) >= 4 and any(d.startswith(t) for d in doc):
                score += 0.5 * idf
        return score

    def filter(self, *, q: str | None = None, category: str | None = None, group: str | None = None, min_price: float | None = None,
               max_price: float | None = None, colours: list[str] | None = None, occasion: str | None = None, store: str | None = None,
               ) -> list[tuple[dict, float]]:
        self.reload()
        out = []
        cols = {norm_colour(c) for c in colours or []}
        for p in self.products:
            if category and p["category"] != category: continue
            if group and p["group"] != group: continue
            if min_price is not None and p["price"] < min_price: continue
            if max_price is not None and p["price"] > max_price: continue
            if cols and not cols & set(p["colours"]): continue
            if occasion and occasion.lower() not in p["occasion"]: continue
            if store and (p.get("store") or "").lower() != store.lower(): continue
            s = 0.0
            if q and q.strip():
                s = self.text_score(q, p)
                if s <= 0: continue
            out.append((p, s))
        return out

    @staticmethod
    def sort(rows: list[tuple[dict, float]], sort: str) -> list[tuple[dict, float]]:
        if sort == "price_asc": return sorted(rows, key=lambda r: (r[0]["price"], -r[1]))
        if sort == "price_desc": return sorted(rows, key=lambda r: (-r[0]["price"], -r[1]))
        if sort == "discount": return sorted(rows, key=lambda r: (-(r[0]["discount_percent"] or 0), -r[1]))
        return sorted(rows, key=lambda r: (-r[1], r[0]["price"]))

    @staticmethod
    def paginate(rows: list, page: int, page_size: int) -> dict:
        page, page_size = max(page, 1), min(max(page_size, 1), 60)
        start = (page - 1) * page_size
        return {"total": len(rows), "page": page, "page_size": page_size, "has_more": start + page_size < len(rows), "items": rows[start:start + page_size]}

    def search(self, *, sort: str = "relevance", page: int = 1, page_size: int = 24, **filters) -> dict:
        rows = self.sort(self.filter(**filters), sort if sort in SORTS else "relevance")
        res = self.paginate(rows, page, page_size)
        res["items"] = [public(p) | {"score": None, "score_method": None} for p, _ in res["items"]]
        return res

    def facets(self) -> dict:
        self.reload()
        cats, cols, occ, stores = {}, {}, {}, {}
        for p in self.products:
            cats[p["category"]] = cats.get(p["category"], 0) + 1
            for c in p["colours"]: cols[c] = cols.get(c, 0) + 1
            for o in p["occasion"]: occ[o] = occ.get(o, 0) + 1
            if p.get("store"): stores[p["store"]] = stores.get(p["store"], 0) + 1
        prices = [p["price"] for p in self.products]
        return {
            "total": len(self.products),
            "categories": [{"slug": s, "label": CATEGORY_BY_SLUG[s]["label"], "group": CATEGORY_BY_SLUG[s]["group"], "count": n} for s, n in sorted(cats.items())],
            "colours": [{"name": k, "count": v} for k, v in sorted(cols.items())], "occasions": [{"name": k, "count": v} for k, v in sorted(occ.items())],
            "stores": [{"name": k, "count": v} for k, v in sorted(stores.items())],
            "price_range": {"min": min(prices), "max": max(prices)} if prices else None,
        }

    # ---- matching / similarity -----------------------------------------
    def match(self, profile: dict, *, embedding: list[float] | None = None, strict_category: bool = True, exclude_id: str | None = None,
              sort: str = "relevance", page: int = 1, page_size: int = 24, **filters) -> dict:
        """Rank catalogue products against an attribute profile (and an embedding, if both sides have one)."""
        rows = []
        for p, _ in self.filter(**{k: v for k, v in filters.items() if k != "category"}, category=filters.get("category")):
            if exclude_id and p["id"] == exclude_id: continue
            if strict_category and profile.get("category") and p["category"] != profile["category"]: continue
            if embedding and p.get("embedding"):
                score, method, matched = max(0.0, _cosine(embedding, p["embedding"])), "embedding_cosine", ["visual"]
            else:
                score, matched = profile_score(profile, p)
                method = "attribute_match"
            rows.append((p, score, method, matched))
        keyed = [(p, s) for p, s, _, _ in rows]
        info = {p["id"]: (m, mt) for p, _, m, mt in rows}
        ordered = self.sort(keyed, sort if sort in SORTS else "relevance")
        res = self.paginate(ordered, page, page_size)
        res["items"] = [public(p) | {"score": round(s, 3), "score_method": info[p["id"]][0], "matched": info[p["id"]][1]} for p, s in res["items"]]
        return res

    def similar(self, product_id: str, mode: str = "visual", limit: int = 12) -> list[dict]:
        self.reload()
        base = self.by_id.get(product_id)
        if base is None:
            raise KeyError(product_id)
        profile = {"category": base["category"], "colours": base["colours"], "pattern": base["pattern"], "silhouette": base["silhouette"],
                   "style": base["style"], "occasion": base["occasion"]}
        only = {"colour": ["category", "colours"], "pattern": ["category", "pattern"], "silhouette": ["category", "silhouette"]}.get(mode)
        if only:
            profile = {k: profile[k] for k in only}
        out = []
        for p in self.products:
            if p["id"] == base["id"] or p["category"] != base["category"]: continue
            if mode == "cheaper" and not p["price"] < base["price"]: continue
            if mode == "premium" and not p["price"] > base["price"]: continue
            if mode in ("visual", "cheaper", "premium") and base.get("embedding") and p.get("embedding"):
                s, method, matched = max(0.0, _cosine(base["embedding"], p["embedding"])), "embedding_cosine", ["visual"]
            else:
                s, matched = profile_score(profile, p); method = "attribute_match"
            # for single-attribute modes require that attribute to actually match
            if only and len(only) == 2 and only[1] not in matched: continue
            out.append(public(p) | {"score": round(s, 3), "score_method": method, "matched": matched})
        if mode == "cheaper": out.sort(key=lambda r: (-r["score"], r["price"]))
        elif mode == "premium": out.sort(key=lambda r: (-r["score"], -r["price"]))
        else: out.sort(key=lambda r: (-r["score"], r["price"]))
        return out[:limit]

    def complete_look(self, product_id: str, per_group: int = 4) -> list[dict]:
        """Complementary items from other garment groups, ranked by occasion overlap (0.5), style match (0.3)
        and colour compatibility (0.2: neutral on either side or a shared colour). Score is None when the
        base product has no occasion/style/colour data to compare."""
        self.reload()
        base = self.by_id.get(product_id)
        if base is None:
            raise KeyError(product_id)
        groups = []
        for g in COMPLEMENTS.get(base["group"], []):
            scored = []
            for p in self.products:
                if p["group"] != g or p["id"] == base["id"]: continue
                parts, w = 0.0, 0.0
                if base["occasion"]:
                    w += 0.5; parts += 0.5 * _jaccard(base["occasion"], p["occasion"])
                if base["style"]:
                    w += 0.3; parts += 0.3 * (1 if p["style"] == base["style"] else 0)
                if base["colours"] and p["colours"]:
                    w += 0.2
                    bc, pc = set(base["colours"]), set(p["colours"])
                    ok = bool(bc & NEUTRAL_COLOURS or pc & NEUTRAL_COLOURS or bc & pc)
                    parts += 0.2 * (1 if ok else 0)
                scored.append((p, round(parts / w, 3) if w else None))
            scored.sort(key=lambda r: (-(r[1] or 0), r[0]["price"]))
            if scored:
                groups.append({"group": g, "label": GROUP_LABELS[g], "items": [public(p) | {"score": s, "score_method": "complete_look_rules" if s is not None else None} for p, s in scored[:per_group]]})
        return groups
