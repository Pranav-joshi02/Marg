# MARG — Multi-source Audit & Road Governance

> **Deterministic, proof-carrying National Highway DPR appraisal, cross-document reconciliation, 3D corridor digital twin, and workspace-aware mobile field capture PWA.**
>
> **Track:** NHAI Innovation Hackathon 8.0 — *Automated AI-Enabled Review & Validation of National Highway Detailed Project Reports (DPRs)*  
> **Live Console:** [`https://marg.24070579.workers.dev/projects`](https://marg.24070579.workers.dev/projects) · **Mobile Field Portal:** [`https://marg.24070579.workers.dev/field`](https://marg.24070579.workers.dev/field)  
> **Complete Technical Dossier (`21` Volumes · `436` A4 Pages):** [`MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf`](docs/hackathon-dossier/pdf_reports/MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## Overview

Highway Detailed Project Reports (DPRs) span thousands of pages across executive reports, horizontal and vertical alignment design sheets, structure schedules, General Arrangement Drawings (GADs), CAD drawings, Bills of Quantities (BOQs), unit-rate analyses, geotechnical logs, and corridor GIS alignments. Manual appraisal across consultant revisions routinely misses unit/rounding discrepancies, omitted drawings, stationing conflicts, and unsupported cross-references.

**MARG** replaces opaque chatbot summarization with an **evidence-bound engineering verification engine**:
1. **Zero Silent Drops** — Every uploaded file (including nested ZIP archives bounded against zip-slip and compression bombs) is fingerprinted with SHA-256, dispatched by magic bytes, tracked for page-level residual ink (`32×32` Poppler visual grid), and routed to an explicit officer queue when scanned or unlabelled.
2. **Proof-Carrying Findings** — Every validation check records exact source identifiers, physical locators (`R{row}C{col}`, PDF page + normalized `bbox`, or DXF entity layer), raw vs. SI normalized `Decimal` values, deterministic calculation traces, and explicit `insufficient_evidence` abstentions when counterpart inputs are absent or formula-driven.
3. **Deterministic Math, Human Governance** — Metric conversions, Indian `2,2,3` lakhs/crores comma grouping (`1,25,000`), chainage station math (`12+400 → 12400 m`), and display-precision rounding bounds execute in exact `Decimal` arithmetic (`<= 1e15`), while severity overrides, crossing exclusions, `can_resolve` passing-recheck enforcement (`HTTP 409`), and final adjudications stay strictly with human NHAI officers.
4. **Append-Only Auditability** — All workspace mutations increment optimistic locks (`version`), snapshot revision lineage, notify active viewers via Supabase Realtime, and emit immutable rows protected by the PostgreSQL `audit_append_only` database trigger.

---

## System Architecture

MARG runs a single unified FastAPI + Next.js 16.5 codebase across two identical functional modes:
- **Local / Presentation Mode (`MARG_MODE=local`)**: Runs against SQLite (`.marg/workspace.sqlite3`), local content-addressed blobs (`.marg/objects/`), and in-process background execution — ideal for Docker Compose, air-gapped evaluation, and zero-login presentation demos (`MARG_DISABLE_AUTH=1`).
- **Shared Production Mode (`MARG_MODE=shared`)**: Runs on **Supabase** (PostgreSQL + PostGIS `3.3.7` + pgvector `0.8.2` + Auth + private `marg-private` Storage + Realtime `marg_events` under RLS), a standalone leased ingestion worker (`python -m marg.worker` with `FOR UPDATE SKIP LOCKED` and 60s heartbeats), and optional **Ollama** / **Gemini** helpers.

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (Next.js 16.5 Static Export · React 19 · TypeScript)"]
        Landing["121-Frame WebP Scroll Diorama<br/>(landing.tsx · Canvas 2D · Damped rAF)"]
        Workspace["15-View Officer Workspace<br/>(app.tsx · overview.tsx · review.tsx · crossings.tsx · modules.tsx)"]
        Visuals["Interactive Corridor Twin & Graphs<br/>(Three.js 3D · MapLibre + deck.gl · Cytoscape · ECharts)"]
        PWA["Workspace-Aware Field PWA & Dynamic QR<br/>(field.tsx · lib/qr.ts · lib/offline.ts · sw.js)"]
    end

    subgraph Edge["Edge & Proxy Layer"]
        CF["Cloudflare Workers Static Assets<br/>(marg.24070579.workers.dev)"]
        Nginx["Nginx Reverse Proxy (:8080)<br/>(Docker Compose)"]
    end

    subgraph API["Backend Control Plane (FastAPI · Uvicorn · Python 3.12)"]
        Router["REST API v1 (/api/v1/*)<br/>JWT/Local Auth · RBAC · Optimistic Locking"]
        Extractor["Multi-Format Extraction & Layout<br/>(pypdf · Poppler · ezdxf · defusedxml · Tesseract · DuckDB)"]
        Validator["Deterministic Reconciliation Engine<br/>(Decimal Normalization · Crossings · BOQ B01-B04 · Curves X04)"]
        Providers["Optional Decoupled AI Providers<br/>(Ollama 768-d Clauses · Gemini Generic Help)"]
    end

    subgraph Async["Shared-Mode Background Worker"]
        Worker["Leased Ingestion Worker<br/>(marg.worker · SKIP LOCKED · 60s Lease)"]
    end

    subgraph Data["Persistence & Storage"]
        LocalDB[("Local Mode<br/>SQLite + .marg/ Blobs")]
        SupaPG[("Shared Mode<br/>PostgreSQL + PostGIS + pgvector + RLS + audit_append_only")]
        SupaStore[("Supabase Private Bucket (marg-private)<br/>+ Realtime (public.marg_events)")]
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

## Core Functional Capabilities

### 1. Multi-Format Extraction, Vector CAD & Residual Visual Boxing
**Modules:** [`backend/marg/extraction.py`](backend/marg/extraction.py), [`backend/marg/workbook.py`](backend/marg/workbook.py), [`backend/marg/pdf_layout.py`](backend/marg/pdf_layout.py), [`backend/marg/dimensions.py`](backend/marg/dimensions.py), [`backend/marg/page_batches.py`](backend/marg/page_batches.py)

- **Magic-Byte Dispatch & Bomb Protection (`identify`, `safe_zip`)**: Accepts one standalone PDF up to 40 MiB based on its file signature. Other uploads have a 24 MiB combined limit. Archive expansion retains its own byte and entry limits.
- **Spreadsheet Formula Guard (`workbook.py`)**: Traverses OOXML spreadsheets with `defusedxml`; cells containing `<f>` formulas preserve both formula expressions and cached `<v>` values with `usable=False`, preventing stale Excel caches from causing false passes.
- **Native PDF Layout, Residual Grid & Selective OCR (`pdf_layout.py`, `extraction.py`)**:
  - `pypdf` CTM visitors capture up to `40,000` text runs and `1,000` XObject/inline images per batch with normalized `[0..1]` bboxes and multi-page continuation table headers.
  - Poppler `pdftoppm` (`-scale-to 768 -gray`) masks out extracted native runs and clusters uncovered dark pixels (`< 205`) on a `32×32` grid via 4-connected BFS into `unassigned visual region` review items.
  - Render and Docker Compose enable single-threaded Tesseract (`OMP_THREAD_LIMIT=1`, `MARG_ENABLE_OCR=1`). MARG selects up to eight pages per PDF for OCR, prioritizing blank scans and vector-stream-limit (`LimitReachedError`) CAD pages ahead of native-rich pages with small title-block logos, and marks deferred pages in the evidence list. Eligible mixed pages use a crop from a 2200-pixel render; full-page OCR uses a 2600-pixel render with `autocontrast(cutoff=0.2)`, `tessedit_do_invert=0`, and sparse-text recognition (`--psm 11`) on wide pages. Explicit labels and callouts (`Ch. 12+500`, `Clear span 25 m`, `Radius 600 m`) with adequate OCR confidence (`>= 75`) appear as field suggestions with their original text and bounding box. OCR evidence requires review.
- **Vector PDF Witness-Line Dimensions (`dimensions.py`)**: Parses raw PDF vector path streams (`m`/`l`/`S` strokes + dimension text labels) to extract true CAD span dimensions (e.g., `25 m` underpass span) directly alongside interactive SVG geometry.
- **24-Page Checkpointed Batching (`page_batches.py`)**: Processes 1,600+ page DPRs in `24`-page gzipped JSON batches with recursive halving on dense overflows and disk checkpoints.

### 2. Deterministic Normalization, Cross-Doc Validation & Rule Safety Gate
**Modules:** [`backend/marg/validation.py`](backend/marg/validation.py), [`backend/marg/cost_register.py`](backend/marg/cost_register.py), [`backend/marg/curve_register.py`](backend/marg/curve_register.py), [`docs/engineering-rule-catalogue.csv`](docs/engineering-rule-catalogue.csv)

- **Canonical Asset & Chainage Identity (`facts_and_assets`)**: Groups structure observations by `(chainage_system, asset_id)` (keeping `design` and `existing` stations isolated) and attaches verified WGS-84 coordinates `[lon, lat]`.
- **Cross-Document Comparison (`evaluate`, `numeric_check`)**: Evaluates `SPAN`, `WIDTH`, and active `compare`/`product` rules across `schedule`, `drawing`, and `report` sources (e.g., `B-07`: `|30 − 25| = 5 m > 0.10 m` → `Fail`; `B-14`: missing GAD entry → `Insufficient Evidence`).
- **BOQ Arithmetic & Rate-Analysis Engine (`B01`–`B04`)**: Validates priced BOQ extensions (`quantity × rate = amount`), BOQ-to-rate-analysis joins (`B02`), resource component extensions (`B03`), and direct-cost roll-ups (`B04`), normalizing Indian `2,2,3` digit grouping while allowing exact exponent-derived printed rounding bounds (`dq = 10^e / 2`).
- **Horizontal Curve Schedule vs. Plan Check (`X04`)**: Extracts 12-column curve tables (`TS`, `SC`, `CS`, `ST`, `R`, `Ls`, `e`, `Lc`) and plan annotations with printed revision stamps to verify alignment consistency across volumes.
- **Declarative Rule DSL & Minimum Threshold Gate (`POST /rules/{id}/approve`)**: Allows `owner`/`expert` approval of `compare` and `product` rules while intentionally `HTTP 409`-gating standalone `minimum` thresholds until terrain/design-speed applicability predicates and fixture suites are supplied.

### 3. Crossing Appraisal, Vector Dossiers & 15-View Governance Console
**Modules:** [`backend/marg/crossings.py`](backend/marg/crossings.py), [`frontend/src/crossings.tsx`](frontend/src/crossings.tsx), [`frontend/src/review.tsx`](frontend/src/review.tsx), [`frontend/src/modules.tsx`](frontend/src/modules.tsx), [`frontend/src/visual/*`](frontend/src/visual)

- **10-Slot Crossing Appraisal (`U-04`, `U-09`, `U-11`)**: Surfaces consultation suggestions, debounced candidate schedule linking (`EvidenceIndex`), vector GAD SVG witness lines, explicit exclusion workflows, and a non-publishing `L × W × D × rate` commercial impact simulator (`20×6×1 → 20×6×1.2 m` = `+₹1,92,000`).
- **On-Demand Poppler Evidence Proofs**: `GET .../evidence/{bid}/preview` renders the exact source PDF page at `scale=1400` and highlights `block['bbox']` in crisp `#e55517` inside the observation proof drawer.
- **Multimodal Visualization Suite**:
  - **Three.js 3D Corridor Twin (`corridor3d.tsx`)**: Equirectangular terrain mesh (`72×56`), `CatmullRomCurve3` ribbons, `ISO`/`TOP`/`LEFT`/`FRONT` camera presets, fly-through, raycast distance/area tool, and zero-idle-render diffing.
  - **MapLibre GL + deck.gl (`map.tsx`)**, **Cytoscape Provenance Graph (`graph.tsx`)**, **ECharts Telemetry (`chart.tsx`)**, **Three.js Deck Section (`section.tsx`)**, and **121-Frame WebP Scroll Diorama (`landing.tsx`)**.
- **Revision Lineage & Safe Exports**: Tracks `supersedes` chains (`source_lineages()`), preserves pre-revision traces (`Historical · Pass`), enforces `can_resolve=True` before observation closure, and exports `csv_safe()` formula-neutralized CSVs alongside complete JSON review packs.

### 4. Workspace-Aware Mobile Field Photo Capture, Offline PWA & QR Access
**Modules:** [`frontend/src/field.tsx`](frontend/src/field.tsx), [`frontend/src/lib/qr.ts`](frontend/src/lib/qr.ts), [`frontend/src/lib/offline.ts`](frontend/src/lib/offline.ts), [`frontend/public/manifest.webmanifest`](frontend/public/manifest.webmanifest), [`frontend/public/sw.js`](frontend/public/sw.js), [`backend/marg/api.py`](backend/marg/api.py) (`L341-L364`, `L803-L921`)

MARG ships a responsive Progressive Web App (`display: "standalone"`, `start_url: "/field"`, Service Worker `marg-next-shell-v1`) designed for smartphone site capture with zero native app install:

| Mobile Field Workspaces QR (`/field`) | Corridor Portfolio Console QR (`/projects`) |
| :---: | :---: |
| ![Mobile Field Workspaces QR](docs/hackathon-dossier/assets/diagrams/qr_field_workspaces.png) | ![Corridor Workspace Portfolio QR](docs/hackathon-dossier/assets/diagrams/qr_projects_portfolio.png) |

- **Workspace-Dependent Mobile Access**:
  - Scanning **`/field`** loads the active user's assigned workspaces dynamically and links directly to `/projects/<workspace_id>/field` (preventing hardcoded-UUID errors across shared accounts or new projects).
  - Inside any workspace's **Field evidence** tab, clicking **`Phone capture QR`** generates a live in-browser ISO/IEC 18004 ECC-M SVG QR (`frontend/src/lib/qr.ts`) pointing straight to `${origin}/projects/${project.id}/field?task=${task.id}` for that exact corridor and task.
  - Dedicated `field` members are locked by UI route guard (`app.tsx`) and API RBAC (`403`/`404`) strictly to their assigned tasks and their own uploaded evidence.
- **Hardware Camera, High-Accuracy GPS & Durable Offline Queue**:
  - Uses rear hardware camera intent (`<input type="file" capture="environment" accept="image/jpeg,image/png,image/webp" />` with `24 MiB` limit and `URL.createObjectURL` cleanup).
  - Acquires `navigator.geolocation.getCurrentPosition({ enableHighAccuracy: true, timeout: 12000, maximumAge: 0 })` and enforces a `60 s` capture-to-fix freshness guard plus `+300 s` clock-skew check.
  - Queues offline captures in `IndexedDB` `'marg-field'` v2 (`captures` with `['user', 'project']` compound index + `tasks` cache, capped at `12` photos / `48 MiB` per user), automatically replaying via `capture_id` UUID idempotency (`201` on duplicate retry, `409` on payload mutation) when connectivity returns.
- **Dual-Runtime Geofencing & Officer Appraisal**:
  - Computes geodesic distance via **PostGIS `ST_Distance`** (`shared` mode) or **WGS-84 Haversine** (`R = 6,371,008.8 m` in `local` mode) against uncertainty bounds: `within` (`d + acc <= R`), `outside` (`d - acc > R`), `uncertain` (straddling boundary), or `unverified` (missing GPS, `acc > max_accuracy`, or `> 60 s` stale fix).
  - Reviewing officers inspect private blobs (`GET .../field-evidence/{pid}/image`) and submit `verified` (locks task against further uploads) or `rejected` (reopens phone recapture) decisions.

---

## Comprehensive Technical Dossier (`21` PDFs) & Verification Datasets

Full engineering documentation, architecture diagrams, audit logs, and verification kits are maintained under [`docs/`](docs/):

- **21-Document Master Technical Dossier (`>= 20` A4 pages each, `436` pages total):**
  - Master PDF: [`MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf`](docs/hackathon-dossier/pdf_reports/MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf)
  - Master Index: [`00_INDEX_AND_DELIVERABLES_MAP.md`](docs/hackathon-dossier/00_INDEX_AND_DELIVERABLES_MAP.md) (`21p`)
  - Evaluation Criteria (`01`–`04`, `Project Report` + `Functioning Documentation` each): Innovation Level, Feasibility, Scalability & Sustainability, Presentation & Documentation
  - NHAI DPR Functionalities (`i`–`v`, `Project Report` + `Functioning Documentation` each): Automated Extraction, Technical Validation, Technical Schedule Validation, Completeness & Consistency, Automated Review Observations
  - Turnkey Evaluator Kit (`22p`): [`EVALUATOR_TESTING_GUIDE.md`](docs/hackathon-dossier/06_evaluator_testing_kit/EVALUATOR_TESTING_GUIDE.md)
  - Mobile Field Photo Capture, Offline PWA & QR Guide (`23p`): [`MOBILE_FIELD_CAPTURE_GUIDE.md`](docs/hackathon-dossier/07_mobile_field_capture_guide/MOBILE_FIELD_CAPTURE_GUIDE.md)
- **7-Volume NH-48E Synthetic Benchmark DPR (`1,608` Pages · `103` Seeded Defects):**
  - Compiled Master PDF + Volume I–VII PDFs + Ground-Truth Excel & JSON keys under [`docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/`](docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/), reproducibly built via [`generator/run_all.py`](docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/generator/run_all.py) (`seed = 20261206`, `0` pages `< 120` body chars, `0` unmatched defects).
- **Engineering Audit Compendium (`18` Reports):** [`docs/audit/`](docs/audit/) covering architecture, service health, RLS & security, API tests, mobile PWA (`390×844` Chromium audit), performance benchmarks, bug remediation register, and regression logs.

---

## Repository Structure

```text
MARG.io/
├── backend/
│   ├── Dockerfile                 # Python 3.12-slim + Poppler + Tesseract OCR + uv
│   ├── requirements.txt           # FastAPI, pypdf, DuckDB, ezdxf, Pillow, psycopg, httpx
│   ├── marg/
│   │   ├── api.py                 # FastAPI REST v1 endpoints, auth, RBAC, geofencing, exports
│   │   ├── config.py              # local | shared mode & 24 MiB limits
│   │   ├── repository.py          # Dual SQLite / PostgreSQL + PostGIS + pgvector + Storage
│   │   ├── worker.py              # Leased ingestion worker (SKIP LOCKED + 60s heartbeat)
│   │   ├── extraction.py          # Magic-byte dispatch, safe_zip, DXF/GeoJSON/PDF/OCR
│   │   ├── workbook.py            # defusedxml XLSX/XLSM reader preserving <f> formulas
│   │   ├── pdf_layout.py          # CTM layout boxes, continuation tables, 32x32 Poppler residuals
│   │   ├── dimensions.py          # Vector PDF witness-line geometric span extraction
│   │   ├── page_batches.py        # 24-page checkpointed gzipped batch processor
│   │   ├── validation.py          # Decimal normalization, cross-doc, B01-B04, X04, lineage
│   │   ├── crossings.py           # 10-slot crossing dossiers & LxWxD commercial preview
│   │   ├── cost_register.py       # BOQ & rate-analysis parser (Western & Indian 2,2,3 currency)
│   │   ├── curve_register.py      # 12-column horizontal curve schedule & plan parser
│   │   ├── providers.py           # Optional Ollama 768-d embeddings & cached Gemini help
│   │   ├── evaluate_parsing.py    # Precision / recall / IoU parser scorer
│   │   ├── check_services.py      # PostgreSQL/Auth/Storage/Poppler/OCR/AI readiness probe
│   │   └── demo.py                # Synthetic Western Bypass Corridor (NH 48, PKG-07) seeder
│   └── tests/                     # Pytest regression suite (56 tests)
├── frontend/
│   ├── Dockerfile / nginx.conf    # Multi-stage Node 24 build -> Nginx :8080 SPA & /api proxy
│   ├── wrangler.jsonc             # Cloudflare Workers static SPA deployment config
│   ├── public/
│   │   ├── manifest.webmanifest   # PWA manifest (start_url: /field, standalone)
│   │   ├── sw.js                  # Service worker (marg-next-shell-v1 offline shell cache)
│   │   ├── frames/                # 121 WebP scroll-diorama frames (frame_0001..0121)
│   │   └── banners/               # Corridor card & workspace SVG illustrations
│   └── src/
│       ├── landing.tsx / .css     # 121-frame canvas scroll diorama & landing walkthroughs
│       ├── about-working.tsx      # 6-stage interactive system explainer
│       ├── app.tsx                # 15-view router, Realtime sync, RBAC field lock & fallback
│       ├── overview.tsx           # KPI cards, GeoJSON route canvas, manifest checklist
│       ├── review.tsx             # Documents, Facts, Evidence Inspector (#e55517 bbox), Observations
│       ├── crossings.tsx          # Crossing appraisal dossiers & vector witness-line SVG viewer
│       ├── modules.tsx            # Corridor, 3D Model, Geometry, Cost, Rules, Revisions, Reports, Admin
│       ├── field.tsx              # Mobile field capture, GPS lock, IndexedDB outbox & Phone QR card
│       ├── visual/                # Three.js 3D twin, MapLibre/deck.gl, Cytoscape, ECharts, Section
│       └── lib/                   # Typed API client (api.ts), IndexedDB (offline.ts), QR encoder (qr.ts)
├── docs/
│   ├── engineering-rule-catalogue.csv   # 41 NHAI rule families (B01-10, G01-07, S01-04, X01-10, C01-06, A01-04)
│   ├── audit/                           # 18 verification, benchmark, security & regression reports
│   └── hackathon-dossier/               # 21 Markdown volumes, 15 PNG diagrams/QRs, PDF compiler, sample kits
│       ├── tools/                       # generate_qr.py, generate_diagrams.py, build_dossier_pdfs.py
│       ├── 06_evaluator_testing_kit/    # run_evaluator_smoke_test.py + sample_data/ + 1,608p NH-48E kit
│       ├── 07_mobile_field_capture_guide/
│       └── pdf_reports/                 # Individual A4 PDFs + MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf
├── supabase/migrations/
│   └── 202612020001_marg.sql      # PostgreSQL schema, PostGIS, pgvector, RLS, audit trigger & bucket
├── fixtures/                      # Synthetic evaluation manifests, PDFs & sample exports
├── test/                          # 1,614-page NH-999 stress DPR & Playwright/benchmark scripts
├── compose.yaml / compose.shared.yaml
└── render.yaml / render.shared.yaml
```

---

## REST API Surface (`/api/v1`)

| Domain | Primary Endpoints |
|---|---|
| **Health & Session** | `GET /health`, `POST /api/v1/auth/demo-session`, `GET /api/v1/help/{mapping\|proof}` |
| **Projects & RBAC** | `GET/POST /api/v1/projects`, `GET /api/v1/projects/{id}`, `POST /api/v1/projects/{id}/members`, `GET/POST /api/v1/projects/{id}/banner` |
| **Ingestion & Evidence** | `POST /api/v1/projects/{id}/uploads`, `GET /api/v1/projects/{id}/jobs/{job_id}`, `GET /api/v1/projects/{id}/facts`, `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}`, `GET .../evidence`, `GET .../preview`, `POST .../review`, `GET .../original` |
| **Validation & Rules** | `POST /api/v1/projects/{id}/validation-runs`, `GET /api/v1/projects/{id}/revisions/{n}`, `GET/POST /api/v1/projects/{id}/observations`, `POST .../decisions`, `GET/POST /api/v1/projects/{id}/clauses`, `POST /api/v1/projects/{id}/rules`, `POST .../approve` |
| **Crossings (X10)** | `GET /api/v1/projects/{id}/crossings`, `GET /api/v1/projects/{id}/crossing-candidates`, `POST /api/v1/projects/{id}/crossings`, `POST .../review`, `POST .../preview` |
| **Field, Events & Exports** | `POST /api/v1/projects/{id}/field-tasks`, `POST .../evidence`, `GET /api/v1/projects/{id}/field-evidence/{pid}/image`, `POST .../review`, `GET /api/v1/projects/{id}/events`, `GET /api/v1/projects/{id}/analytics`, `GET /api/v1/projects/{id}/exports/{facts\|review}` |

---

## Quick Start & Turnkey Verification

### 1. Live Presentation Deployment
- **Desktop / Officer Console:** Open **[https://marg.24070579.workers.dev/projects](https://marg.24070579.workers.dev/projects)** and choose **Western Bypass Corridor** (`NH 48 · PKG-07`).
- **Mobile Phone Field View:** Open **[https://marg.24070579.workers.dev/field](https://marg.24070579.workers.dev/field)** directly on Android Chrome or iOS Safari, or click **`Phone capture QR`** inside any workspace's Field view.

### 2. Turnkey 10-Second Evaluator Smoke Test (Zero Setup Beyond Python Deps)
```powershell
python docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py
```
Exercises full local ingestion against `sample_data/`, verifies `B-07` (`5 m` span delta), `E-02` (`₹15,000` BOQ failure), `B-14` (`insufficient_evidence` abstention), Revision 2 recheck (`can_resolve=True`), crossing preview (`+₹1,92,000`), and DuckDB analytics.

### 3. Run Locally with Docker Compose
```powershell
docker compose up --build -d --wait
# Open http://localhost:8080 (Nginx serves SPA and proxies /api/* to FastAPI)
docker compose down
```
For PostgreSQL/Supabase shared mode configuration, see [docs/DOCKER.md](docs/DOCKER.md).

### 4. Run Backend & Frontend Bare-Metal (Windows / Linux / macOS)
```powershell
# Terminal 1 — FastAPI Backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt
$env:MARG_MODE = 'local'
.\.venv\Scripts\python -m uvicorn marg.api:app --app-dir backend --host 127.0.0.1 --port 8000

# Terminal 2 — Next.js Frontend (http://localhost:5173)
cd frontend
npm install
npm run dev
```

### 5. Run Tests, Benchmarks & Dossier Generators
```powershell
# Backend unit & API workflow tests (56 tests)
cd backend
python -m pytest -q

# Frontend TypeScript check & static bundle build
cd ..\frontend
npx tsc --noEmit
npm run build

# Rebuild QR cards, 13 architecture diagrams, and all 21 dossier PDFs (436 pages)
cd ..
python docs/hackathon-dossier/tools/generate_qr.py
python docs/hackathon-dossier/tools/generate_diagrams.py
python docs/hackathon-dossier/tools/build_dossier_pdfs.py

# Regenerate the 7-volume 1,608-page NH-48E benchmark corpus (seed=20261206)
python docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/generator/run_all.py
```

---

## Verified Benchmarks & Regression Metrics

| Check / Benchmark | Verified Measured Output |
|---|---|
| **Backend Test Suite** (`pytest -q`) | **`56 passed`** in `21.58 s` (workflow, idempotency, geofence, security, providers) |
| **1,614-Page NH-999 Stress Extract** | **`173.446 s`** full extract w/ Poppler (`0.107 s/page`, `68 × 24p` batches, **`80.94 MiB`** peak heap); **`95.2 s`** native-only; **`0.987 s`** validate (`2,897` checks) |
| **Revision Replacement Recheck** | **`0.173 s`** (`B-07` GAD Rev 2 check reuse & automatic revalidation) |
| **Parsing Precision & Zero Unflagged Misses** | **`100%` precision** on labelled native fixtures; **`0` unflagged misses** on `mixed-report.pdf` & `scanned-drawing.pdf` (`evaluate_parsing.py`) |
| **1,608-Page NH-48E Master DPR** | **`1,608` pages** across 7 volumes; **`103`** seeded defects (`0` unmatched); **`0`** sparse body pages |
| **Frontend Static Build & Mobile Audit** | **`0`** TypeScript errors; Next.js `16.5.0` Turbopack compile in `3.0 s`; **`0`** prod npm vulnerabilities; **`375.2 px <= 390 px`** mobile overflow-free layout |
| **Dossier & QR Verification** | **`21` PDFs** (`20`–`23` pages each -> **`436` pages**); `cv2.QRCodeDetector` verified exact decode of static `/field`, `/projects`, and dynamic `/projects/{id}/field?task={tid}` QRs |
