# MARG Architecture & Dependency Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. Implemented Architecture & Technology Stack

MARG implements a modular FastAPI backend (`backend/marg/`), a separate leased ingestion worker (`backend/marg/worker.py`), and a Next.js 16.5.0 / React 19 / TypeScript static-export shell (`frontend/`) delegating client routing to React Router 7.

- **Local single-user mode (`MARG_MODE=local`)**: Uses SQLite (`.marg/workspace.sqlite3`) and local object storage (`.marg/objects/`) with fixed synthetic reviewer identity (`local-reviewer`) and optional seeded demo (`Western Bypass Corridor`).
- **Shared multi-user mode (`MARG_MODE=shared`)**: Uses Supabase Auth (`/auth/v1/user`), PostgreSQL (`marg` schema + `public.marg_members` / `public.marg_events`), PostGIS `3.3.7` (`marg.marg_locations`), pgvector `0.8.2` (`marg.marg_clause_index`), private Supabase Storage bucket (`marg-private`), and Supabase Realtime publication (`public.marg_events`).
- **Analytical read engine**: DuckDB (`1.4.3`) in `/api/v1/projects/{id}/analytics` computes outcome aggregations in-memory from project checks (falling back cleanly to Python if DuckDB is absent).

## 2. Service-to-Module Dependency Map

| Services | Backend Modules | Database / Storage | AI / External | Frontend Components |
| --- | --- | --- | --- | --- |
| S01 Intake & Registry | `api.py`, `extraction.py`, `worker.py` | `workspaces`, `ingestion_jobs`, private bucket `marg-private` | None | `Documents` (`review.tsx`), `DprParsingLoader` |
| S02 Layout & OCR | `extraction.py`, `pdf_layout.py`, `page_batches.py` | `checkpoints/`, object store (`extraction/*.gz`) | Poppler `pdftoppm`, Docling `2.156.0` + RapidOCR `3.10.0` (opt-in) | `Evidence` (`review.tsx`) |
| S03 Tables & BOQ | `extraction.py`, `workbook.py`, `cost_register.py`, `validation.py` | `workspaces` JSON snapshot | None (deterministic `Decimal`) | `Cost`, `Facts` (`modules.tsx`, `review.tsx`) |
| S04 Drawings & GAD | `dimensions.py`, `extraction.py`, `crossings.py` | `workspaces` JSON snapshot, `pdftoppm` previews | None (vector-first + officer queue) | `Crossings` (`crossings.tsx`), `Evidence` (`review.tsx`) |
| S05 Normalization & Identity | `validation.py`, `crossings.py` | `workspaces` JSON snapshot | None | `Facts`, `Crossings` |
| S06 Evidence Graph & GIS | `extraction.py`, `validation.py`, `repository.py` | `workspaces`, PostGIS `marg.marg_locations` | MapLibre GL `5.15`, deck.gl `9.2`, Cytoscape `3.33`, Three.js `0.181` | `Overview`, `Corridor`, `Model3D` (`overview.tsx`, `modules.tsx`, `visual/*`) |
| S07 Clause Retrieval | `api.py`, `providers.py`, `repository.py` | `marg.marg_clause_index` (`fts` GIN + `vector(768)`) | Ollama (`OLLAMA_EMBED_MODEL`), Gemini (`MARG_ENABLE_GEMINI`) | `Rules` (`modules.tsx`) |
| S08 Rule Compiler | `api.py`, `validation.py` | `workspaces` JSON snapshot | None (restricted declarative DSL) | `Rules` (`modules.tsx`) |
| S09 Validation Engine | `validation.py`, `cost_register.py`, `curve_register.py` | `workspaces`, DuckDB in `/analytics` | None (100% deterministic) | `Geometry`, `Cost`, `Overview` |
| S10 Observations & Proof | `validation.py`, `api.py` | `workspaces`, `check_results` | None | `Observations` (`review.tsx`) |
| S11 Revisions & Impact | `validation.py`, `api.py`, `crossings.py` | `workspaces` (`revisions`, `check_results`) | None | `Revisions` (`modules.tsx`), `Crossings` |
| S12 Governance & Reporting | `api.py`, `repository.py` | `workspaces`, append-only `marg.audit`, `public.marg_members` | Supabase Auth | `ProjectList`, `ProjectShell`, `Reports`, `Admin` |
| S13 Mobile Field Capture | `api.py`, `repository.py` | `marg.marg_locations`, `marg-private` bucket, `public.marg_events` | Browser Geolocation + IndexedDB + Service Worker | `FieldWorkspace` (`field.tsx`), `offline.ts`, `sw.js` |
| S14 Operations & Evaluation | `check_services.py`, `evaluate_parsing.py`, `worker.py` | `marg.ingestion_jobs` | Health checks across DB/Auth/Storage/Ollama/Gemini/Poppler | `Admin` (`modules.tsx`) |

## 3. Architectural Bottlenecks & Findings

1. **Snapshot JSON persistence (`marg.workspaces.state`)**: Transactional updates read and write the full project JSON document with `SELECT ... FOR UPDATE`. Large DPRs are mitigated via `page_batches.py` (which offloads bulk blocks/records beyond 120 pages or `ITEM_LIMIT` into gzipped object blobs) and `check_results` deduplication (`NORMALIZATION_VERSION = 6`), keeping active snapshots compact.
2. **Synchronous Auth verification (`api.py:actor`)**: Every authenticated request in `shared` mode calls `GET {SUPABASE}/auth/v1/user` synchronously (`timeout=8`). If Supabase Auth experiences outage or high latency, API reads return `503` even when PostgreSQL is healthy.
3. **Zero-re-render optimization applied (`corridor3d.tsx`)**: Fixed an idle `requestAnimationFrame` loop calling React `setCallouts`/`setMeasureScreen` on every second frame (~30 re-renders/sec), reducing idle re-renders to zero.
4. **Static SPA routing dependency**: Next.js outputs `/` and `/_not-found` only; deep links (`/projects`, `/field`, `/about`, `/working`) require host rewrite/fallback (`frontend/wrangler.jsonc` `not_found_handling: "single-page-application"` for Cloudflare Workers Static Assets, `frontend/nginx.conf` for Docker).
