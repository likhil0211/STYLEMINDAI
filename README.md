# STYLEMIND AI

Upload an outfit photo, find similar clothing in rupees. React + Vite + TypeScript + Tailwind frontend, FastAPI backend, JSON product catalogue, no paid APIs, no database.

**Read this first: what works out of the box and what needs your input**

| | Status |
|---|---|
| Image upload, validation, preview, replace/remove | Works |
| Colour analysis (dominant colours, plain-background removal, rough solid-vs-patterned) | Works. Real pixel analysis, no model download |
| Garment recognition (category, pattern, style, silhouette, occasion, fabric) | **Needs setup**: optional CLIP model (`ENABLE_CLIP=true`). Off by default; the UI says so and lets you pick a category |
| Products, prices, links, images | **Needs your data**: ships with an empty catalogue. Import a feed you are allowed to use (below). Nothing is invented |
| Text search, filters, sorting, pagination, ₹ budgets | Works on whatever is in the catalogue |
| Find similar / cheaper / step-up / same colour, pattern, silhouette | Works on catalogue attributes (or embeddings, if you add them) |
| Complete the look | Works on catalogue attributes |
| Ask STYLEMIND | Works. A rule-based parser (budget, colour, category, occasion) over your catalogue. **Not an LLM**; it will not chat freely |
| Wishlist | Works. Stored in browser `localStorage` |
| External AI / OpenAI | Not implemented and never called |

No fashion photography is bundled (no licence to ship any). The design is typographic; add your own images under `frontend/public/` if you want editorial imagery.

## Quick start

```bash
# backend (Python 3.11+)
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                    # optional; defaults work locally
uvicorn app.main:app --reload --port 8000
# http://localhost:8000/api/health  and  http://localhost:8000/docs

# frontend (Node 18+), in another terminal
cd frontend
cp .env.example .env
npm install
npm run dev                                             # http://localhost:5173
```
Tests: `cd backend && pytest`. Production build: `cd frontend && npm run build`.

## Add your product data

STYLEMIND does not scrape. Use a feed you have rights to (an affiliate network feed, a partner/retailer export, or your own store).

1. Make a CSV with columns `id,title,category,price,image_url,product_url` and optionally `brand,store,original_price,currency,colours,pattern,fabric,style,silhouette,occasion,gender,tags`. List columns use `|` (e.g. `black|white`). `category` must be a slug from `backend/app/services/taxonomy.py` (`dress, saree, lehenga, kurta-set, kurta, top, shirt, t-shirt, jeans, trousers, skirt, jacket, blazer, sneakers, heels, flats, sandals, handbag, jewellery ...`).
2. `cd backend && python scripts/import_feed.py feed.csv` → writes `data/products.json`. Invalid rows (bad price, unknown category, non-http URLs, duplicates) are listed and skipped, never silently fixed.
3. The server reloads the file automatically when it changes. `/api/health` reports product count and skipped records.

`original_price` is only shown as a discount when it is higher than `price`. The richer the attributes (colours, pattern, silhouette, style, occasion), the better similar-item and complete-the-look results.

## Enable garment recognition (optional)

```bash
cd backend
pip install -r requirements-clip.txt      # installs PyTorch + open_clip
ENABLE_CLIP=true uvicorn app.main:app     # first search downloads weights
```
- Model: OpenCLIP `ViT-B-32 / laion2b_s34b_b79k` (free, open source). Roughly **600 MB** download, about **1.5 GB RAM** in use, a second or two per image on CPU after warm-up.
- How it works: zero-shot. The image (and upper/lower/feet crops) is compared with text prompts for each garment, pattern, style, silhouette, fabric and occasion; confidence is the softmax probability over those options. Attributes below 40% are omitted rather than guessed.
- Limitations: accessories (bags, jewellery) are not detected; footwear is low reliability; crops assume a roughly upright, full-length photo; confidence is relative, not calibrated accuracy; a general CLIP model is weaker than a fashion-trained one.
- **Visual similarity** needs product embeddings: `python scripts/embed_catalog.py` (needs internet to fetch your catalogue images, and the right to download them). Without embeddings, image search ranks by the attribute score below.
- If it fails to load, the API and UI report the error and fall back to colour-only mode, which says it is colour-only.

## How scores are calculated

* **Attribute match** (default). Weights: category 0.40, colours 0.25, pattern 0.10, silhouette 0.10, style 0.10, occasion 0.05. Only attributes known for the query count. A product missing an attribute scores 0 on it (unknown is not a match). Colours and occasion use Jaccard overlap.
* **Embedding cosine**. Used only when both the query and product have embeddings.
* **Complete the look**: occasion overlap 0.5, style match 0.3, colour compatibility 0.2 (a neutral on either side, or a shared colour).
* Text search shows **no** percentage; ordering is TF-IDF-style term relevance.
* Every card states which method produced its percentage.

## API

`GET /api/health` · `GET /api/facets` · `GET /api/products` · `GET /api/products/{id}` · `GET /api/products/{id}/similar?mode=visual|cheaper|premium|colour|pattern|silhouette` · `GET /api/products/{id}/complete-look` · `POST /api/analyze` · `POST /api/search/image` · `POST /api/match` · `POST /api/assistant`. Interactive docs at `/docs`. Errors are `{"error": {"code", "message"}}`.

## Deployment

### 1. GitHub
```bash
git init && git add . && git commit -m "STYLEMIND AI" && git branch -M main
git remote add origin https://github.com/<you>/<repo>.git && git push -u origin main
```
Commit `backend/data/products.json` only if your feed licence allows it in a repository.

### 2. Backend on Render
1. Render → New → Web Service → connect the repo (or use `render.yaml` as a Blueprint).
2. Root directory `backend`; build `pip install -r requirements.txt`; start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`; health check `/api/health`.
3. Environment: `PYTHON_VERSION=3.12.3`, `ALLOWED_ORIGINS=https://<your-app>.vercel.app` (comma-separate several; add `ALLOWED_ORIGIN_REGEX` for Vercel previews). Leave `ENABLE_CLIP=false`.
4. Copy the service URL (e.g. `https://stylemind-api.onrender.com`).

### 3. Frontend on Vercel
1. Vercel → Add New Project → import the repo; **Root Directory `frontend`**; framework Vite (build `npm run build`, output `dist`).
2. Environment variable `VITE_API_BASE_URL=https://stylemind-api.onrender.com` (no trailing slash). Redeploy after changing it, since Vite bakes it in at build time.
3. `frontend/vercel.json` already rewrites all routes to `index.html` for React Router.
4. Go back to Render and set `ALLOWED_ORIGINS` to the final Vercel URL.

### Free-tier limits (honest)
* Render free web services **sleep after ~15 minutes idle**; the first request can take about a minute. The UI shows an unreachable-API error rather than fake data while it wakes.
* Render free has 512 MB RAM: **CLIP will not fit.** Run recognition locally or on a larger instance. The free deployment runs in colour-only mode.
* The catalogue is a file in the deploy; updating it means redeploying (or committing a new `products.json`).
* Product images load from the retailer/feed URLs; if a store blocks hotlinking, the card shows "Image unavailable".

## Project structure
```
backend/app/{main.py, config.py, routes/api.py, models/schemas.py, services/{catalog,image_analysis,clip_engine,assistant,taxonomy}.py, utils/errors.py}
backend/{data/products.json, scripts/{import_feed,embed_catalog}.py, tests/}
frontend/src/{pages, components, layouts, hooks, services/api.ts, lib, styles, types.ts}
```

## What has and has not been tested

Verified in the build environment (no internet there, so no package installs):
* Backend services: 27 tests pass (catalogue validation, filters, sorting, pagination, scoring, cheaper-alternative logic, embeddings, assistant parsing incl. Indian ₹ formats, image validation, colour extraction, solid-vs-patterned heuristic) plus the CSV importer.
* Every frontend file parses (esbuild); all pages and key components server-render without errors against router/icon stubs; ProductCard discount/score display rules checked.

**Not verified; run these before relying on it:** `npm install && npm run build` (full TypeScript check), `pytest` for the HTTP tests in `tests/test_api.py` (written, never executed: FastAPI wasn't installable), the live FastAPI server and CORS, the browser UI (drag-and-drop, layouts at phone/tablet/desktop widths, console errors), CLIP recognition and embeddings, and deployment on Vercel/Render.
