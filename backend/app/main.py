from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .routes.api import router
from .services.catalog import Catalog
from .services.clip_engine import ClipEngine
from .utils.errors import ApiError

app = FastAPI(title="STYLEMIND AI API", version="1.0.0")
app.state.catalog = Catalog(settings.catalog_path)
app.state.clip = ClipEngine(settings.clip_model, settings.clip_pretrained, settings.enable_clip)

app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_origin_regex=settings.allowed_origin_regex,
                   allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["*"])


@app.exception_handler(ApiError)
async def api_error(_: Request, e: ApiError):
    return JSONResponse(status_code=e.status, content={"error": {"code": e.code, "message": e.message}})


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, e: RequestValidationError):
    first = e.errors()[0] if e.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []) if x not in ("body", "query"))
    return JSONResponse(status_code=422, content={"error": {"code": "validation_error", "message": f"{loc}: {first.get('msg', 'invalid input')}".strip(": ")}})


@app.get("/")
def root():
    return {"name": "STYLEMIND AI API", "docs": "/docs", "health": "/api/health"}


app.include_router(router)
