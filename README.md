# MARG — Multi-source Audit & Road Governance

> **Evidence-linked highway DPR verification, cross-document reconciliation, 3D corridor modeling, and offline-capable field governance.**
>
> **Live Deployment:** [https://marg.24070579.workers.dev/](https://marg.24070579.workers.dev/)

---

## Overview

Detailed Project Reports (DPRs) for highway corridors span hundreds of disconnected PDF volumes, General Arrangement Drawings (GADs), CAD files, Excel workbooks, BOQ rate sheets, curve schedules, and field inspection records. **MARG** reconstructs those heterogeneous submissions into a single, source-linked corridor model so reviewing officers inspect exact cell, drawing witness-line, and chainage proofs instead of cross-checking files manually.

### Core Engineering Principles

1. **Zero Silent Drops** — Every uploaded file (including nested ZIP archives) is inventoried with cryptographic SHA-256 identity, format diagnostics, and page-level extraction coverage. Unreadable or unlabelled inputs are surfaced explicitly to an officer review queue rather than producing a false pass.
2. **Proof-Carrying Observations** — Every automated check records its exact source file, locator (sheet cell, PDF page/region, or DXF layer), raw string, normalized SI decimal value, calculation trace, and abstention reason when inputs are absent.
3. **Deterministic Math, Human Decisions** — Numerical comparisons, unit conversions (Imperial/Metric & Indian `2,2,3` digit grouping), and chainage resolution (`12+400` → `12400 m`) run with exact `Decimal` arithmetic, while severity overrides, exclusions, and final adjudications always remain with the reviewing officer.
4. **Append-Only Governance** — All workspace mutations emit immutable revision snapshots and append-only audit events enforced at the database layer.

---

## System Architecture

MARG runs cleanly in two storage/runtime modes from a single codebase:
- **Local / Presentation Mode (`MARG_MODE=local`)**: Single-container or bare-metal deployment backed by SQLite, local filesystem blob storage, and an optional in-process worker—used by local Docker Compose and the live presentation backend.
- **Shared Production Mode (`MARG_MODE=shared`)**: Distributed setup backed by **Supabase** (PostgreSQL + PostGIS + pgvector, Auth, private Storage bucket, Realtime `marg_events`), a standalone **Ingestion Worker** (`python -m marg.worker`) with lease-based job claiming and heartbeats, and optional **Ollama** / **Gemini** providers.

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (Next.js Static Export · React 19 · TypeScript)"]
        Landing["Scroll-Scrubbed 121-Frame Landing<br/>(landing.tsx · Canvas 2D)"]
        Workspace["Officer & Admin Workspace<br/>(app.tsx · overview.tsx · review.tsx · crossings.tsx · modules.tsx)"]
        Visuals["Interactive Corridor Visuals<br/>(Three.js 3D · MapLibre + deck.gl · Cytoscape · ECharts)"]
        PWA["Offline Field PWA<br/>(field.tsx · IndexedDB · Service Worker)"]
    end

    subgraph Edge["Edge / Reverse Proxy"]
        CF["Cloudflare Workers Assets<br/>(marg.24070579.workers.dev)"]
        Nginx["Nginx Reverse Proxy (:8080)<br/>(Docker Compose)"]
    end

    subgraph API["Backend Control Plane (FastAPI · Uvicorn · Python 3.12)"]
        Router["REST API v1 (/api/v1/*)<br/>Auth / RBAC / Rate & Size Guards"]
        Extractor["Multi-Format Extraction Engine<br/>(pypdf · Poppler · ezdxf · defusedxml · DuckDB)"]
        Validator["Deterministic Reconciliation Engine<br/>(Decimal Normalization · Crossings · BOQ · Curves)"]
        Providers["Optional AI Providers<br/>(Ollama 768-d Embeddings · Gemini Help)"]
    end

    subgraph Async["Shared-Mode Async Processing"]
        Worker["Background Ingestion Worker<br/>(marg.worker · 60s Lease Heartbeat)"]
    end

    subgraph Data["Persistence & Storage"]
        LocalDB[("Local Mode<br/>SQLite + .marg/ Blobs")]
        SupaPG[("Shared Mode<br/>Supabase PostgreSQL<br/>PostGIS + pgvector + RLS")]
        SupaStore[("Supabase Private Bucket<br/>(marg-private) + Realtime")]
    end

    Client --> CF
    Client --> Nginx
    CF --> Router
    Nginx --> Router
    Router --> Extractor
    Router --> Validator
    Router --> Providers
    Router <--> LocalDB
    Router <--> SupaPG
    Router <--> SupaStore
    Worker <--> SupaPG
    Worker <--> SupaStore
    Worker --> Extractor
    Worker --> Validator
```

---

## How Everything Works: Functional & Architectural Deep Dive

### 1. Multi-Format Ingestion & Layout Extraction Pipeline

**Modules:** [`backend/marg/extraction.py`](file:///d:/MARG.io/backend/marg/extraction.py), [`backend/marg/workbook.py`](file:///d:/MARG.io/backend/marg/workbook.py), [`backend/marg/pdf_layout.py`](file:///d:/MARG.io/backend/marg/pdf_layout.py), [`backend/marg/dimensions.py`](file:///d:/MARG.io/backend/marg/dimensions.py), [`backend/marg/page_batches.py`](file:///d:/MARG.io/backend/marg/page_batches.py)

```mermaid
flowchart LR
    Upload["Multipart Upload<br/>(<= 24 MiB / file)"] --> Sniff["Magic-Byte & Format Sniffing<br/>(identify)"]
    Sniff -->|ZIP| SafeZip["Zip-Slip & Compression-Bomb Guard<br/>(safe_zip · recursive depth limit)"]
    Sniff -->|CSV / TSV| TextRows["Header-Aware Row Extraction"]
    Sniff -->|XLSX / XLSM| XMLBook["Safe XML Spreadsheet Reader<br/>(defusedxml · preserves formulas + cached values)"]
    Sniff -->|DXF| CAD["ezdxf Entity & Layer Parser<br/>(TEXT / MTEXT / DIMENSION)"]
    Sniff -->|GeoJSON| Geo["Feature & Coordinate Extractor"]
    Sniff -->|PDF| PDFSplit["Batched PDF Processor<br/>(native text + vector witness lines + pdftoppm)"]
    SafeZip --> Sniff
    TextRows --> Coverage["Normalized Source + Evidence Blocks"]
    XMLBook --> Coverage
    CAD --> Coverage
    Geo --> Coverage
    PDFSplit --> Coverage
```

- **Safe Archive & Format Sniffing (`identify`, `safe_zip`)**: Rejects path traversal, symlinks, encrypted archives, and decompression bombs before unpacking nested folders/ZIPs.
- **Spreadsheet Formula Transparency (`workbook.py`)**: Reads `.xlsx`/`.xlsm` via `defusedxml` without macro execution. Formula cells retain both their underlying Excel formula string and cached value, ensuring automated validation explicitly abstains rather than trusting stale un-evaluated cells.
- **Vector PDF Witness-Line & Layout Parsing (`pdf_layout.py`, `dimensions.py`)**: Extracts native text runs, detects table grid intersections, locates horizontal dimension labels (`m`, `cm`, `mm`) between drawing witness lines, renders page previews via Poppler `pdftoppm`, and computes uncovered residual image regions (`residuals`) so reviewers can inspect non-native or graphical areas directly.
- **Chunked Page Batching (`page_batches.py`)**: Large PDFs (1,000+ pages) are split into deterministic page batches and persisted with bounding-box evidence blocks so the UI can paginate evidence cleanly without memory spikes.
- **Lightweight Hosted OCR (`ocr`)**: Uses system `tesseract-ocr` (`MARG_ENABLE_OCR=1`) via bounded 1-page-at-a-time subprocesses over `pdftoppm` renders to extract text and normalized line bounding boxes from scanned PDFs and image uploads without PyTorch or ONNX bloat—staying comfortably inside Render Free's 512 MB RAM budget while flagging OCR candidates for officer confirmation.

---

### 2. Normalization & Deterministic Reconciliation Engine

**Modules:** [`backend/marg/validation.py`](file:///d:/MARG.io/backend/marg/validation.py), [`backend/marg/cost_register.py`](file:///d:/MARG.io/backend/marg/cost_register.py), [`backend/marg/curve_register.py`](file:///d:/MARG.io/backend/marg/curve_register.py)

Every extracted field passes through `normalize()` using exact `Decimal` arithmetic (`<= 1e15`, finite check):
- **Alias Canonicalization (`FIELDS` / `ALIAS`)**: Maps domain aliases (`structure_id` / `bridge_id` → `asset_id`, `station` / `chainage` → `chainage_m`, `unit_rate` → `rate`, etc.).
- **Chainage Resolution**: Converts highway station notation (`12+400` → `12400 m`) across `design` and `existing` chainage systems.
- **Locale-Safe Number Parsing**: Supports Western (`1,234.50`) and Indian (`12,34,567.89`) comma grouping while rejecting ambiguous single-comma decimal strings rather than guessing.
- **SI Unit Conversion**: Normalizes `m`, `mm`, `cm`, `km`, and `ft` (`× 0.3048`) to meters (`m`), percentages (`%`), and angles (`deg`).

#### Reconciliation Checks (`evaluate`)
1. **Cross-Document Dimension Checks (`numeric_check`)**: Compares `span_m`, `width_m`, and approved rule fields across active sources (e.g., Schedule vs. GAD Bridge Register). When inputs match within tolerance (default `0.10 m`), emits `Pass`; when they diverge, emits `Fail` with delta and calculation trace; when a required source is missing, emits `Insufficient Evidence` (never a false pass).
2. **BOQ & Cost Integrity (`embedded_cost_checks`, `boq_coverage`, `cost_register.py`)**: Audits `quantity × rate = amount` (tolerance `0.01`) and component-level rate analysis (`component_quantity × component_rate = component_amount` and `direct_cost`) across package chapters, deduplicating lineages via `source_lineages()`.
3. **Horizontal & Vertical Curve Verification (`curve_plan_checks`, `curve_register.py`)**: Validates horizontal curve geometry (`radius_m`, `transition_m`, `circular_length_m`, `superelevation_pct`, `deflection_deg`) and stationing (`PI`, `TS`, `SC`, `CS`, `ST`).
4. **Revision Lineage & Stale Decision Handling (`revision`)**: Replacing a source (e.g., uploading a revised GAD CSV) triggers a new project revision (`r2`, `r3`, …). Observations whose underlying evidence changed automatically mark prior officer decisions as `stale` so reviewers re-verify before closure.

---

### 3. Crossing Appraisal & Commercial Impact Simulator

**Modules:** [`backend/marg/crossings.py`](file:///d:/MARG.io/backend/marg/crossings.py), [`frontend/src/crossings.tsx`](file:///d:/MARG.io/frontend/src/crossings.tsx)

- **Passage Discovery (`suggestions`)**: Scans active consultation reports for crossing and clearance passages so officers can register structured crossing cases (`U-04`, `U-09`, `U-11`, etc.).
- **Multi-Source Linking (`EvidenceIndex`, `edit`)**: Links a crossing case to its authority decision, schedule row (even under mismatched naming), chainage mapping, derivation citations, or documented exclusion—automatically flagging superseded links for re-review upon source replacement.
- **Draft Commercial Preview (`quantities`, `draft_impact`)**: Computes rectangular take-off volumes (`length_m × width_m × depth_m` in `m³`) against reviewed BOQ line-item rates (`INR/m³`) in a non-publishing preview mode so officers can evaluate quantity and cost deltas before committing a revised document.

---

### 4. Interactive Corridor Digital Twin & Visual Analytics

**Modules:** [`frontend/src/visual/corridor3d.tsx`](file:///d:/MARG.io/frontend/src/visual/corridor3d.tsx), [`frontend/src/visual/corridor3d-data.ts`](file:///d:/MARG.io/frontend/src/visual/corridor3d-data.ts), [`frontend/src/visual/map.tsx`](file:///d:/MARG.io/frontend/src/visual/map.tsx), [`frontend/src/visual/graph.tsx`](file:///d:/MARG.io/frontend/src/visual/graph.tsx), [`frontend/src/visual/chart.tsx`](file:///d:/MARG.io/frontend/src/visual/chart.tsx), [`frontend/src/visual/section.tsx`](file:///d:/MARG.io/frontend/src/visual/section.tsx)

| Visual Module | Library | Purpose |
|---|---|---|
| **3D Corridor Twin** (`corridor3d.tsx`) | Three.js + `OrbitControls` | Interactive 3D highway alignment terrain, bridges, culverts, interchanges, camera presets (`iso`/`top`/`left`/`front`), alignment auto-fly, structural wireframe, distance/area measurement tool, PNG snapshot export, and audit-status color modes (`fail` / `partial` / `pass` / `field`). |
| **Geospatial Map** (`map.tsx`) | MapLibre GL + `@deck.gl/mapbox` | Corridor scatter/overlay layers across resolved asset coordinates (`latitude`/`longitude`) and field inspection GPS points. |
| **Provenance Graph** (`graph.tsx`) | Cytoscape | Directed lineage graph connecting uploaded documents, normalized assets, validation rules, and observations. |
| **Analytics & Cost Charts** (`chart.tsx`) | ECharts (`CanvasRenderer`) | Chainage-vs-variance scatter distributions and package cost telemetry. |
| **Cross-Section View** (`section.tsx`) | Three.js | Structural cross-section visualization driven by extracted width/span parameters. |

---

### 5. Scroll-Scrubbed Landing Cinema

**Modules:** [`frontend/src/landing.tsx`](file:///d:/MARG.io/frontend/src/landing.tsx), [`frontend/src/landing.css`](file:///d:/MARG.io/frontend/src/landing.css), [`frontend/public/frames/`](file:///d:/MARG.io/frontend/public/frames)

- **121-Frame WebP Corridor Diorama (`frame_0001.webp`–`frame_0121.webp`)**: Depicts the progression from DPR whiteboard & desk planning → excavation & culvert trenching → bridge decking → complete 6-lane highway corridor with live control center & floating telemetry.
- **Delta-Time Damped Interpolation**: Uses `requestAnimationFrame` with frame-rate-independent exponential smoothing (`1 - Math.exp(-13 * dt)`) so scroll inertia feels identical across 60Hz, 120Hz, and 144Hz displays, plus `prefers-reduced-motion` direct snapping.
- **Sub-Frame Crossfading & Coarse-to-Fine Preloading**: Preloads frame `0` and the last frame first, followed by coarse-to-fine strides (`16 → 8 → 4 → 2 → 1`) and a priority `±8`-frame window around the active scroll position with off-main-thread `image.decode()`. During slow glides, consecutive frames crossfade smoothly via `globalAlpha`.

---

### 6. Field Evidence & Offline-First PWA

**Modules:** [`frontend/src/field.tsx`](file:///d:/MARG.io/frontend/src/field.tsx), [`frontend/src/lib/offline.ts`](file:///d:/MARG.io/frontend/src/lib/offline.ts), [`frontend/public/sw.js`](file:///d:/MARG.io/frontend/public/sw.js), [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py) (`location_status`, `capture`)

- **IndexedDB Offline Queue (`marg-field` v2)**: Caches assigned field tasks (`tasks` store) and queues captured photos (`captures` store) with explicit user consent, notes, and browser Geolocation coordinates + accuracy (`meters`) when connectivity is absent.
- **Idempotent Sync & Spatial Verification**: Submitting (`sendCapture`) sends an idempotency `capture_id` so retries never duplicate evidence. Server-side `location_status` checks GPS radius and accuracy thresholds against the target coordinate (and updates PostGIS `geography(Point, 4326)` in shared mode); missing GPS readings are explicitly recorded as unverified.

---

### 7. Security, RBAC, Presentation Mode & Database Architecture

**Modules:** [`supabase/migrations/202612020001_marg.sql`](file:///d:/MARG.io/supabase/migrations/202612020001_marg.sql), [`backend/marg/repository.py`](file:///d:/MARG.io/backend/marg/repository.py), [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py)

- **PostgreSQL Schema (`marg` & `public`)**:
  - `marg.workspaces`: Project JSONB state snapshots with `(state::jsonb->>'id') = id` integrity constraint.
  - `marg.audit`: Append-only event ledger protected by the `audit_append_only` trigger (`before update or delete or truncate` raises `'Audit events are append-only'`).
  - `marg.ingestion_jobs`: Lease-backed async job queue (`queued`, `running`, `completed`, `failed`, `attempt`, `lease_until`).
  - `marg.marg_locations`: PostGIS `geography(Point, 4326)` with GiST spatial index.
  - `marg.marg_clause_index`: Full-text `tsvector` GIN index + `extensions.vector(768)` for Ollama semantic retrieval.
  - `public.marg_members` & `public.marg_events`: Protected by Row-Level Security (`auth.uid()`) and published to **Supabase Realtime**.
  - `marg-private` Storage bucket: Private (`public = false`), 24 MiB file limit.
- **Role-Based Access & Presentation Mode**:
  - Project roles (`owner`, `officer`, `uploader`, `viewer`) enforced per endpoint via `authorize()`.
  - When `MARG_DISABLE_AUTH=1` (used in passwordless presentation mode), unauthenticated requests resolve cleanly to an isolated synthetic demo officer workspace (`_demo_actor_id`), while authenticated Supabase JWTs continue to resolve individual users.
- **Optional AI Providers (`backend/marg/providers.py`)**:
  - **Ollama (`embed`)**: Generates 768-dimensional vectors for semantic clause search (`GET /clauses?semantic=true`) against registered standard clauses only.
  - **Gemini (`format_hint`)**: Opt-in (`MARG_ENABLE_GEMINI=1`) generic help endpoint (`/api/v1/help/{mapping|proof}`) with retry/backoff and 300s cache—never sends project documents.

---

## Repository Structure

```text
MARG.io/
├── backend/
│   ├── Dockerfile                 # Python 3.12-slim + Poppler + Tesseract OCR + uv package install
│   ├── requirements.txt           # Core FastAPI, pypdf, DuckDB, ezdxf, Pillow, psycopg, httpx
│   ├── marg/
│   │   ├── api.py                 # FastAPI REST v1 endpoints, auth, RBAC, exports, demo seeding
│   │   ├── config.py              # Environment & mode configuration (local | shared)
│   │   ├── repository.py          # Dual SQLite / PostgreSQL + Supabase Storage persistence
│   │   ├── worker.py              # Shared-mode lease-based ingestion worker
│   │   ├── extraction.py          # Format sniffing, safe ZIP, CSV/DXF/GeoJSON/PDF extraction
│   │   ├── workbook.py            # Safe XLSX/XLSM XML & formula extraction
│   │   ├── pdf_layout.py          # Vector line/table detection, Poppler previews, residual regions
│   │   ├── dimensions.py          # Witness-line dimension label extraction
│   │   ├── page_batches.py        # Large-PDF batched processing & caching
│   │   ├── validation.py          # Decimal normalization, cross-doc, BOQ & curve checks
│   │   ├── crossings.py           # Crossing appraisal & take-off commercial preview
│   │   ├── cost_register.py       # Cost & rate-analysis register builder
│   │   ├── curve_register.py      # Horizontal/vertical curve register & crossing seeder
│   │   ├── providers.py           # Ollama 768-d embeddings & Gemini generic help
│   │   ├── evaluate_parsing.py    # CLI parsing benchmark evaluator
│   │   ├── check_services.py      # Infrastructure health diagnostics
│   │   └── demo.py                # Synthetic Western Bypass Corridor fixture seeder
│   └── tests/                     # Pytest suite (48+ workflow & provider tests)
├── frontend/
│   ├── Dockerfile                 # Multi-stage Node 24 build -> Nginx :8080 SPA & API proxy
│   ├── nginx.conf                 # Static export + /api/ & /health reverse proxy
│   ├── wrangler.jsonc             # Cloudflare Workers static SPA deployment config
│   ├── public/
│   │   ├── frames/                # 121 WebP scroll-animation frames (frame_0001..frame_0121)
│   │   ├── banners/               # Architectural SVG banners
│   │   └── sw.js                  # Offline-capable service worker
│   └── src/
│       ├── landing.tsx / .css     # 121-frame canvas scroll diorama & marketing pages
│       ├── about-working.tsx      # About & How MARG Works interactive walkthroughs
│       ├── app.tsx                # Router, auth/presentation shell, project portfolio
│       ├── overview.tsx           # Project KPI dashboard & GSAP entry transitions
│       ├── review.tsx             # Documents, Data Explorer, Evidence Inspector, Observations
│       ├── crossings.tsx          # Crossing appraisal & commercial impact preview
│       ├── modules.tsx            # Corridor, 3D Model, Geometry, Cost, Rules, Revisions, Reports, Admin
│       ├── field.tsx              # Mobile-ready geotagged field capture & offline queue UI
│       ├── visual/                # Three.js 3D twin, MapLibre/deck.gl map, Cytoscape graph, ECharts
│       └── lib/                   # Typed API client (api.ts) & IndexedDB offline store (offline.ts)
├── supabase/migrations/
│   └── 202612020001_marg.sql      # PostgreSQL, PostGIS, pgvector, RLS, audit trigger & Storage bucket
├── fixtures/                      # Synthetic evaluation manifests, revised GAD CSV, sample exports
├── test/                          # End-to-end Playwright officer acceptance & NH999 benchmark assets
├── compose.yaml                   # Local Docker Compose stack (frontend + backend)
├── compose.shared.yaml            # Shared-mode Compose override (+ worker + Supabase env)
├── render.yaml                    # Render Docker web service blueprint (presentation mode)
└── render.shared.yaml             # Render Python web service blueprint (shared Supabase mode)
```

---

## REST API Surface (`/api/v1`)

| Domain | Endpoints |
|---|---|
| **Health & Auth** | `GET /health`, `POST /api/v1/auth/demo-session`, `GET /api/v1/help/{mapping\|proof}` |
| **Projects & Access** | `GET/POST /api/v1/projects`, `GET /api/v1/projects/{id}`, `POST /api/v1/projects/{id}/members`, `GET/POST /api/v1/projects/{id}/banner` |
| **Ingestion & Evidence** | `POST /api/v1/projects/{id}/uploads`, `GET /api/v1/projects/{id}/jobs/{job_id}`, `GET /api/v1/projects/{id}/facts`, `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}`, `GET /api/v1/projects/{id}/sources/{sid}/evidence`, `GET .../preview`, `POST .../review`, `GET .../original` |
| **Validation & Governance** | `POST /api/v1/projects/{id}/validation-runs`, `GET /api/v1/projects/{id}/revisions/{n}`, `GET /api/v1/projects/{id}/observations`, `GET /api/v1/projects/{id}/observations/{oid}`, `POST .../decisions`, `GET/POST /api/v1/projects/{id}/clauses`, `POST /api/v1/projects/{id}/rules`, `POST .../approve` |
| **Crossings** | `GET /api/v1/projects/{id}/crossings`, `GET /api/v1/projects/{id}/crossing-candidates`, `POST /api/v1/projects/{id}/crossings`, `POST .../review`, `POST .../preview` |
| **Field & Analytics** | `POST /api/v1/projects/{id}/field-tasks`, `POST .../evidence`, `GET /api/v1/projects/{id}/field-evidence/{pid}/image`, `POST .../review`, `GET /api/v1/projects/{id}/events`, `GET /api/v1/projects/{id}/analytics`, `GET /api/v1/projects/{id}/exports/{facts\|review}` |

---

## Quick Start

### 1. Live Presentation Site
Open **[https://marg.24070579.workers.dev/](https://marg.24070579.workers.dev/)** and select **Go to console → Western Bypass Corridor** to inspect the seeded corridor, observations, 3D model, crossing appraisals, and document proofs.

### 2. Run with Docker Compose (Recommended Local / Shared Stack)

Start Docker Desktop (Linux containers), then from the repository root:

```powershell
docker compose up --build -d --wait
```

- Open **[http://localhost:8080](http://localhost:8080)** (frontend Nginx proxies `/api/*` and `/health` directly to the FastAPI backend).
- Inspect logs or stop services:
  ```powershell
  docker compose logs -f frontend backend
  docker compose down
  ```
- For shared PostgreSQL/Supabase mode, see [docs/DOCKER.md](file:///d:/MARG.io/docs/DOCKER.md).

### 3. Run Locally Without Docker

**Backend (Python 3.12+):**
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt
$env:MARG_MODE = 'local'
.\.venv\Scripts\python -m uvicorn marg.api:app --app-dir backend --host 127.0.0.1 --port 8000
```

**Frontend (Node 24+):**
```powershell
cd frontend
npm install
npm run dev
```
Open **[http://localhost:5173](http://localhost:5173)** (Next.js dev rewrites `/api/*` to `http://127.0.0.1:8000`).

---

## Verification & Walkthrough

### Automated Test & Build Checks
```powershell
# Backend unit & workflow tests
$env:PYTHONPATH = 'backend'
python -m pytest -q backend/tests

# Frontend TypeScript check & static export build
cd frontend
npx tsc --noEmit
npm run build
```

### Synthetic Officer Walkthrough (**Western Bypass Corridor**)
1. Open **Observations** and select **Schedule span reconciliation** for **B-07** (`30 m` schedule vs `25 m` GAD register, `5 m` delta) and inspect the linked cell/PDF proofs before recording an officer decision.
2. Open **Documents**, replace the GAD Bridge Register with [fixtures/revised-gad.csv](file:///d:/MARG.io/fixtures/revised-gad.csv), then open **Revisions** to review the passing recheck and stale decision tracking.
3. Open **Crossing appraisal** (`U-04`, `U-09`, `U-11`), link source passages or schedule rows, and test the rectangular take-off commercial impact preview.
4. Open **3D Corridor** to inspect bridge/culvert alignments, switch color modes by audit outcome, fly along the corridor, or measure distances.
5. Open **Field evidence**, select an assignment, attach a photo with consent (testing online or offline via IndexedDB queue), and export audit-ready JSON/CSV outputs from **Reports**.
