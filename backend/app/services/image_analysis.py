"""Genuine image analysis that needs only Pillow + NumPy (always available):
upload validation, background suppression, dominant colours (k-means in CIE Lab) and a
colour-distribution pattern heuristic.

Garment *recognition* (category, style, silhouette, occasion, fabric) is NOT done here;
it needs the optional CLIP model (clip_engine.py). Without it the API says so.
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from ..utils.errors import ApiError
from .taxonomy import COLOURS

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MIN_SIDE, MAX_PIXELS = 64, 40_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS  # decompression-bomb guard


def load_image(data: bytes, max_bytes: int) -> Image.Image:
    if not data:
        raise ApiError("empty_file", "The uploaded file is empty.", 400)
    if len(data) > max_bytes:
        raise ApiError("file_too_large", f"Image is larger than {max_bytes // (1024 * 1024)} MB.", 413)
    try:
        probe = Image.open(io.BytesIO(data)); fmt = probe.format; probe.verify()
        img = Image.open(io.BytesIO(data)); img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError):
        raise ApiError("invalid_image", "This file is not a readable image. Please upload a JPG, PNG or WEBP.", 415)
    if fmt not in ALLOWED_FORMATS:
        raise ApiError("unsupported_format", f"{fmt or 'This'} images are not supported. Use JPG, JPEG, PNG or WEBP.", 415)
    img = ImageOps.exif_transpose(img)
    if min(img.size) < MIN_SIDE:
        raise ApiError("image_too_small", f"Image is too small (minimum {MIN_SIDE}px on the shorter side).", 422)
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA"); bg = Image.new("RGB", rgba.size, (255, 255, 255)); bg.paste(rgba, mask=rgba.split()[-1]); return bg
    return img.convert("RGB")


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = (c @ m.T) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


_NAMES = list(COLOURS)
_PALETTE_LAB = rgb_to_lab(np.array([COLOURS[n] for n in _NAMES]))


def name_colour(rgb) -> str:
    lab = rgb_to_lab(np.array(rgb, dtype=np.float64)[None, :])[0]
    return _NAMES[int(np.argmin(((_PALETTE_LAB - lab) ** 2).sum(axis=1)))]


def _kmeans(x: np.ndarray, k: int, iters: int = 15, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    k = min(k, len(x))
    centres = [x[rng.integers(len(x))]]
    for _ in range(k - 1):  # k-means++ seeding
        d = np.min(((x[:, None, :] - np.array(centres)[None]) ** 2).sum(-1), axis=1)
        centres.append(x[rng.choice(len(x), p=d / d.sum())] if d.sum() > 0 else x[rng.integers(len(x))])
    centres = np.array(centres)
    for _ in range(iters):
        labels = ((x[:, None, :] - centres[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (labels == j).any(): centres[j] = x[labels == j].mean(0)
    return centres, ((x[:, None, :] - centres[None]) ** 2).sum(-1).argmin(1)


def foreground_mask(arr: np.ndarray) -> tuple[np.ndarray, bool]:
    """Suppress a plain studio-style background: if the image border is nearly uniform in Lab,
    pixels close to that colour are treated as background. Returns (mask, background_removed)."""
    lab = rgb_to_lab(arr.reshape(-1, 3)).reshape(arr.shape)
    h, w = arr.shape[:2]; b = max(2, min(h, w) // 12)
    ring = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3), lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)])
    if ring.std(axis=0).max() > 9:
        return np.ones((h, w), dtype=bool), False
    mask = np.sqrt(((lab - np.median(ring, axis=0)) ** 2).sum(-1)) > 14
    if mask.mean() < 0.04:  # almost everything matched the "background" -> nothing useful to keep
        return np.ones((h, w), dtype=bool), False
    return mask, True


def dominant_colours(img: Image.Image, k: int = 5, region: tuple[float, float, float, float] | None = None, suppress_background: bool = True) -> dict:
    """region = (left, top, right, bottom) as fractions of the image."""
    if region:
        w, h = img.size
        img = img.crop((int(region[0] * w), int(region[1] * h), int(region[2] * w), int(region[3] * h)))
    small = img.copy(); small.thumbnail((96, 96))
    arr = np.asarray(small, dtype=np.float64)
    mask, removed = foreground_mask(arr) if suppress_background else (np.ones(arr.shape[:2], bool), False)
    px = arr[mask]
    if len(px) < 10:
        px, removed = arr.reshape(-1, 3), False
    lab = rgb_to_lab(px)
    centres, labels = _kmeans(lab, k)
    shares = np.bincount(labels, minlength=len(centres)) / len(labels)
    merged: dict[str, dict] = {}
    for j, share in enumerate(shares):
        if share < 0.03: continue
        members = px[labels == j]; rgb = members.mean(0).round().astype(int)
        name = name_colour(rgb)
        if name in merged:
            m = merged[name]; tot = m["share"] + share
            m["rgb"] = ((np.array(m["rgb"]) * m["share"] + rgb * share) / tot).round().astype(int).tolist(); m["share"] = tot
        else:
            merged[name] = {"name": name, "rgb": rgb.tolist(), "share": float(share)}
    out = sorted(merged.values(), key=lambda c: -c["share"])
    total = sum(c["share"] for c in out) or 1
    for c in out:
        c["share"] = round(c["share"] / total, 3); c["hex"] = "#%02x%02x%02x" % tuple(c["rgb"]); del c["rgb"]
    return {"colours": out, "background_removed": removed, "_mask_ratio": float(mask.mean())}


def pattern_heuristic(img: Image.Image) -> dict:
    """Very coarse: 'solid' vs 'multi-colour / patterned', from colour dispersion and edge density.
    Cannot tell stripes from checks from florals — that needs CLIP."""
    small = img.copy(); small.thumbnail((96, 96))
    arr = np.asarray(small, dtype=np.float64); mask, _ = foreground_mask(arr)
    lab = rgb_to_lab(arr.reshape(-1, 3)).reshape(arr.shape); L = lab[..., 0]
    gy, gx = np.gradient(L); edge = np.hypot(gx, gy)
    inner = mask.copy(); inner[1:-1, 1:-1] = mask[1:-1, 1:-1] & mask[:-2, 1:-1] & mask[2:, 1:-1] & mask[1:-1, :-2] & mask[1:-1, 2:]  # ignore silhouette edge
    e = float(edge[inner].mean()) if inner.any() else 0.0
    spread = float(lab[mask].std(axis=0).mean()) if mask.any() else 0.0
    label = "solid" if (spread < 14 and e < 4.0) else "multi-colour / patterned"
    return {"label": label, "edge_density": round(e, 2), "colour_spread": round(spread, 2), "method": "colour-distribution heuristic (not a trained model)"}


def basic_analysis(img: Image.Image) -> dict:
    dc = dominant_colours(img)
    return {"image": {"width": img.size[0], "height": img.size[1]}, "colours": dc["colours"], "background_removed": dc["background_removed"], "pattern_heuristic": pattern_heuristic(img)}
