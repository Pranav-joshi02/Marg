# MARG — Criterion 2: Feasibility

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Functioning Documentation: Dual-Runtime Database, Leased Worker, Security Quarantine, PostGIS Geofencing, and Offline PWA Mechanics

**System:** MARG (*Multi-source Audit & Road Governance*)  
**Document Role:** Complete engineering functioning specification for Criterion 2 (Feasibility)  
**Primary Source Modules Covered:** `backend/marg/config.py` (`20` L), `backend/marg/repository.py` (`205` L), `backend/marg/worker.py` (`63` L), `backend/marg/extraction.py` (`564` L), `backend/marg/page_batches.py` (`94` L), `backend/marg/pdf_layout.py` (`134` L), `backend/marg/workbook.py` (`46` L), `backend/marg/providers.py` (`62` L), `backend/marg/api.py` (`1,112` L), `backend/marg/check_services.py` (`97` L), `backend/marg/evaluate_parsing.py` (`72` L), `supabase/migrations/202612020001_marg.sql` (`91` L), `frontend/src/lib/offline.ts` (`73` L), `frontend/src/lib/api.ts` (`129` L), `frontend/public/sw.js` (`38` L)

---

## 1. Runtime Configuration & Dual-Mode Architecture

MARG executes an identical FastAPI + static SPA codebase across two operational runtimes controlled by `backend/marg/config.py`:

![MARG Dual-Runtime Feasibility Architecture](../assets/diagrams/arch_04_feasibility_dual_runtime.png)

### 1.1 Environment Contract (`backend/marg/config.py:1–20`)

| Variable | Default / Required | Runtime Scope | Enforced Startup Invariant |
| --- | --- | --- | --- |
| `MARG_MODE` | `'local'` | Both | Raises `RuntimeError` if not in `{'local', 'shared'}`. |
| `MARG_DATA_DIR` | `'.marg'` | Both (`checkpoints/`, local DB/blobs) | Resolved to absolute `Path` (`config.ROOT`). |
| `MARG_DATABASE_URL` | `''` | Required in `shared` | PostgreSQL connection URI; raises `RuntimeError` if absent in `shared`. |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | `''` | Required in `shared` | Validated non-empty at import time in `shared`; `BUCKET = 'marg-private'`. |
| `MARG_ORIGINS` | `'http://localhost:5173,http://127.0.0.1:5173'` | CORS | Split on `,`, stripped of whitespace and trailing `/` (`SEED-01` fix). |
| `MAX_BYTES` | `24 * 1024 * 1024` (`25,165,824`) | Ingress & ZIP | Matches `marg-private` bucket `file_size_limit`. |
| `MARG_ENABLE_OCR` | `'0'` | Extraction | `'1'` enables `_tesseract_tsv` / OCR crop & batch routing (`extraction.py:184, 232`). |
| `MARG_INPROCESS_WORKER` | `'0'` | Shared API | `'1'` spawns daemon thread `_run_inprocess_worker` alongside external `worker.py`. |
| `MARG_SEED_DEMO`, `MARG_ENABLE_DEMO_LOGIN`, `MARG_DISABLE_AUTH` | `'1'`, `'1'`, `'0'` | Demo / Auth | Controls `Western Bypass Corridor` auto-seeding, `/auth/demo-session`, and presenter fallback. |
| `OLLAMA_URL`, `OLLAMA_EMBED_MODEL` | Optional | S07 Hybrid Search | Must return exact `768`-dim finite float array (`providers.py:22–24`). |
| `MARG_ENABLE_GEMINI`, `GEMINI_API_KEY`, `GEMINI_MODEL` | `'0'` | S07 Help Hints | Strictly optional UI formatting help (`mapping`, `proof`); zero core DPR dependency. |

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

---

## 2. Database Schema, Concurrency Locking & RLS Protocols

### 2.1 Complete PostgreSQL / Supabase Migration (`supabase/migrations/202612020001_marg.sql`)

MARG isolates internal operational tables inside the private `marg` schema while exposing strictly RLS-gated read projections in `public`:

```sql
create schema if not exists extensions;
create extension if not exists postgis with schema extensions;
create extension if not exists vector with schema extensions;
create schema if not exists marg;
revoke all on schema marg from public, anon, authenticated;

create table marg.workspaces (
  id text primary key,
  state text not null check ((state::jsonb->>'id') = id)
);

create table marg.audit (
  seq bigint generated always as identity primary key,
  project_id text not null references marg.workspaces(id),
  payload text not null
);
create index audit_project_seq on marg.audit (project_id, seq desc);

create table marg.ingestion_jobs (
  id text primary key,
  project_id text not null references marg.workspaces(id),
  actor text not null,
  payload text not null,
  state text not null check (state in ('queued','running','completed','failed')),
  attempt integer not null default 0,
  available_at timestamptz not null default now(),
  lease_until timestamptz,
  result text,
  created_at timestamptz not null default now()
);
create index ingestion_job_claim on marg.ingestion_jobs(state, available_at, lease_until);

create function marg.keep_audit() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'Audit events are append-only';
end;
$$;
create trigger audit_append_only before update or delete or truncate on marg.audit
for each statement execute function marg.keep_audit();

create table public.marg_members (
  project_id text not null references marg.workspaces(id),
  user_id uuid not null references auth.users(id) on delete cascade,
  primary key (project_id, user_id)
);
create index marg_members_user on public.marg_members(user_id);
alter table public.marg_members enable row level security;
revoke all on public.marg_members from anon, authenticated;
grant select on public.marg_members to authenticated;
create policy marg_members_self on public.marg_members
  for select to authenticated using (user_id = (select auth.uid()));

create table public.marg_events (
  seq bigint generated always as identity primary key,
  project_id text not null references marg.workspaces(id),
  revision integer not null check (revision >= 0),
  event_type text not null,
  created_at timestamptz not null default now()
);
create index marg_events_project on public.marg_events(project_id, seq);
alter table public.marg_events enable row level security;
revoke all on public.marg_events from anon, authenticated;
grant select on public.marg_events to authenticated;
create policy marg_events_members on public.marg_events for select to authenticated using (
  exists (select 1 from public.marg_members member
          where member.project_id = marg_events.project_id and member.user_id = (select auth.uid()))
);
alter publication supabase_realtime add table public.marg_events;

create table marg.marg_locations (
  project_id text not null references marg.workspaces(id),
  task_id text not null,
  point extensions.geography(Point, 4326) not null,
  primary key (project_id, task_id)
);
create index marg_locations_geo on marg.marg_locations using gist (point);

create table marg.marg_clause_index (
  project_id text not null references marg.workspaces(id),
  id text not null,
  content text not null,
  fts tsvector generated always as (to_tsvector('simple', content)) stored,
  embedding extensions.vector(768),
  primary key (project_id, id)
);
create index marg_clause_fts on marg.marg_clause_index using gin (fts);

insert into storage.buckets (id, name, public, file_size_limit)
values ('marg-private', 'marg-private', false, 25165824)
on conflict (id) do nothing;
```

### 2.2 Dual-Mode `Repository` Transaction & Storage Mechanics (`backend/marg/repository.py`)

1. **Connection & SQL Dialect Translation (`connect()`, `sql()`, lines 29–46):**
   - In `shared` mode, opens a `psycopg` connection (`connect_timeout=8`) and executes `SET LOCAL search_path TO marg, pg_catalog` so unqualified references (`workspaces`, `audit`, `ingestion_jobs`, `marg_locations`, `marg_clause_index`) resolve inside `marg` while `public.marg_members` and `public.marg_events` are explicitly schema-qualified.
   - In `local` mode, opens `sqlite3.connect(config.ROOT / 'workspace.sqlite3', timeout=15)` creating `workspaces` and `audit` tables on init.
   - `sql()` dynamically rewrites `?` placeholders to `%s` when `self.pg` is `True`.
2. **Atomic Read-Modify-Write Locking (`change()`, lines 81–106):**
   - Local mode issues `BEGIN IMMEDIATE` before reading `workspaces`.
   - Shared mode issues `SELECT state FROM workspaces WHERE id=%s FOR UPDATE`, serializing concurrent edits to the same project without blocking unrelated projects.
   - When `job` is passed (worker completion), updates `ingestion_jobs` **inside the same transaction** (`WHERE id=? AND attempt=? AND state='running' AND lease_until > now()`), raising `RuntimeError` and rolling back the workspace write if the lease expired or was reclaimed by another worker (`repository.py:90–94`).
   - Synchronizes secondary relational projections atomically on commit: `marg_clause_index` (`clause.created`), `public.marg_members` (`member.updated`), `marg_locations` (`field.assigned`), and `audit` + `public.marg_events` (`event()`).
3. **Content-Addressed Object Storage (`put_blob()`, `get_blob()`, lines 185–205):**
   - Shared mode uploads via Supabase Storage REST (`/storage/v1/object/marg-private/{key}`), treating `HTTP 409` (or `400` with `statusCode == '409'`) as an idempotent content-addressed deduplication hit.
   - Local mode writes atomically to a `.{uuid}.tmp` sibling file before `temp.replace(path)`.

---

## 3. Leased Asynchronous Worker & Checkpointed Batch Pipeline

### 3.1 Worker Claim, Heartbeat & Retry State Machine (`worker.py`, `repository.py:140–179`)

In `shared` mode, `POST /api/v1/projects/{id}/uploads` (`api.py:438–446`) stores raw upload bytes in `marg-private`, inserts a `queued` job into `marg.ingestion_jobs`, optionally wakes `_run_inprocess_worker()`, and immediately returns `HTTP 202` (`{'job_id', 'state': 'queued'}`).

```
[POST /uploads (shared)] --> state='queued', attempt=0
        │
        ▼  claim_ingestion(): FOR UPDATE SKIP LOCKED
[state='running', attempt=attempt+1, lease_until=now()+45m]
        │
        ├──(every 60s)──> renew_ingestion(): extends lease_until +45m
        │
        ├──(success)────> commit_upload() inside repo.change(job=job)
        │                   └─> state='completed', lease_until=NULL
        │
        ├──(HTTPException e.g. 409/422)──> fail_ingestion(retry=False)
        │                                    └─> state='failed'
        │
        └──(transient crash / lease expired)
              ├─ if attempt < 3: fail_ingestion(retry=True) -> state='queued', available_at=now() + 2^attempt s
              └─ if attempt >= 3: claim_ingestion() -> state='failed' ("Worker lease expired three times.")
```

- **Lease Verification (`worker.py:19–37`):** The `heartbeat()` daemon thread wakes every `60` seconds to execute `renew_ingestion(job)`. If renewal returns `False` (lease lost), it sets `stop`, causing the extraction loop to abort immediately (`RuntimeError('Ingestion lease expired')`) before committing partial state.

### 3.2 Checkpointed 24-Page Batching (`page_batches.py:16–94`, `pdf_layout.py:16–42`)

![NH999 1,614-Page Pipeline Throughput and Memory Footprint](../assets/charts/02_nh999_pipeline_throughput.png)

When `len(pdf.pages) > 120` or single-pass `extract_pdf()` hits `ITEM_LIMIT` (`40,000` blocks), `extract_batches(source, data, pdf, extract_pdf)` runs:
1. **Cache Directory Key:** `sha256(json([identity, [digest, role, MARG_ENABLE_OCR, pypdf_version, pdftoppm_path, tesseract_path, extractor_code_sha256]]))`. Updating any of the 7 Python modules (`page_batches.py`, `extraction.py`, `cost_register.py`, `curve_register.py`, `pdf_layout.py`, `dimensions.py`, `validation.py`) automatically invalidates old cached packets.
2. **Header-Stamped Slice File:** Iterates `first = 1, 25, 49, ...` (`size = 24`). Each slice hashes the incoming `continuation_header` (`stamp = sha256(json(header))[:16]`) to form `{first}-{last}-{stamp}.json.gz`.
3. **Recursive Halving on Dense Pages:** If `extract_pdf()` triggers `coverage['overflow']` within `[first, last]` and `first < last`, `process()` recurses on `[first, mid]` and `[mid+1, last]` (`page_batches.py:45–49`).
4. **Deterministic Gzipped Storage & Block Compaction:** Completed slices serialize cleanly (`gzip.compress(..., mtime=0)`), upload to `{identity}/extraction/{sha256}.gz`, and re-key block UUIDs deterministically via `uuid5(NAMESPACE_URL, source['id'] + '/' + old_id)`. Non-record `text`, `unmapped columns`, and `unassigned visual region` blocks are grouped per page (`page_batches.py:77–87`) so `marg.workspaces.state` stays compact (`80.94 MiB` peak heap on 1,614 pages) while full per-run evidence remains downloadable from `GET /sources/{sid}/batches/{first}`.
5. **Bounded Poppler Rendering (`pdf_layout.py:16–41`):** `previews()` writes the PDF once into a `TemporaryDirectory`, invokes `pdftoppm -f {start} -l {end} -scale-to {scale} -gray` in **8-page chunks**, yields each PIL `Image`, and immediately unlinks the `.pgm` file.

---

## 4. Extraction Security, Quarantine & Residual Coverage Mechanics

### 4.1 Magic-Byte Identification & Streaming ZIP-Bomb Guard (`extraction.py:19–83`)

| Function | Line Range | Security / Structural Rule Enforced | Rejection / Failure Behavior |
| --- | --- | --- | --- |
| `identify(name, data)` | `19–32` | Matches magic bytes: `%PDF-`, PNG, JPEG, TIFF (`II*`/`MM*`), WebP (`RIFF...WEBP`), ZIP/OOXML (`PK\x03\x04`), NUL-free text extensions (`b'\x00' not in data[:4096]`). | Unknown binary returns `('', 'application/octet-stream')` → `status='unsupported'` (original retained). |
| `safe_zip(data)` | `35–56` | Checks `len(files) <= 100`, `sum(file_size) <= MAX_BYTES`, rejects `is_absolute()`, `'..'`, `':'`, duplicate casefold names, `flag_bits & 1` (encrypted), UNIX symlinks (`0o120000`). Streams `archive.open(item)` in `65,536`-byte chunks decrementing `remaining = MAX_BYTES`. | Raises `ValueError`; `extract()` sets `status='quarantined'` and clears all `children` (`extraction.py:551–555`). |
| `geo_features(payload)` | `63–83` | Validates GeoJSON `FeatureCollection`/`Feature`/`Point`/`LineString`/`MultiLineString`; caps at `5,000` features, `10,000` points/line, `100` parts/multiline; enforces finite `lon in [-180, 180]`, `lat in [-90, 90]`. | Raises `ValueError` on collection overflow; silently drops invalid geometries and counts `omitted` (`status='partial'`). |

### 4.2 OOXML Workbooks, Text Documents & CAD Parsing (`workbook.py`, `extraction.py:400–535`)

- **Excel (`.xlsx` / `.xlsm`) (`workbook.py:10–46`, `extraction.py:409–461`):**
  - Streams entries via `safe_zip()`, flags `xl/(media|charts|embeddings|drawings)/` as `review_required=True`.
  - Parses XML with `defusedxml.ElementTree.fromstring` and filters out `TargetMode == 'External'` relationships (`workbook.py:15`).
  - Records hidden sheets (`visibility != 'visible'`) in diagnostics, preserves `mergeCells` without hallucinating filled cells, detects 2-row merged header hierarchies (`is_subheader`), skips repeated mid-table headers, and preserves Excel `<f>` formula strings so `validation.py` forces `usable=False`.
- **Word / PowerPoint (`.docx` / `.pptx`) & XML (`extraction.py:471–515`):**
  - Parses XML via `defusedxml`, flags embedded media/charts/diagrams, detects Word table `gridSpan`/`vMerge` hierarchies (`merged table`, `review_required=True`), and indexes `.kml`/`.gpx`/`.xml` elements with an explicit advisory to import verified GeoJSON.
- **CAD DXF (`.dxf`) (`extraction.py:516–529`):**
  - Reads via `ezdxf.read()`, indexes `TEXT` and `MTEXT` entities with layer/handle locators, flags geometric entities (`LINE`, `ARC`, `DIMENSION`, etc.) as `review_required=True`, and marks `status='partial'`.

### 4.3 PDF Layout Residuals, Selective OCR Crops & Table Continuations (`pdf_layout.py`, `extraction.py`)

![Parsing Precision, Recall, and Zero Silent-Drop Coverage](../assets/charts/03_parsing_precision_recall.png)

1. **Vector & Text Layout (`inspect_layout()`, `pdf_layout.py:44–75`):** Captures up to `40,000` positioned text runs `(x, y, raw, [l, t, r, b])` and `1,000` painted `/Image` XObjects (`Do` / `INLINE IMAGE`), mapping PDF page coordinates to normalized `[0..1]` top-left viewport boxes.
2. **32×32 Ink-Residual Clustering (`residuals()`, `pdf_layout.py:78–103`):** Converts the `768`-px Poppler grayscale page preview to `'L'`, paints white (`255`) rectangles (expanded by `2 px`) over every covered text run and XObject bounding box, thresholds dark ink (`p < 205 -> 255`), box-resamples onto a `32 × 32` grid, marks active tiles (`pixel >= 3`), and runs 4-neighbor BFS to emit normalized bounding boxes `[min_x/32, min_y/32, (max_x+1)/32, (max_y+1)/32]` for every unmapped visual mark.
3. **Continuation-Gated Tables (`table_rows()`, `pdf_layout.py:106–134`):** Requires explicit header rows containing an `asset_id` alias and at least one core metric column (`span_m`, `width_m`, `quantity`, `rate`, `amount`, `chainage_m`), aligns cells within `4 pt` horizontally, and carries `prior` headers onto the next page **only if** the page contains an explicit `continu(ed|ation)` token (`test_native_table_continuation_requires_explicit_marker`).
4. **Selective Mixed-Page OCR Crop & Tesseract TSV (`extraction.py:133–208, 297–365`):**
   - When `MARG_ENABLE_OCR == '1'` and a normal unrotated page has native text plus exactly one embedded image occupying `1%–70%` of page area, MARG renders only that page at `2200 px`, crops the image bounds, runs `_tesseract_tsv` (`tesseract --psm 6 tsv`, `30 s` timeout), and projects word-line bounding boxes back into full-page normalized `[0..1]` coordinates (`extraction.py:314–318`).
   - Full scans, rotated pages, empty crops, or pages with unassigned visual regions batch in `8`-page sub-PDFs through `ocr(..., '.pdf')` (capped at `200` pages). All OCR candidates emit `review_required=True` (`0` silent misses).

---

## 5. Auth, RBAC, Security Guards, PostGIS Geofencing & Hybrid Search

### 5.1 Authentication, Demo Session & RBAC (`api.py:55–138, 231–258, 268–318, 948–950`)

- **`actor()` (`api.py:104–127`):** In `local` mode returns `'local-reviewer'`. In `shared` mode requires `Authorization: Bearer <jwt>` validated via `GET {SUPABASE}/auth/v1/user` (`timeout=8`), returning `401` on missing/invalid JWT and `503` if Supabase Auth is unreachable (unless `MARG_DISABLE_AUTH=1`, which falls back to deterministic `_demo_actor_id()`).
- **`authorize(project, user, allowed)` (`api.py:132–137`):** Returns `HTTP 404` if `project` does not exist or `user not in project['members']` (preventing project-ID enumeration across tenants), and `HTTP 403` if `project['members'][user] not in allowed`.
- **`validate_banner_image()` & CSP (`api.py:268–290, 316–317`):** Enforces `<= 5 MiB`, verifies PNG/JPEG via `Image.verify()`, strips/rejects SVGs containing `<script`, `javascript:`, `onload=`, `onerror=`, or `<foreignobject>`, and serves banners with `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'`.
- **`csv_safe()` (`api.py:948–950`):** Quotes CSV formula triggers (`=`, `+`, `-`, `@`) with `'` before UTF-8-BOM download.

### 5.2 PostGIS Geofencing & Idempotent Field Capture (`api.py:828–892`, `repository.py:134–138`)

```python
# api.py:828-836
def location_status(target, radius, max_accuracy, longitude, latitude, accuracy, captured, located, engine_distance=None):
    if not target or None in (longitude, latitude, accuracy, captured, located) or accuracy < 0 or accuracy > max_accuracy or abs((captured - located).total_seconds()) > 60:
        return 'unverified', None
    delta_lat = math.radians(latitude - target[1])
    delta_lng = math.radians(longitude - target[0])
    a = math.sin(delta_lat / 2)**2 + math.cos(math.radians(latitude)) * math.cos(math.radians(target[1])) * math.sin(delta_lng / 2)**2
    distance = engine_distance if engine_distance is not None else 6371008.8 * 2 * math.asin(math.sqrt(min(1, a)))
    status = 'within' if distance + accuracy <= radius else 'outside' if distance - accuracy > radius else 'uncertain'
    return status, round(distance, 2)
```

- In `shared` mode, `engine_distance` is computed by `repo.distance()` (`SELECT extensions.ST_Distance(point, extensions.ST_SetSRID(extensions.ST_MakePoint(?,?),4326)::extensions.geography) FROM marg_locations WHERE project_id=? AND task_id=?`).
- `capture()` enforces `consent=True`, timezone-aware `captured`/`located` timestamps (`utcoffset() is not None`), anti-future-clock bound (`<= 300 s`), `<= 24 MiB` JPEG/PNG/WebP verified by `Image.verify()`, `capture_id` + `request_signature` SHA-256 idempotency (`201` replay / `409` conflict), and `task['state'] != 'verified'` lock (`409`).

### 5.3 Hybrid `pgvector` + FTS Clause Search & Resilient Gemini Help (`repository.py:112–132`, `providers.py:10–62`)

- **`providers.embed(text)`:** Calls `{OLLAMA_URL}/api/embed`, asserts `isinstance(values, list)`, `len(values) == 768`, and every coordinate is a finite `int`/`float`. Failure degrades gracefully (`embedding = None` on `POST /clauses` and `GET /clauses?semantic=true`).
- **`Repository.clauses()`:** Queries `marg_clause_index` ordered by cosine distance `embedding OPERATOR(extensions.<=>) ?::extensions.vector LIMIT 25`; if `< 25` hits (or `embedding is None`), fills remaining slots via `fts @@ plainto_tsquery('simple', ?)` ranked by `ts_rank(...)`.
- **`providers.format_hint()`:** Restricts prompts to two fixed non-engineering help topics (`mapping`, `proof`), retries HTTP `429`/`503` up to 3 attempts (`0.5 s`, `1.0 s`), caches responses for `300 s`, and validates non-empty string output (`test_providers.py` 8/8 tests).

---

## 6. Offline-First Field PWA & Client Transport Mechanics

### 6.1 Service Worker & IndexedDB v2 Outbox (`sw.js`, `offline.ts`, `api.ts`)

1. **Service Worker (`frontend/public/sw.js:1–38`):** Cache key `marg-next-shell-v1` precaches `['/', '/marg.svg', '/marg-192.png', '/marg-512.png', '/manifest.webmanifest']` plus every `/_next/static/*.(js|css)` chunk extracted from `/`. Navigation requests fall back to cached `/` offline; API `/api/v1/*` and photo endpoints are intentionally excluded from service-worker caching.
2. **IndexedDB v2 Store (`frontend/src/lib/offline.ts:12–73`):** Opens `'marg-field'` v2 creating object stores `'captures'` (indexes: `'user'`, `'userProject'` on `['user', 'project']`) and `'tasks'` (index: `'user'`). `sendCapture(item)` builds multipart `FormData` with `capture_id: item.id`, `consent: 'true'`, `captured`, and optional GPS fields (`located`, `latitude`, `longitude`, `accuracy`).
3. **Client Transport & Fallback (`frontend/src/lib/api.ts:9–119`):**
   - Attaches Supabase Bearer `access_token` automatically.
   - Detects `text/html` fallback pages or unreachable local proxy on `localhost:5173`/`127.0.0.1:5173` and retries directly against `http://{hostname}:8000/api/v1`.
   - `uploadForm()` uses `XMLHttpRequest` to report live upload progress fractions (`onProgress`) into `<DprParsingLoader />`.

### 6.2 Verified Live Operational Screenshots (`06`, `08`, `13`, `15`)

| BOQ Arithmetic Audit (`/cost`, `E-02` ₹15,000 Diff) | Desktop Field Assignment & Verification (`/field`) |
| --- | --- |
| ![Cost and BOQ Audit Highlighting E-02](../assets/screenshots/06-cost-boq-audit.png) | ![Desktop Field Inspection and Photo Review](../assets/screenshots/15-field-desktop.png) |

| Mobile Field Inspection (`390×844` Responsive `/field`) | Normalized Fact & Evidence Explorer (`/data`) |
| --- | --- |
| ![Mobile 390x844 Field Evidence Capture](../assets/screenshots/08-field-mobile.png) | ![Fact and Evidence Explorer](../assets/screenshots/13-data-explorer.png) |

---

## 7. Verification Procedures, Diagnostics & Operations Runbook

### 7.1 Diagnostic & Verification Commands

| Verification Tool | Exact Command (`d:\MARG.io`) | Verified Output & Meaning |
| --- | --- | --- |
| **Backend Unit & Security Suite** | `$env:PYTHONPATH = 'backend'; python -m pytest -v backend/tests` | **47 / 47 passed** in `45.80 s` (`39` workflow + `8` provider tests). |
| **Live Shared Stack Health Check** | `$env:PYTHONPATH = 'backend'; python -m marg.check_services` | Probes `PostgreSQL` (7 tables + Realtime), `Auth`, `Storage` (`marg-private`), `Ollama`, `Gemini`, `Poppler`, and `OCR` concurrently via `ThreadPoolExecutor`. |
| **Parsing Precision / Recall Benchmark** | `$env:PYTHONPATH = 'backend'; python -m marg.evaluate_parsing fixtures/officer-review/labels.json` | Emits JSONL per-file `assignment_precision`, `automatic_recall`, `regions_found`, `misses_on_unflagged_pages` (`0` across all 6 fixtures), and `seconds_per_page`. |
| **Evaluator Smoke Script** | `python docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py` | End-to-end local `TestClient` run: creates project, activates rules, uploads sample CSV/GeoJSON, verifies `B-07` (`5 m`), `B-14` abstention, `E-02` fail, Rev 2 revalidation, and DuckDB analytics. |
| **Frontend Build & Audit** | `cd frontend; npm run build; npm audit --omit=dev --json` | `874 ms` Turbopack compile, `3.5 s` TypeScript, `174 ms` export (`34` chunks, `4.53 MiB`), `0` production vulnerabilities. |

### 7.2 Operational Failure-Mode & Incident Recovery Runbook

| Observed Symptom / HTTP Error | Root Cause in Code | Immediate Operator / Admin Action |
| --- | --- | --- |
| `POST /uploads` returns `413` (`Upload exceeds the 24 MiB combined limit.`) | `api.py:433–434` (`budget = config.MAX_BYTES`) | Split multi-volume DPR PDFs into individual volumes (`<= 24 MiB` each) and upload in sequence or multi-file batches. |
| Uploaded `.zip` displays `status: 'quarantined'` | `extraction.py:35–56, 552–555` (`safe_zip` cap, `..` traversal, symlink, encrypted entry, or `depth >= 2`) | Inspect contractor archive; unpack nested archives and re-upload clean flat volumes. |
| `GET /jobs/{id}` stuck in `state: 'queued'` in shared mode | `worker.py` not running and `MARG_INPROCESS_WORKER != '1'` | Start `python -m marg.worker` or set `MARG_INPROCESS_WORKER=1`; `GET /jobs/{id}` calls `_wake_inprocess_worker()` (`api.py:492–493`). |
| `GET /clauses?semantic=true` falls back to keyword matches | `providers.embed()` failed or Ollama offline (`embedding IS NULL`) | Verify `OLLAMA_URL` and `OLLAMA_EMBED_MODEL` via `check_services.py`; PostgreSQL GIN FTS continues serving keyword queries without outage. |
| `POST /field-tasks/{tid}/evidence` returns `409` | Duplicate `capture_id` with modified payload, or `task['state'] == 'verified'` (`api.py:876–880`) | Clear stale capture from IndexedDB outbox if already synced, or generate a new task for additional follow-up photos. |
| `GET /api/v1/projects` returns `503` in `shared` mode | `actor()` failed to reach `{SUPABASE}/auth/v1/user` (`api.py:114–121`) | Check Supabase Auth health via `check_services.py`; for offline local appraisal switch `MARG_MODE=local`. |
| Browser shows `Session expired or invalid.` (`AUTH-01`) | Stale JWT stored in browser `localStorage` | `app.tsx` auto-invokes `supabase.auth.signOut()` on `401`; click `Sign out` / `Continue as Demo Officer` to obtain a fresh token. |


---

## 8. Complete REST API v1 Reference Matrix (`backend/marg/api.py`)

All routes except `/health` live under prefix `V1 = '/api/v1'` and enforce strict role-based access control (`EDITOR = {'owner', 'officer'}`, `READ = EDITOR | {'uploader', 'expert', 'committee', 'auditor'}`, `ROLES = READ | {'field'}`).

### 8.1 Project Lifecycle, Authentication & Ingestion Routes

| Method & Path | Role Gate | Request / Query Contract | Response & Concurrency Semantics |
|---|---|---|---|
| `GET /health` | Public | None | `200`: `{"status": "ok", "mode": "local" \| "shared"}` (L217–L221). |
| `POST /api/v1/auth/demo-session` | Public (gated) | None | `200`: signs into synthetic demo officer in `shared` mode (`400` in local, `403` if `MARG_ENABLE_DEMO_LOGIN='0'`, L231–L257). |
| `GET /api/v1/projects` | `Actor` | None | `200`: list of `project_card` summaries for projects where `actor in members` (auto-seeds Western Bypass when `MARG_SEED_DEMO='1'`). |
| `POST /api/v1/projects` | `Actor` | `NewProject(name, highway, package, manifest, banner)` | `201`: creates project workspace, assigns sequential default SVG banner, records `project.created` audit event. |
| `GET /api/v1/projects/{id}` | `ROLES` | `?summary=true\|false` | `200`: `field` role receives `tasks` + own `photos` only; `READ` receives full snapshot (`summary=true` omits heavy arrays). |
| `POST /api/v1/projects/{id}/banner` | `EDITOR` | Multipart `file` (`<= 5 MiB`, PNG/JPEG/SVG) | `200`: validates `validate_banner_image()` (blocks `<script>`, `foreignObject`, `onload=`, `javascript:`), stores in private storage. |
| `GET /api/v1/projects/{id}/banner` | `ROLES` | None | `200`: serves binary banner with `CSP: default-src 'none'`, `X-Content-Type-Options: nosniff` (L310–L317). |
| `POST /api/v1/projects/{id}/members` | `owner` | `Member(user_id: UUID, role)` | `200`: upserts role in `workspaces.state['members']` and `public.marg_members` (shared mode). |
| `POST /api/v1/projects/{id}/uploads` | `EDITOR \| uploader` | Multipart `files` (`1–20`), `role`, optional `supersedes` | `201` (local sync) / `202` (`job_id`, shared async); `413` (`> 24 MiB`), `422` (unparseable replacement). |
| `GET /api/v1/projects/{id}/jobs/{job_id}` | `READ` | None | `200`: `{id, state, attempt, result}`; wakes in-process worker when `MARG_INPROCESS_WORKER='1'`. |

### 8.2 Evidence, Validation, Clauses, Rules & Observations Routes

| Method & Path | Role Gate | Request / Query Contract | Response & Concurrency Semantics |
|---|---|---|---|
| `GET /api/v1/projects/{id}/facts` | `READ` | `?q=&asset=&source=&key=&role=&evidence_only=&offset=0&limit=100` | `200`: paginated normalized facts (`limit` capped at `200`). |
| `GET /api/v1/projects/{id}/sources/{sid}/evidence` | `READ` | `?offset=0&block=&unresolved=` | `200`: source coverage metrics, page batches, filtered blocks, and linked `observations[]`. |
| `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}` | `READ` | Path `first: int` | `200`: `application/gzip` compressed 24-page extraction packet; `404` if missing. |
| `GET /api/v1/projects/{id}/sources/{sid}/evidence/{bid}/preview` | `READ` | None | `200`: Poppler PNG (`scale=1400`) with `#e55517` bbox outline; `503` if `pdftoppm` absent. |
| `POST /api/v1/projects/{id}/sources/{sid}/evidence/{bid}/review` | `EDITOR` | `RegionReview(revision, disposition, reason, values, more_rows)` | `200`: promotes `mapped` values to `officer_verified` facts & triggers `revision()`; `409` on stale revision or already reviewed. |
| `GET /api/v1/projects/{id}/sources/{sid}/original` | `READ` | None | `200`: streams original uploaded file (`403` for `field` role). |
| `POST /api/v1/projects/{id}/validation-runs` | `EDITOR` | None | `200`: executes `revision(project, [])` reusing unchanged normalized snapshots. |
| `GET /api/v1/projects/{id}/revisions/{number}` | `READ` | Path `number: int` | `200`: exact historical checks via `revision_checks()`. |
| `GET /api/v1/projects/{id}/observations` | `READ` | `?severity=&state=&asset=&offset=0` | `200`: paginated (`50`/page) review observations (`403` for `field`). |
| `GET /api/v1/projects/{id}/observations/{oid}` | `READ` | None | `200`: full observation proof + `can_resolve` flag (`passing_recheck()`). |
| `POST /api/v1/projects/{id}/observations/{oid}/decisions` | `EDITOR` | `Review(action, reason, version, severity?)` | `200`: records decision + audit event; `409` on stale `version` or `resolved` without passing recheck. |
| `POST /api/v1/projects/{id}/clauses` | `owner \| expert` | `Clause(title, edition, locator, text)` | `201`: stores clause + optional Ollama `768`-d vector in `marg_clause_index`. |
| `GET /api/v1/projects/{id}/clauses` | `READ` | `?q=&semantic=true\|false` | `200`: hybrid `pgvector` cosine + PostgreSQL `tsvector` FTS ranking. |
| `POST /api/v1/projects/{id}/rules` | `owner \| expert` | `Rule(title, operator, field, tolerance, severity, minimum, clause, basis)` | `201`: creates `draft` rule (`422` if `product` rule field `!= 'amount'`). |
| `POST /api/v1/projects/{id}/rules/{rid}/approve` | `owner \| expert` | `Approval(reason)` | `200`: activates `compare`/`product` and triggers `revision()`; `409` on `operator == 'minimum'`. |

### 8.3 Crossings, Field Operations, Analytics & Exports Routes

| Method & Path | Role Gate | Request / Query Contract | Response & Concurrency Semantics |
|---|---|---|---|
| `GET /api/v1/projects/{id}/crossings` | `READ` | `?revision=&summary=&case_id=` | `200`: crossing dossiers + candidate matches + open `questions[]` (`403` for `field`). |
| `GET /api/v1/projects/{id}/crossing-candidates` | `READ` | `?offset=0` | `200`: `10` unregistered report passage suggestions + `more` flag. |
| `POST /api/v1/projects/{id}/crossings` | `EDITOR` | `CrossingCreate(title, passage, revision)` | `201`: creates case idempotently per `(source, passage)` (`409` on stale revision). |
| `POST /api/v1/projects/{id}/crossings/{cid}/review` | `EDITOR` | `CrossingEdit(revision, version, slot, block, ...)` | `200`: links evidence slot / sets decision (`409` stale version, `422` role/origin mismatch). |
| `POST /api/v1/projects/{id}/crossings/{cid}/preview` | `READ` | `CrossingPreview(revision, version, dimensions \| takeoff_csv)` | `200`: non-publishing `{volume, delta, amount}` (`409` stale state, `422` incompatible unit/item). |
| `POST /api/v1/projects/{id}/field-tasks` | `EDITOR` | `Task(title, asset, assignee, latitude, longitude, radius, accuracy, ...)` | `201`: assigns task + writes PostGIS `Point(4326)` in `marg.marg_locations`. |
| `POST /api/v1/projects/{id}/field-tasks/{tid}/evidence` | `ROLES` | Multipart `file`, `capture_id`, `consent`, `captured`, GPS coords | `201`: idempotent retry on same `capture_id` + signature; `409` on payload conflict or closed task. |
| `GET /api/v1/projects/{id}/field-evidence/{pid}/image` | `ROLES` | None | `200`: streams captured field photo (`field` sees own photos only). |
| `POST /api/v1/projects/{id}/field-evidence/{pid}/review` | `EDITOR` | `PhotoReview(action: 'verified' \| 'rejected', reason)` | `200`: updates photo & task verification state (`verified` closes task). |
| `GET /api/v1/projects/{id}/events` | `EDITOR \| auditor` | None | `200`: latest `250` append-only audit events (`marg.audit`). |
| `GET /api/v1/projects/{id}/analytics` | `READ` | None | `200`: DuckDB `1.4.3` (or Python fallback) outcome count roll-up. |
| `GET /api/v1/projects/{id}/exports/{kind}` | `READ` | `kind` in `{'facts', 'review'}`, filter params | `200`: `facts-r{n}.csv` (`csv_safe()` quoted) or `review-r{n}.json`. |
| `GET /api/v1/help/{topic}` | `Actor` | `topic` in `{'mapping', 'proof'}` | `200`: static formatting hint (`providers.format_hint()` if `MARG_ENABLE_GEMINI=1`). |

---

## 9. Offline PWA `IndexedDB` (`marg-field` v2) & Service Worker Cache Protocol

To guarantee operational feasibility along zero-connectivity National Highway stretches, MARG combines a Service Worker app-shell cache (`frontend/public/sw.js`) with a structured `IndexedDB` persistence layer (`frontend/src/lib/offline.ts`):

```text
Database: marg-field (version 2)
 ├── Store: captures (keyPath: "id" [UUID capture_id])
 │    ├── Index "user"        -> keyPath: "user"
 │    ├── Index "userProject" -> keyPath: ["user", "project"]
 │    └── Record: { user, project, task, id, file (Blob/File <= 24 MiB), captured (ISO),
 │                  notes, location?: { latitude, longitude, accuracy, timestamp } }
 └── Store: tasks (keyPath: "id" ["${user}/${project.id}"])
      ├── Index "user"        -> keyPath: "user"
      └── Record: { id, user, project (ProjectCard), tasks (Task[]) }
```

- **Outbox Quota Governance (`frontend/src/field.tsx`):** Enforces a client-side ceiling of **`24 MiB` per photo**, **`12` queued photos**, and **`48 MiB` total outbox bytes** per authenticated user, preventing browser storage eviction during extended offline field drives.
- **Version-2 Migration Safety (`offline.ts`):** `onupgradeneeded` safely creates missing `'user'` and `'userProject'` indexes on pre-existing v1 stores without deleting queued offline captures.
- **Service Worker Routing (`sw.js`, `marg-next-shell-v1`):** Pre-caches `/`, `/marg.svg`, `/marg-192.png`, `/marg-512.png`, `/manifest.webmanifest`, and all hashed `/_next/static/*.(js|css)` chunks parsed from `/` HTML; serves navigation requests **network-first** with `/` fallback and immutable static chunks **cache-first**.
- **Sign-Out Cleanup (`app.tsx`):** Before signing out, `ConsoleRoutes` checks `queued(user)` and warns the engineer if un-synced offline captures remain, then invokes `clearOffline()` upon confirmation so sensitive project task data does not persist across shared field tablets.

---

## 10. Automated Verification Coverage Across `backend/tests/` (`47 / 47` Passed)

| Test Category | Representative Test Functions (`test_workflow.py` & `test_providers.py`) | Invariants Verified |
|---|---|---|
| **Ingestion & Security** | `test_inventory_then_gate_unapproved_technical_rule`, `test_indian_number_formatting_and_security_edge_cases`, `test_project_banner_auto_assignment_and_custom_upload` | Zip-slip & bomb streaming caps (`24 MiB`), `<script>` SVG rejection (`422`), corrupt/encrypted PDF quarantine, CSV `'=CMD()` quoting |
| **Spreadsheets & Formulas** | `test_workbook_preserves_cells_and_merged_ranges`, `test_duplicate_headers_numeric_ambiguity_and_field_target` | Hidden sheet detection, merged-range preservation, `<f>` formula `usable=False`, duplicate header abstention |
| **PDF Layout, OCR & Batching** | `test_hybrid_table_review_and_source_preview`, `test_native_table_continuation_requires_explicit_marker`, `test_mixed_page_reader_receives_only_scan_crop`, `test_large_pdf_archive_access`, `test_checkpoint_retry_after_reader_recovers` | CTM bounding boxes, explicit continuation markers, crop-only OCR (`2 < w/h < 3`), `121`-page batch archive access, `OcrUnavailable` non-caching retry |
| **Cost, Curves & Revisions** | `test_embedded_cost_join`, `test_analysis_components`, `test_boq_file_lineage_reordering_and_resolution`, `test_nh999_native_curve_and_rate_excerpt`, `test_curve_plan_comparison_scope`, `test_legacy_full_snapshot_with_reviewed_boq_survives_upgrade` | `B01`–`B04` precision bounds, `RW-502` `-361 INR/cum`, `X04` curve `Rev`+`PI` checks, lineage survival across row reordering and `v2 -> v7` upgrades |
| **Crossings & Field PWA** | `test_crossing_review_and_draft_estimate`, `test_crossing_decision_and_evidence_links`, `test_field_retry_and_geofence`, `test_finding_field_evidence_links_survive_repository_reopen` | 10-slot evidence concurrency (`409`), `L × W × D` delta math, `capture_id` idempotent retry, `within`/`uncertain`/`outside`/`unverified` classification |
| **Auth & AI Providers** | `test_demo_session_endpoint_controls`, `test_presentation_disable_auth_mode`, `test_malformed_embedding_uses_recoverable_error`, `test_gemini_help_retries_transient_429` | Local vs shared demo controls, `MARG_DISABLE_AUTH` cache, strict `768`-d finite vector check, `429` retry & malformed JSON resilience |


---

## 11. Complete Configuration & Environment Variable Matrix (`config.py`, `providers.py`, `api.py`)

| Environment Variable | Default (`config.py` / Module) | Required In | Functional Impact |
|---|---|---|---|
| `MARG_MODE` | `'local'` | Local & Shared | Selects SQLite + filesystem blobs (`local`) vs. Supabase PostgreSQL + PostGIS + `pgvector` + Storage (`shared`). Raises `RuntimeError` if invalid. |
| `MARG_DATA_DIR` | `'.marg'` | Local & Shared | Root directory for SQLite (`workspace.sqlite3`), local object store (`.marg/objects/`), and 24-page checkpoint packets (`checkpoints/`). |
| `MARG_DATABASE_URL` | `''` | `shared` only | PostgreSQL connection URI (`psycopg` pool, `SET LOCAL search_path TO marg, pg_catalog`). Required in `shared` mode. |
| `SUPABASE_URL` | `''` | `shared` only | Supabase project base URL for `/auth/v1/user`, `/auth/v1/admin/users`, `/auth/v1/token`, and `/storage/v1/object/`. |
| `SUPABASE_ANON_KEY` | `''` | `shared` only | Public anon key attached alongside Bearer token requests to Supabase Auth. |
| `SUPABASE_SERVICE_ROLE_KEY` | `''` | `shared` only | Backend-only privileged key for private `marg-private` storage (`put_blob`, `get_blob`) and demo user provisioning. |
| `MARG_ORIGINS` | `'http://localhost:5173,http://127.0.0.1:5173'` | Local & Shared | Comma-separated CORS allowlist passed to FastAPI `CORSMiddleware` (`GET`, `POST`; `Authorization`, `Content-Type`). |
| `MARG_SEED_DEMO` | `'1'` | Local & Shared | When `'1'`, auto-seeds `Western Bypass Corridor` (`NH 48 · PKG-07`) with 9 synthetic sources and 3 crossings for each new user. |
| `MARG_ENABLE_DEMO_LOGIN` | `'1'` | `shared` only | Controls `POST /api/v1/auth/demo-session` (`403` when `'0'`). |
| `MARG_DISABLE_AUTH` | `'0'` | Presentation | When `'1'` in `shared` mode without Bearer header, falls back to cached `_demo_actor_id()`. |
| `MARG_INPROCESS_WORKER` | `'0'` | Render Free Tier | When `'1'` in `shared` mode, `POST /uploads` and `GET /jobs/{id}` wake a background thread worker inside the API process. |
| `MARG_ENABLE_OCR` | `'0'` (`1` in Docker) | Optional | Enables `_tesseract_tsv()` crop/batch OCR (`extraction.py`); missing `tesseract` binary emits explicit `OCR unavailable` diagnostics. |
| `OLLAMA_URL` / `OLLAMA_EMBED_MODEL` | `''` / `'nomic-embed-text'` | Optional | Enables `providers.embed()` `768`-d vector generation on `POST /clauses`. |
| `MARG_ENABLE_GEMINI` / `GEMINI_MODEL` | `'0'` / `'gemini-2.5-flash'` | Optional | Enables static formatting tips on `GET /api/v1/help/{mapping\|proof}` with `300 s` TTL cache and `429`/`503` backoff. |

---

## 12. Startup Dependency Probes (`check_services.py`) & Worker SQL Contracts

### 12.1 Concurrent Infrastructure Verification (`python -m marg.check_services`)

In `shared` deployments, `backend/marg/check_services.py` (`97` lines) probes every external dependency concurrently inside a `ThreadPoolExecutor` (`timeout = 12 s` per check):
1. **`database()`:** Queries `information_schema.tables` for `workspaces`, `audit`, `ingestion_jobs`, `marg_locations`, `marg_clause_index`, `marg_members`, `marg_events`; verifies `audit_append_only` in `information_schema.triggers`; confirms `postgis` and `vector` extensions are installed.
2. **`auth()`:** Calls `{SUPABASE}/auth/v1/health` with `apikey: SERVICE_KEY`.
3. **`storage()`:** Calls `{SUPABASE}/storage/v1/bucket/marg-private` confirming `public == False`.
4. **`renderer()` & `ocr()`:** Executes `pdftoppm -v` (Poppler) and `tesseract --version` (when `MARG_ENABLE_OCR == '1'`).
5. **`ollama()` & `gemini()`:** Probes `providers.embed('bridge deck width tolerance')` (`768` dimensions) and `providers.format_hint('mapping')`.

### 12.2 Leased Worker SQL Contract (`repository.py` lines 140–178)

```sql
-- Atomic Job Claim (claim_ingestion)
UPDATE marg.ingestion_jobs
SET state = 'running', attempt = attempt + 1, lease_until = now() + interval '45 minutes'
WHERE id = (
    SELECT id FROM marg.ingestion_jobs
    WHERE (state = 'queued' AND available_at <= now()
           OR state = 'running' AND lease_until < now())
      AND attempt < 3
    ORDER BY available_at, id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
RETURNING id, project_id, actor, payload, attempt;
```

- **Heartbeat Renewal (`renew_ingestion`):** Every `60 s`, `worker.py` runs `UPDATE marg.ingestion_jobs SET lease_until = now() + interval '45 minutes' WHERE id=%s AND attempt=%s AND state='running' AND lease_until > now()`.
- **Lease-Guarded Commit (`Repository.change`):** Updates `ingestion_jobs` to `state='completed', lease_until=NULL` inside the same PostgreSQL transaction as `workspaces.state` and `marg.audit`, raising `RuntimeError` if `rowcount != 1`.


---

## 13. Containerized Reverse-Proxy & Worker Topology (`compose.yaml`, `compose.shared.yaml`, `frontend/nginx.conf`)

Both local and shared Docker deployments isolate backend services behind an Nginx reverse proxy (`frontend/nginx.conf`), eliminating cross-origin browser preflight issues while preserving strict upload caps and streaming timeouts:

| Container / Layer | Port & Binding | Key Engineering Directives |
|---|---|---|
| **`frontend` (`nginx:stable-alpine`)** | `${MARG_BIND_ADDRESS:-127.0.0.1}:${MARG_WEB_PORT:-8080}:8080` | `client_max_body_size 25m` (matches `24 MiB` `MAX_BYTES` + multipart boundary overhead); proxies `/api/` and `/health` to `http://backend:8000` with `proxy_read_timeout 300s`; `Cache-Control: immutable` on `/_next/static/`; `no-cache` on `index.html`, `sw.js`, and `manifest.webmanifest`; SPA fallback to `/index.html`. |
| **`backend` (FastAPI `uvicorn`)** | Internal `:8000` | Mounts persistent volume `marg_data:/data` (`MARG_DATA_DIR=/data`); runs `/health` check every `10 s` (`8 s` timeout, `8` retries, `10 s` start period). |
| **`worker` (`compose.shared.yaml` only)** | No exposed port | Reuses `marg-shared-backend:local` image with `command: ["python", "-m", "marg.worker"]`, shares `marg_data:/data` checkpoints, depends on `backend: condition: service_healthy`. |
| **`ollama` (`--profile ollama`, optional)** | Internal `:11434` | Serves `nomic-embed-text` (`768`-d) embeddings solely for `marg.marg_clause_index` without external internet egress. |
