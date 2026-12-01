"""Ask STYLEMIND: a rule-based query parser feeding the real catalogue search.

No language model is called. The parser extracts budget, category, colour and occasion from the message,
the catalogue is searched with those filters, and the reply is assembled from the actual result counts.
"""
from __future__ import annotations

import re

from .catalog import Catalog, norm_colour, public
from .taxonomy import CATEGORIES, COLOURS, COLOUR_ALIASES, GROUP_LABELS, OCCASION_SYNONYMS

_NUM = r"(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|lakh|lac)?"
_CUR = r"(?:₹|rs\.?|inr)?\s*"


def _to_num(num: str, unit: str | None) -> float:
    v = float(num.replace(",", ""))
    return v * {"k": 1_000, "thousand": 1_000, "lakh": 100_000, "lac": 100_000}.get(unit or "", 1)


def parse_budget(text: str) -> tuple[float | None, float | None]:
    t = text.lower()
    m = re.search(rf"(?:between|from)?\s*{_CUR}{_NUM}\s*(?:-|–|to|and)\s*{_CUR}{_NUM}", t)
    if m and re.search(r"₹|rs|inr|between|from|k\b", t):
        lo, hi = _to_num(m.group(1), m.group(2)), _to_num(m.group(3), m.group(4))
        return (min(lo, hi), max(lo, hi))
    m = re.search(rf"(?:under|below|less than|within|upto|up to|max(?:imum)?|budget(?: of)?|<)\s*{_CUR}{_NUM}", t)
    if m: return (None, _to_num(m.group(1), m.group(2)))
    m = re.search(rf"(?:above|over|more than|at least|min(?:imum)?|>)\s*{_CUR}{_NUM}", t)
    if m: return (_to_num(m.group(1), m.group(2)), None)
    m = re.search(rf"(?:₹|rs\.?|inr)\s*{_NUM}", t)
    if m: return (None, _to_num(m.group(1), m.group(2)))
    return (None, None)


def parse_query(text: str) -> dict:
    t = " " + re.sub(r"[^\w\s\-₹.,]", " ", text.lower()) + " "
    cat = None
    best = 0
    for slug, _, _, syns, _p in CATEGORIES:  # longest synonym wins ("kurta set" over "kurta")
        for s in syns:
            if f" {s} " in t and len(s) > best: cat, best = slug, len(s)
    colours = [c for c in list(COLOURS) + list(COLOUR_ALIASES) if f" {c} " in t]
    occ = next((o for o, syns in OCCASION_SYNONYMS.items() if any(f" {s} " in t for s in syns)), None)
    lo, hi = parse_budget(text)
    outfit = bool(re.search(r"\b(outfit|outfits|look|looks|what to wear|wear to)\b", t)) and cat is None
    return {"category": cat, "colours": sorted({norm_colour(c) for c in colours}), "occasion": occ, "min_price": lo, "max_price": hi, "outfit_intent": outfit}


def _fmt(n: float) -> str:
    """Indian digit grouping: 1234567 -> 12,34,567."""
    flat = str(int(n))
    if len(flat) <= 3:
        return flat
    head, tail = flat[:-3], flat[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:]); head = head[:-2]
    if head: groups.insert(0, head)
    return ",".join(groups + [tail])


def describe(f: dict) -> str:
    bits = [*f["colours"], f["category"].replace("-", " ") if f["category"] else None, f"for {f['occasion']}" if f["occasion"] else None]
    if f["min_price"] and f["max_price"]: bits.append(f"₹{_fmt(f['min_price'])}–₹{_fmt(f['max_price'])}")
    elif f["max_price"]: bits.append(f"under ₹{_fmt(f['max_price'])}")
    elif f["min_price"]: bits.append(f"above ₹{_fmt(f['min_price'])}")
    return " · ".join(b for b in bits if b)


def answer(catalog: Catalog, message: str, *, budget_max: float | None = None, occasion: str | None = None, category: str | None = None, limit: int = 8) -> dict:
    catalog.reload()
    f = parse_query(message)
    # explicit UI selections override what the parser found
    if budget_max is not None: f["max_price"] = budget_max
    if occasion: f["occasion"] = occasion
    if category: f["category"] = category; f["outfit_intent"] = False
    if not catalog.products:
        return {"reply": "The product catalogue is empty, so there is nothing to search yet. Add products to backend/data/products.json (see the README, \"Add your product data\") and ask again.",
                "filters": f, "groups": [], "state": "catalogue_empty"}
    free_text = None if (f["category"] or f["outfit_intent"]) else message  # keep text matching when we couldn't map to a category
    kw = dict(category=f["category"], min_price=f["min_price"], max_price=f["max_price"], colours=f["colours"] or None, occasion=f["occasion"])
    if f["outfit_intent"]:
        groups = []
        for g in ("full", "top", "bottom", "footwear", "accessory"):
            rows = catalog.sort(catalog.filter(**{**kw, "group": g}), "relevance")[:4]
            if rows: groups.append({"label": GROUP_LABELS[g], "items": [public(p) | {"score": None, "score_method": None} for p, _ in rows]})
        n = sum(len(g["items"]) for g in groups)
        if n: return {"reply": f"Here are {n} pieces from the catalogue across {len(groups)} categories ({describe(f) or 'no filters'}).", "filters": f, "groups": groups, "state": "ok"}
    else:
        rows = catalog.sort(catalog.filter(q=free_text, **kw), "relevance")
        if rows:
            items = [public(p) | {"score": None, "score_method": None} for p, _ in rows[:limit]]
            return {"reply": f"Found {len(rows)} matching item{'s' if len(rows) != 1 else ''} ({describe(f) or 'text match'}). Showing the top {len(items)}.", "filters": f, "groups": [{"label": "Results", "items": items}], "state": "ok"}
    # zero results: say so, and report what happens if one filter is dropped (real counts)
    hints = []
    for key, label in (("max_price", "the budget"), ("min_price", "the minimum price"), ("occasion", "the occasion"), ("colours", "the colour"), ("category", "the category")):
        if kw.get(key):
            relaxed = {**kw, key: None}
            n = len(catalog.filter(q=free_text, **{**relaxed, "group": None}))
            if n: hints.append(f"{n} item{'s' if n != 1 else ''} without {label}")
    msg = f"No catalogue items match ({describe(f) or message.strip()})."
    return {"reply": msg + (" Dropping a filter would give: " + "; ".join(hints) + "." if hints else " Try different wording or fewer constraints."), "filters": f, "groups": [], "state": "no_results"}
