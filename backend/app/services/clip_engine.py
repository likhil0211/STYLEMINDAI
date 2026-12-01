"""Optional zero-shot garment recognition with a CLIP model via open_clip (free, open source).

Enable with ENABLE_CLIP=true after `pip install -r requirements-clip.txt`. The first call downloads the
weights (ViT-B-32 laion2b is roughly 600 MB on disk). Nothing here runs unless enabled, and when it is
unavailable the API reports `mode: "colour_only"` instead of inventing garment labels.

Confidence values are softmax probabilities over the candidate prompts for that question. They are
relative to the candidate list, not calibrated accuracy, and are labelled that way in the API.
"""
from __future__ import annotations

import threading
from typing import Sequence

from PIL import Image

from .image_analysis import dominant_colours
from .taxonomy import CATEGORIES, CATEGORY_BY_SLUG, FABRICS, OCCASIONS, PATTERNS, SILHOUETTES, STYLES

CATEGORY_THRESHOLD = 0.35  # minimum softmax probability to report a detected item
FULL_THRESHOLD = 0.50
ATTR_THRESHOLD = 0.40
NEGATIVE_FULL = "a person wearing a separate top and bottom"


class ClipEngine:
    def __init__(self, model_name: str, pretrained: str, enabled: bool):
        self.model_name, self.pretrained, self.enabled = model_name, pretrained, enabled
        self.error: str | None = None
        self._model = self._preprocess = self._tok = self._torch = None
        self._text_cache: dict[tuple, object] = {}
        self._lock = threading.Lock()

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def status(self) -> dict:
        return {"enabled": self.enabled, "loaded": self.loaded, "model": f"{self.model_name}/{self.pretrained}" if self.enabled else None, "error": self.error}

    def ensure_loaded(self) -> bool:
        if not self.enabled:
            return False
        if self.loaded:
            return True
        with self._lock:
            if self.loaded:
                return True
            try:
                import open_clip, torch  # noqa: E401
                model, _, pre = open_clip.create_model_and_transforms(self.model_name, pretrained=self.pretrained)
                model.eval()
                self._model, self._preprocess, self._tok, self._torch = model, pre, open_clip.get_tokenizer(self.model_name), torch
                self.error = None
            except Exception as e:  # missing package, no network for download, out of memory ...
                self.error = f"{type(e).__name__}: {e}"
                return False
        return True

    def _text(self, prompts: Sequence[str]):
        key = tuple(prompts)
        if key not in self._text_cache:
            with self._torch.no_grad():
                f = self._model.encode_text(self._tok(list(prompts))); f = f / f.norm(dim=-1, keepdim=True)
            self._text_cache[key] = f
        return self._text_cache[key]

    def embed(self, img: Image.Image) -> list[float]:
        with self._torch.no_grad():
            f = self._model.encode_image(self._preprocess(img).unsqueeze(0)); f = f / f.norm(dim=-1, keepdim=True)
        return f[0].tolist()

    def classify(self, img: Image.Image, labels: Sequence[str], prompts: Sequence[str]) -> list[tuple[str, float]]:
        with self._torch.no_grad():
            f = self._model.encode_image(self._preprocess(img).unsqueeze(0)); f = f / f.norm(dim=-1, keepdim=True)
            probs = (100.0 * f @ self._text(prompts).T).softmax(dim=-1)[0].tolist()
        return sorted(zip(labels, probs), key=lambda x: -x[1])


def _crop(img: Image.Image, top: float, bottom: float) -> Image.Image:
    w, h = img.size
    return img.crop((0, int(top * h), w, int(bottom * h)))


def _attributes(engine: ClipEngine, img: Image.Image) -> dict:
    out = {}
    for name, vocab, tpl in (("pattern", PATTERNS, "a photo of {} clothing"), ("style", STYLES, "a photo of {} style clothing"),
                             ("silhouette", SILHOUETTES, "a photo of clothing with a {} silhouette"), ("fabric", FABRICS, "a photo of clothing made of {}"),
                             ("occasion", OCCASIONS, "an outfit for a {} occasion")):
        label, p = engine.classify(img, vocab, [tpl.format(v) for v in vocab])[0]
        if p >= ATTR_THRESHOLD:  # below threshold = "not identifiable"; we omit rather than guess
            out[name] = {"label": label, "confidence": round(p, 3)}
    return out


def detect_items(engine: ClipEngine, img: Image.Image) -> list[dict]:
    """Region-based zero-shot detection: whole image for full-length garments, upper/lower crops for
    separates, a bottom strip for footwear. Accessories (bags, jewellery) are not detected."""
    items: list[dict] = []

    def add(slug: str, prob: float, region_name: str, crop: Image.Image, region_box):
        cat = CATEGORY_BY_SLUG[slug]
        items.append({"id": f"item-{len(items) + 1}", "category": slug, "category_label": cat["label"], "group": cat["group"], "confidence": round(prob, 3),
                      "confidence_basis": "CLIP zero-shot softmax probability over candidate garments", "region": region_name,
                      "colours": dominant_colours(crop, k=4, region=region_box)["colours"], "attributes": _attributes(engine, crop), "embedding": engine.embed(crop)})

    def labels(groups):
        c = [x for x in CATEGORIES if x[2] in groups]
        return [x[0] for x in c], [f"a photo of a person wearing {x[4]}" for x in c]

    fl, fp = labels({"full"})
    top = engine.classify(img, fl + ["__separates__"], fp + [f"a photo of {NEGATIVE_FULL}"])[0]
    if top[0] != "__separates__" and top[1] >= FULL_THRESHOLD:
        add(top[0], top[1], "full body", img, None)
    else:
        for name, (t, b), groups in (("upper body", (0.05, 0.55), {"top", "outer"}), ("lower body", (0.45, 0.95), {"bottom"})):
            l, p = labels(groups); crop = _crop(img, t, b); best = engine.classify(crop, l, p)[0]
            if best[1] >= CATEGORY_THRESHOLD:
                add(best[0], best[1], name, crop, (0, t, 1, b))
    l, p = labels({"footwear"}); crop = _crop(img, 0.80, 1.0); best = engine.classify(crop, l, p)[0]
    if best[1] >= FULL_THRESHOLD:
        add(best[0], best[1], "feet (low reliability)", crop, (0, 0.8, 1, 1))
    return items
