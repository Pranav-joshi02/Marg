# Deployment & Hosting Readiness Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. Verified Hosting Targets & Configurations

- **Frontend (Cloudflare Workers Static Assets / Static Export)**:
  - `frontend/next.config.mjs` outputs static files to `frontend/out` (`output: 'export'`).
  - `frontend/wrangler.jsonc` serves `./out` with `"not_found_handling": "single-page-application"` for SPA deep links (`/projects`, `/field`, `/about`, `/working`) without triggering Workers `_redirects` loop errors (`100324`).
  - Production build (`npm run build`) compiled in 874 ms + TypeScript 3.5 s; `frontend/out/_next/static` has 34 files (4.75 MB total on disk).
  - Note: Ensure `NEXT_PUBLIC_API_URL` is set to the public HTTPS Render API URL in Cloudflare Pages build environment variables (currently empty in local `.env.local` so `localApiFallback` targets `127.0.0.1:8000` only on `:5173`).
- **Backend API & Free-Tier In-Process Ingestion (Render Free — `render.yaml`)**:
  - Defines a single free-tier web service `marg-api` (`plan: free`, `uvicorn marg.api:app --host 0.0.0.0 --port $PORT`, `healthCheckPath: /health`) with `MARG_MODE=shared`, `PYTHON_VERSION=3.12.10` (host tests ran on `3.13.2`), `MARG_INPROCESS_WORKER=1`, `MARG_ENABLE_OCR=0`, `MARG_SEED_DEMO=1`, `MARG_ENABLE_DEMO_LOGIN=1`, and `MARG_ENABLE_GEMINI=0`.
  - Removing the paid `marg-ingestion` Starter worker keeps hosting 100% free tier (Cloudflare Pages + Render Free + Supabase Free) while preserving full batch extraction (`extract_batches` checkpoints every 24 pages for PDFs > 120 pages).
  - Note: `render.yaml` `pip install -r requirements.txt` omits OCR (`requirements-ocr.txt`) by default for free-tier memory limits; OCR runs when `requirements-ocr.txt` + `poppler-utils` + `MARG_ENABLE_OCR=1` are provisioned.
- **Database, Auth & Storage (Supabase)**:
  - Live checks verified `PostgreSQL: OK`, `Auth: OK`, `Storage: OK (private bucket)`, PostGIS `3.3.7`, pgvector `0.8.2`, and `supabase_realtime` publication on `public.marg_events`.
- **Local AI (Ollama) & Cloud Help (Gemini)**:
  - Live host verified `Ollama: OK (model installed)` (768-dim embeddings) and `Gemini: OK`.
  - **Deployment boundary**: `OLLAMA_URL` (`http://127.0.0.1:11434` locally) is not reachable from a public Render worker unless hosted on an authorized private/tunneled network; when unreachable, `add_clause` and `clauses()` gracefully fall back to PostgreSQL FTS.
- **Docker Compose (`compose.yaml`, `compose.shared.yaml`)**:
  - Configuration reviewed (`frontend` Nginx proxy on `:8080`, `backend`, optional `ollama` profile); Docker Desktop engine was not active on the host during this audit.

## 2. Deployment Caveats for Judges

- Free-tier Render web/worker instances can experience cold starts, and local Ollama semantic search requires a reachable Ollama host (graceful FTS fallback works without it).
- Mobile Geolocation & Camera APIs require HTTPS in production browsers (satisfied on Cloudflare Pages HTTPS).
