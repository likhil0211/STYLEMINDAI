"""Runtime configuration, read from environment variables (see ../.env.example)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    def __init__(self) -> None:
        self.allowed_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
        # Optional regex, e.g. https://stylemind-.*\.vercel\.app for Vercel preview deployments
        self.allowed_origin_regex = os.getenv("ALLOWED_ORIGIN_REGEX") or None
        self.max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "8"))
        self.catalog_path = Path(os.getenv("CATALOG_PATH", str(BASE_DIR / "data" / "products.json")))
        # Optional Fashion-CLIP style model (open_clip). Off by default: needs torch + a model download.
        self.enable_clip = _bool("ENABLE_CLIP", False)
        self.clip_model = os.getenv("CLIP_MODEL", "ViT-B-32")
        self.clip_pretrained = os.getenv("CLIP_PRETRAINED", "laion2b_s34b_b79k")
        # Only "local" is implemented. No external LLM is ever called.
        self.ai_provider = os.getenv("AI_PROVIDER", "local")


settings = Settings()
