# MARG — Scalability & Sustainability Project Report (NHAI Innovation Hackathon 8.0)

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**Project:** Multi-source Audit & Road Governance (MARG)  
**Criterion:** 03 — Scalability & Sustainability (`20` Marks Weight)  
**Live Presentation Endpoint:** `https://marg.24070579.workers.dev/`  
**Repository Baseline:** Python 3.12+ / FastAPI / PostgreSQL 15+ (PostGIS 3.3.7, pgvector 0.8.2) / Next.js 16.5.0 Static SPA / DuckDB 1.4.3 / Docling 2.156.0 + RapidOCR 3.10.0  

---

## 1. Executive Summary

National Highway Detailed Project Reports (DPRs) submitted to the National Highways Authority of India (NHAI) routinely span **1,500 to 3,000+ pages** across heterogeneous multi-volume PDFs, engineering schedules, General Arrangement Drawings (GADs), Bill of Quantities (BOQ) workbooks, CAD/DXF extracts, and GIS alignment files. Naive AI-wrapper architectures fail to scale on these packages for three structural reasons: (1) sending thousands of pages through commercial Large Language Model (LLM) APIs creates prohibitive per-package token costs, unpredictable rate limits, and external data-sovereignty exposure; (2) loading entire multi-thousand-page PDFs into a single in-memory DOM or ORM object tree triggers Out-Of-Memory (OOM) crashes in container runtimes constrained to 512 MiB–2 GiB RAM; and (3) synchronous HTTP request handlers time out when PDF rendering, table normalization, or Optical Character Recognition (OCR) exceeds 30–60 seconds.

**MARG (Multi-source Audit & Road Governance)** resolves all three bottlenecks through a **CPU-first, checkpointed, lease-governed, and sovereignty-preserving architecture**:

1. **Zero-LLM Core Deterministic Engine:** All 41 engineering rule families (`B01`–`B10`, `G01`–`G07`, `S01`–`S04`, `X01`–`X10`, `C01`–`C06`, `A01`–`A04`), `Decimal`-precision BOQ arithmetic, schedule-to-GAD dimensional reconciliations, and cross-volume structural checks execute locally on standard x86/ARM CPUs using `pypdf`, Poppler `pdftoppm`, and deterministic Python parsers. External generative AI (`GEMINI_MODEL`) is strictly isolated to optional, non-authoritative UI formatting hints (`/api/v1/help/{topic}`) gated behind `MARG_ENABLE_GEMINI=1` (default `0`), while semantic clause search uses self-hosted Ollama 768-dimensional embeddings with automatic PostgreSQL `tsvector` full-text fallback.
2. **Bounded 24-Page Checkpointed Batching & Recursive Bisection (`backend/marg/page_batches.py`):** Any PDF exceeding 120 pages (or triggering the `ITEM_LIMIT = 40,000` evidence ceiling) automatically switches to `extract_batches()`, partitioning the document into **24-page windows**. Each batch is keyed by a deterministic SHA-256 fingerprint of the file bytes, source role, OCR flag, `pypdf` version, external binary availability (`pdftoppm`, `tesseract`), and parser adapter source code, then gzip-compressed and persisted to object storage outside the transactional workspace JSON. On the **1,614-page synthetic NH-999 Master DPR** (`4,183,151` bytes), MARG completed full extraction (including Poppler visual residual scanning) in **`173.446 s` (`0.107 s/page`)** across **`68` batches** with a peak Python `tracemalloc` heap footprint of just **`80.94 MiB`**, validating **`2,897` checks** in **`0.987 s`**. Without Poppler rasterization (`MARG_ENABLE_OCR=0`), native extraction completed in **`95.2 s` (`0.059 s/page`)**.
3. **Distributed Leased Ingestion Worker (`backend/marg/worker.py`, `backend/marg/repository.py`):** Shared-mode uploads return `HTTP 202 Accepted` immediately after staging immutable SHA-256-addressed source blobs in the private `marg-private` Supabase Storage bucket. Background workers claim jobs atomically using PostgreSQL `FOR UPDATE SKIP LOCKED` with a **45-minute lease**, a **60-second heartbeat renewal daemon**, automatic expired-lease reclamation up to **3 attempts** with exponential backoff (`2 ** attempt` seconds), and lease-verified atomic commit (`WHERE id=? AND attempt=? AND state='running' AND lease_until > now()`).
4. **Dual-Runtime Portability & Multi-Environment Sustainability:** A single repository runs seamlessly in **Local Sovereign Mode** (`MARG_MODE=local`, zero external dependencies, SQLite + local filesystem objects) and **Shared Multi-Tenant Cloud Mode** (`MARG_MODE=shared`, PostgreSQL + PostGIS 3.3.7 + pgvector 0.8.2 + Supabase Auth/RLS/Storage/Realtime). Docker Compose (`compose.yaml`, `compose.shared.yaml`), Render (`render.yaml`, `render.shared.yaml`), and Cloudflare Workers static SPA edge hosting (`frontend/wrangler.jsonc`) allow deployment from air-gapped NHAI regional servers up to horizontally scaled cloud clusters.

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

---

## 2. Multi-Thousand-Page Scaling Economics & Compute Sovereignty

### 2.1 Why Naive Cloud-LLM DPR Pipelines Fail at NHAI Scale

To appreciate MARG's architectural economics, consider the operational profile of a typical NHAI Highway Appraisal Division evaluating 250 DPR packages per fiscal year, each averaging 1,500 pages across Stage-1 Feasibility, Stage-2 Preliminary Design, and Stage-3 Final DPR + Compliance Revisions (typically 3–5 major revisions per package, totaling **~1.5 million pages/year**).

If an appraisal platform feeds raw DPR pages to a frontier multimodal LLM API to "summarize and spot discrepancies":
- **Token & Vision Cost Explosion:** At an average density of 650 tokens + 1 high-resolution page image (~1,100 vision tokens) per page, a single 1,600-page package consumes ~2.8 million input tokens per pass. Across 4 revisions with cross-document re-prompting, costs scale linearly with page count and quadratically with cross-volume pairing, easily exceeding thousands of dollars per corridor package without producing deterministic, reproducible arithmetic.
- **Data Sovereignty & Statutory Risk:** Unredacted NHAI DPRs contain sensitive land-acquisition schedules, defense/utility crossing coordinates, structural load designs, and confidential contractor BOQ unit rates. Sending entire PDFs to third-party hosted inference APIs introduces statutory residency and confidentiality risks.
- **Unbounded Memory & Non-Determinism:** LLM context windows cannot enforce `Decimal` exactness across 3,000+ BOQ line items, nor can they guarantee identical outputs across consecutive runs when a single drawing sheet is revised.

MARG inverts this paradigm. Every deterministic extraction, normalization, unit conversion, chainage matching, and cross-document check runs **on CPU with zero per-page API cost**.

### 2.2 Comparative Scaling Economics (MARG vs. Cloud-LLM Pipelines)

| Scaling Dimension | Naive Cloud-LLM DPR Pipeline | MARG CPU-First Architecture | Verified Evidence / Grounding |
| :--- | :--- | :--- | :--- |
| **Per-Page Core Audit Marginal Cost** | High (vision + text tokens per page on every revision) | **$0.00 external API cost** (CPU extraction & `Decimal` checks) | `backend/marg/extraction.py`, `validation.py`; `MARG_ENABLE_GEMINI=0` default |
| **1,614-Page Extraction Speed (Native)** | Throttled by API RPM/TPM quotas (typically 15–45 min) | **`95.2 s`** (`0.059 s/page`) native; **`173.446 s`** (`0.107 s/page`) with Poppler residuals | `test/Synthetic_DPR_NH999_Master.pdf` (1,614 pages, `4,183,151` B) |
| **1,614-Page Validation Speed** | Re-prompts across entire context on every rule update | **`0.987 s`** for `2,897` deterministic checks (`16` observations) | `docs/audit/11_PERFORMANCE_BENCHMARKS.md` |
| **Peak Memory Footprint (1,614 Pages)** | Multi-GiB DOM/embedding buffers per worker | **`80.94 MiB`** Python `tracemalloc` peak heap; **`99.8 MiB`** sampled process RSS | `backend/marg/page_batches.py` (24-page bounded batches) |
| **Revision Re-Check Cost** | Re-evaluates all pages unless custom RAG caching built | **`0.173 s`** for 1-page corrected drawing; unchanged sources reuse SHA-256 & checkpoints | `test_officer_pdf_review_acceptance` (`1/5` checks changed) |
| **Air-Gapped / Sovereign Deployment** | Impossible without external cloud API access | **100% functional** in `MARG_MODE=local` + optional local Ollama | `compose.yaml` (`MARG_MODE: local`), `providers.py` |
| **External AI Dependency** | Mandatory for core operation | **Strictly optional** (isolated to `/api/v1/help/{topic}` & Ollama embeddings) | `backend/marg/providers.py` lines 10–62 |

### 2.3 Worked Cost & Compute Capacity Calculation at NHAI Portfolio Scale

Using the verified NH-999 benchmark (`173.446 s` full extract + `0.987 s` validate = **`174.433 s`** total wall-clock time on a single CPU thread for **1,614 pages**, and **`80.94 MiB`** peak Python heap):

1. **Single-Worker Daily Throughput (Full Extract with Poppler Residual Scan):**
   $$\text{Packages/Day/Worker} = \frac{86,400\text{ s/day}}{174.433\text{ s/package}} \approx 495.3\text{ packages/day}$$
   $$\text{Pages/Day/Worker} = 495.3 \times 1,614 \approx 799,440\text{ pages/day}$$
2. **Native-Only Throughput (`MARG_ENABLE_OCR=0`, no Poppler rasterization at `95.2 s` + `0.987 s` = `96.187 s`):**
   $$\text{Packages/Day/Worker} = \frac{86,400}{96.187} \approx 898.2\text{ packages/day} \quad (\approx 1.45\text{ million pages/day})$$
3. **Memory Concurrency Packing:** Because Python heap peak during 24-page batch processing is **`80.94 MiB`** (and sampled process RSS on officer acceptance runs is **`99.8 MiB`**), a single **2 GiB RAM** worker container can comfortably host **4–8 concurrent worker processes** (leaving >1.2 GiB headroom for OS, `pypdf` byte streams up to the 24 MiB upload cap, and optional Poppler subprocesses), scaling horizontal throughput linearly by adding `worker` replicas against the PostgreSQL `FOR UPDATE SKIP LOCKED` queue.
4. **Storage Footprint per 1,614-Page Package:**
   - Raw PDF source: `4,183,151` bytes (`~3.99 MiB`) stored once under `{project_id}/sources/{sha256}`.
   - `68` gzipped batch evidence packets (`{identity}/extraction/{sha256}.gz`): stored in `marg-private` object storage rather than inside `marg.workspaces.state`.
   - Revision deduplication: When a single revised drawing (e.g., 1-page GAD PDF) is uploaded via `supersedes`, all unchanged volumes retain their existing immutable `source_id` and SHA-256 checkpoint blobs without re-ingestion.

### 2.4 Data Sovereignty & Optional AI Boundary

NHAI infrastructure requires strict guarantees that sensitive engineering records never leak to unapproved external endpoints. MARG enforces compute sovereignty through configuration invariants in `backend/marg/config.py` and `backend/marg/providers.py`:

- **Core Extraction & Validation Path:** Never invokes `providers.format_hint()` or `providers.embed()`. Even if `GEMINI_API_KEY`, `OLLAMA_URL`, and the internet are completely absent, 100% of PDF parsing, BOQ arithmetic, schedule-to-GAD matching, crossing appraisals, and audit exports succeed identically.
- **Local Sovereignty Mode (`MARG_MODE=local`):** Persists all workspace snapshots and audit logs in `.marg/workspace.sqlite3` and all source/batch/photo blobs under `.marg/objects/` and `.marg/checkpoints/`. Zero external network sockets are opened.
- **Self-Hosted Semantic Search (`Ollama`):** `OLLAMA_URL` and `OLLAMA_EMBED_MODEL` connect to an internal container or private VPC endpoint (such as `MARG_CONTAINER_OLLAMA_URL` in `compose.shared.yaml`) returning strictly validated 768-dimensional finite float vectors.

---

## 3. Checkpointed 24-Page Batching & Recursive Bisection (`page_batches.py`)

Scaling PDF extraction from 10-page test fixtures to **1,614-page NH-999** and **1,608-page NH-48E** multi-volume DPRs without exhausting container memory or repeating work after transient failures requires bounded-window processing with content-addressed checkpoints.

![MARG Scalability Batching and Distributed Worker Architecture](../assets/diagrams/arch_05_scalability_batch_worker.png)

### 3.1 Trigger Thresholds & Architectural Separation

In `backend/marg/extraction.py` (`extract_pdf()`), two deterministic triggers hand execution off to `extract_batches()` in `backend/marg/page_batches.py`:
1. **Upfront Page-Count Trigger (Line 225):** Whenever `last is None and len(pdf.pages) > 120`, `extract_pdf()` immediately delegates to `extract_batches(source, data, pdf, extract_pdf)`.
2. **Dynamic Evidence-Density Trigger (Lines 336–370):** Even for PDFs with `<= 120` pages (e.g., dense 50-page BOQ schedules or CAD vector sheets), `extract_pdf()` tracks `len(blocks) >= ITEM_LIMIT` (`40,000` blocks). Upon hitting `ITEM_LIMIT`, it rolls back the overflowing page's partial blocks/records, flags `coverage['overflow'] = n`, clears the monolithic buffers, and delegates to `extract_batches()`.

Critically, `page_batches.py` enforces **architectural separation between summary blocks and bulk evidence**:
- Transactional workspace state (`marg.workspaces.state`) receives only normalized facts, structured records, coverage telemetry, and lightweight batch pointers (`{first, last, key, inspected, blocks}`).
- Full per-batch JSON evidence packets (including granular bounding boxes, table cell coordinates, and raw aligned spans) are gzip-compressed (`mtime=0` for deterministic hashing) and written to object storage (`put_blob(blobkey, blob, 'application/gzip')`) under `{identity}/extraction/{sha256(blob)}.gz`, retrievable on demand via `GET /api/v1/projects/{project_id}/sources/{source_id}/batches/{first}`.

### 3.2 Content-Addressed Checkpoint Keying & Deterministic Re-Keying

Before processing any 24-page window, `extract_batches()` constructs an immutable cache directory key from a tuple of **every artifact and runtime parameter that can influence parser output** (`page_batches.py` lines 20–26):

```python
versions = [metadata.version('pypdf')]
digest = sha256(data).hexdigest()
adapters = ('page_batches.py', 'extraction.py', 'cost_register.py',
            'curve_register.py', 'pdf_layout.py', 'dimensions.py', 'validation.py')
signature = sha256(b''.join(Path(__file__).with_name(name).read_bytes() for name in adapters)).hexdigest()
options = [digest, source['role'], os.getenv('MARG_ENABLE_OCR', '0'), versions,
           shutil.which('pdftoppm'), shutil.which('tesseract'), signature]
cache = config.ROOT / 'checkpoints' / sha256(json.dumps([identity, options]).encode()).hexdigest()
```

This design delivers three production guarantees:
1. **Automatic Cache Invalidation on Code or Binary Upgrades:** Modifying any line in the 7 parser modules (`adapters`), toggling `MARG_ENABLE_OCR`, upgrading `pypdf`, or installing `pdftoppm`/`tesseract` alters `signature` or `options`, preventing stale checkpoint reuse.
2. **Crash-Safe Atomic Writes & Retry Guards:** Each batch file `{first}-{last}-{stamp}.json.gz` (where `stamp` incorporates the `continuation_header` hash for multi-page split tables) is written to a temporary UUID file and atomically promoted via `tmp.replace(path)` **only** when `not packet['coverage'].get('overflow')` and no block contains transient failure fields (`{'OCR unavailable', 'OCR crop unavailable', 'page extraction error', 'render unavailable'}`). If a worker crashes at page 1,100 of a 1,614-page DPR, batches 1–45 load instantaneously from gzip checkpoints upon retry.
3. **Cross-Upload Deduplication with Instance Isolation (`uuid5`):** Two different uploads of identical PDF bytes share immutable batch evidence blobs while generating distinct per-source block IDs via `str(uuid5(NAMESPACE_URL, source['id'] + '/' + value))`.

### 3.3 Recursive Bisection on Dense Pages

If a 24-page window `[first, last]` still exceeds `ITEM_LIMIT = 40,000` (for example, a densely hatched CAD vector drawing or an ultra-dense 24-page BOQ spreadsheet), `process(first, last)` executes binary recursive bisection (`page_batches.py` lines 45–49):

```python
if packet['coverage'].get('overflow') and first < last:
    mid = (first + last) // 2
    process(first, mid)
    process(mid + 1, last)
    return
```

A 24-page batch bisects cleanly down to `[24 -> 12 -> 6 -> 3 -> 2 -> 1]` single-page granularity if required, ensuring a single pathological page never crashes the batch pipeline or discards neighboring pages' extracted facts. Furthermore, non-record verbose blocks (`'text'`, `'unmapped columns'`, `'unassigned visual region'`) are coalesced per page locator before insertion into `source['blocks']`, preventing workspace JSON bloat while preserving full uncoalesced detail in the gzipped batch blob.

### 3.4 Benchmark Proof: NH-999 (1,614 Pages) & NH-48E (1,608 Pages)

![NH-999 1,614-Page Pipeline Throughput and Memory Profile](../assets/charts/02_nh999_pipeline_throughput.png)

| Benchmark Corpus | Pages & Size | Batch Topology | Runtime & Throughput | Peak Heap / Output Metrics |
| :--- | :--- | :--- | :--- | :--- |
| **`test/Synthetic_DPR_NH999_Master.pdf`** (Full Extract + Poppler residuals) | `1,614` pages (`4,183,151` B) | `68` batches × `24` pages (`67×24 + 1×6`) | **`173.446 s`** extract (`0.107 s/p`), **`0.987 s`** validate | **`80.94 MiB`** `tracemalloc` peak; `27,874` blocks/facts, `3,305` records, `90` assets, `2,897` checks, `16` observations |
| **`test/Synthetic_DPR_NH999_Master.pdf`** (Native structure, `MARG_ENABLE_OCR=0`) | `1,614` pages (`4,183,151` B) | `68` batches × `24` pages | **`95.2 s`** extract (`0.059 s/p`) | `1,691` structured records, `32,370` flagged regions, `3,228` review items; `RW-502` detected `-361 INR/cum` variance (`8,659` vs `9,020` on pages 955 vs 1147); `X04` compared `41` schedule vs `41` plan curves (`123` checks: `118` pass, `5` diff) |
| **`Sample_DPR_NH48E_Master.pdf`** (`06_evaluator_testing_kit`, `seed=20261206`) | `1,608` pages across 7 volumes (`Vol I` 70p, `Vol II` 200p, `Vol III` 166p, `Vol IV` 508p, `Vol V` 237p, `Vol VI` 319p, `Vol VII` 108p) | `67` batches × `24` pages | Evaluator regression suite | `0` sparse/one-liner pages (`<120` body chars = `0`), **`103` seeded defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory; `0` unmatched locations) |

---

## 4. Distributed Leased Worker Architecture (`worker.py` & `repository.py`)

In `MARG_MODE=shared`, multi-user web concurrency cannot block FastAPI HTTP workers on multi-minute DPR extractions. MARG decouples HTTP upload acceptance from background extraction using a PostgreSQL-backed transactional job queue (`marg.ingestion_jobs`) without requiring Redis, RabbitMQ, or Celery infrastructure.

### 4.1 Asynchronous Upload-to-Worker Lifecycle

1. **Pre-Flight Validation & Blob Staging (`POST /api/v1/projects/{project_id}/uploads`):**
   - Authorizes caller against `EDITOR | {'uploader'}` roles (`owner`, `officer`, `uploader`).
   - Enforces `1–20` files per upload (or exactly `1` replacement file when `supersedes` is set) and a cumulative **`24 MiB` (`25,165,824` bytes)** payload budget (`HTTP 413` on overflow).
   - Streams each uploaded file into `marg-private` object storage under `{project_id}/sources/{sha256}`, inserts a `'queued'` row into `marg.ingestion_jobs`, wakes any in-process worker thread (`MARG_INPROCESS_WORKER=1`), and immediately returns **`HTTP 202 Accepted`** with `{"job_id": ..., "state": "queued"}`.
2. **Atomic Lock-Free Claim (`Repository.claim_ingestion()`):**
   - External dedicated worker containers (`python -m marg.worker` in `compose.shared.yaml`) or free-tier in-process threads poll every `2 s` when idle (`5 s` on transient queue unavailability).
   - First, any job whose lease expired 3 times (`state='running' AND lease_until < now() AND attempt >= 3`) is permanently transitioned to `'failed'` with `{'detail': 'Worker lease expired three times.'}`.
   - Next, a single atomic `UPDATE ... WHERE id = (SELECT id FROM ingestion_jobs ... FOR UPDATE SKIP LOCKED)` claims the oldest eligible `'queued'` job (`available_at <= now()`) or expired `'running'` job (`lease_until < now()`), increments `attempt = attempt + 1`, and grants a **45-minute lease** (`lease_until = now() + interval '45 minutes'`).
   - Because `FOR UPDATE SKIP LOCKED` skips locked rows at the PostgreSQL row-lock level, $N$ horizontal worker containers scale cleanly with **zero duplicate job execution**.
3. **60-Second Heartbeat Daemon & Fencing Check (`worker.py` lines 19–37):**
   - While `process(job)` runs `extract()` across staged sources, a background daemon thread invokes `repo.renew_ingestion(job)` every **60 seconds**, extending `lease_until` by another 45 minutes **only if** `id`, `attempt`, `state='running'`, and `lease_until > now()` still match.
   - If lease renewal returns `False` (e.g., network partition caused lease expiry and another worker reclaimed the job at `attempt + 1`), the daemon sets `stop.set()` and `process()` aborts before the next source with `RuntimeError('Ingestion lease expired')`, preventing split-brain commits.
4. **Fenced Atomic Commit (`Repository.change(..., job=job)`):**
   - Upon completion, `commit_upload()` opens a PostgreSQL transaction acquiring `SELECT state FROM workspaces WHERE id=? FOR UPDATE`.
   - Before updating `marg.workspaces.state`, `Repository.change()` executes:
     ```sql
     UPDATE ingestion_jobs SET state='completed', result=?, lease_until=NULL
     WHERE id=? AND attempt=? AND state='running' AND lease_until > now()
     ```
     If `cursor.rowcount != 1`, the transaction raises `RuntimeError('Ingestion lease no longer belongs to the worker')` and rolls back cleanly.
   - Otherwise, workspace state, `marg.audit` append-only event (`revision.changed`), and `public.marg_events` Realtime notification commit in the **exact same ACID transaction**.

### 4.2 Failure & Exponential Backoff Semantics

| Failure Scenario | Handler Path | Retry Policy | Observable Outcome |
| :--- | :--- | :--- | :--- |
| Deterministic client error (`HTTPException`, e.g., encrypted PDF or invalid replacement) | `repo.fail_ingestion(job, str(error.detail), False)` | No retry (`state='failed'`) | Immediate error detail surfaced to polling UI (`GET /jobs/{job_id}`) |
| Transient crash / OOM / container restart (`Exception`) | `repo.fail_ingestion(job, ..., True)` or lease timeout | Retries while `attempt < 3`; `available_at = now() + (2 ** attempt) seconds` (2s, 4s) | Reclaimed automatically after backoff or 45-min lease expiry |
| Repeated poison-pill failure (`attempt >= 3`) | `claim_ingestion()` / `fail_ingestion()` | Permanent `'failed'` state | Prevents infinite worker crash loops; audit & workspace remain uncorrupted |

---

## 5. Complete PostgreSQL / PostGIS / pgvector Schema & RLS Trust Boundaries

MARG's relational and spatial persistence layer (`supabase/migrations/202612020001_marg.sql`) implements a strict **two-schema trust boundary** separating privileged backend state (`marg` schema) from client-subscribable Realtime projections (`public` schema).

![MARG Database ERD and Multi-Tenant RLS Security Architecture](../assets/diagrams/arch_06_database_erd_security.png)

### 5.1 Two-Schema Isolation & Privilege Matrix

At migration time, MARG executes `REVOKE ALL ON SCHEMA marg FROM public, anon, authenticated`. Direct PostgREST/Supabase client queries using the public `anon` key or a user's `authenticated` JWT cannot resolve or inspect *any* table inside `marg.*`. Only the backend API and leased workers—connecting via `MARG_DATABASE_URL` (`SET LOCAL search_path TO marg, pg_catalog`)—hold privileges on `marg.*`.

| Table | Schema | Purpose & Key Columns | Extensions / Indexes | Access Control / Trigger |
| :--- | :--- | :--- | :--- | :--- |
| `workspaces` | `marg` | Canonical project state JSON (`id` PK, `state` text with `CHECK ((state::jsonb->>'id') = id)`) | Primary key B-tree on `id` | Revoked from `anon`/`authenticated`; row-locked `FOR UPDATE` on writes |
| `audit` | `marg` | Immutable compliance ledger (`seq` identity PK, `project_id` FK, `payload` JSON) | `audit_project_seq (project_id, seq desc)` | **`audit_append_only` trigger** (`BEFORE UPDATE OR DELETE OR TRUNCATE`) raises `'Audit events are append-only'` |
| `ingestion_jobs` | `marg` | Distributed leased work queue (`id` PK, `project_id` FK, `actor`, `payload`, `state`, `attempt`, `available_at`, `lease_until`, `result`) | `ingestion_job_claim (state, available_at, lease_until)` | `CHECK (state IN ('queued','running','completed','failed'))`; `FOR UPDATE SKIP LOCKED` |
| `marg_locations` | `marg` | Geotagged field inspection task targets (`(project_id, task_id)` PK, `point extensions.geography(Point, 4326)`) | **`marg_locations_geo` GiST spatial index** | Exact spheroidal `ST_Distance` geofence checks (meters) |
| `marg_clause_index` | `marg` | Hybrid IRC/MoRTH clause search index (`(project_id, id)` PK, `content`, generated `fts tsvector`, `embedding extensions.vector(768)`) | **`marg_clause_fts` GIN index** + `pgvector 0.8.2` cosine `<=>` | Hybrid vector-first + FTS fallback query in `Repository.clauses()` |
| `marg_members` | `public` | Project membership projection (`(project_id, user_id)` PK referencing `auth.users(id) ON DELETE CASCADE`) | `marg_members_user (user_id)` | **RLS Enabled:** `SELECT` only for `authenticated` where `user_id = (select auth.uid())` |
| `marg_events` | `public` | Realtime event bus (`seq` identity PK, `project_id` FK, `revision >= 0`, `event_type`, `created_at`) | `marg_events_project (project_id, seq)` | **RLS Enabled:** `SELECT` only if `EXISTS` membership in `public.marg_members`; published to `supabase_realtime` |

### 5.2 Private Binary Object Store (`marg-private`)

All raw DPR uploads, gzipped 24-page extraction batch packets, custom project banners, and geotagged field photos reside in Supabase Storage bucket **`marg-private`** (`public = false`, `file_size_limit = 25,165,824` bytes / 24 MiB). Clients never receive direct signed URLs that bypass role scoping; instead, FastAPI authorizes every binary download (`GET /sources/{source_id}/original`, `GET /sources/{source_id}/batches/{first}`, `GET /field-evidence/{photo_id}/image`) against project RBAC before streaming bytes using the backend `SUPABASE_SERVICE_ROLE_KEY`. Specifically, `field`-role users can fetch their own uploaded field photos (`200 OK`) while receiving `403 Forbidden` on project DPR originals and cross-project reads (`404 Not Found`).

### 5.3 Live Verification Evidence (`docs/audit/04_DATABASE_AUDIT.md`)

All security invariants were verified directly against live PostgreSQL + Supabase Auth/Storage/Realtime (`test_shared_live.py` and `check_services.py`):
- `rowsecurity = true` verified on all 7 tables; `anon` holds **0** privileges; `authenticated` holds **SELECT only** on `public.marg_members` and `public.marg_events`.
- Cross-tenant API probe (User `u2` accessing User `u1`'s project) returned **`404`**; direct PostgREST query with `u2`'s JWT on `public.marg_events?project_id=eq.{p1_id}` returned **`[]`**; unauthenticated `anon` query on `public.marg_members` returned **`401/403`**.
- PostGIS `ST_Distance` verified exact metric geofence computation (`0.0 m` -> `within`).

---

## 6. Ephemeral DuckDB Analytics & Decoupled AI Isolation

### 6.1 Ephemeral In-Memory DuckDB OLAP (`GET /api/v1/projects/{project_id}/analytics`)

To support rapid revision-level analytical aggregations without maintaining a separate analytical warehouse or mutating transactional tables, `backend/marg/api.py` (lines 929–945) embeds **DuckDB 1.4.3** in ephemeral in-memory mode:
- On each request, `with duckdb.connect() as db:` creates an isolated transient in-memory database, materializes a `results (outcome VARCHAR)` table from the project's current `checks` array, executes `SELECT outcome, count(*) FROM results GROUP BY outcome ORDER BY outcome`, and closes the connection immediately upon returning `{'revision': project['revision'], 'engine': 'duckdb', 'counts': counts, 'total': len(checks)}`.
- **Zero-Dependency Graceful Degradation:** If the `duckdb` wheel is unavailable in a minimal edge build, an `except ImportError` block computes the identical deterministic dictionary in pure Python (`'engine': 'python'`), guaranteeing zero service interruption.

### 6.2 Decoupled Ollama & Gemini Isolation (`backend/marg/providers.py`)

MARG strictly decouples optional AI enrichments from deterministic audit pipelines:

1. **Ollama 768-Dimensional Clause Embeddings (`providers.embed(text)`):**
   - Active only when both `OLLAMA_URL` and `OLLAMA_EMBED_MODEL` are configured.
   - Posts to `{base}/api/embed` with `truncate: True` and a 30-second timeout, enforcing **strict structural validation**: the response vector must contain **exact length 768** and all elements must be finite `int`/`float` scalars (`-sys.float_info.max <= v <= sys.float_info.max`).
   - **Hybrid Fallback Guarantee (`Repository.clauses()`):** If Ollama is offline when a clause is registered (`embedding IS NULL`), or if vector cosine similarity (`OPERATOR(extensions.<=>)`) returns fewer than 25 matches, `Repository.clauses()` seamlessly fills the remaining slots up to 25 results in a single database connection using PostgreSQL `tsvector` (`plainto_tsquery('simple', ?)` ranked by `ts_rank`).
2. **Gemini Non-Engineering Help Hints (`providers.format_hint(question)`):**
   - Guarded by triple opt-in (`GEMINI_API_KEY`, `GEMINI_MODEL`, **and** `MARG_ENABLE_GEMINI == '1'`).
   - Whitelists **only two fixed prompt keys** (`'mapping'` for CSV column formatting, `'proof'` for reading a source locator/trace), explicitly instructing the model *"Do not give engineering advice"* in under 100 words.
   - Protects external quotas with an in-memory **300-second TTL cache** (`_HELP_CACHE`) and bounded **3-attempt exponential backoff** (`0.5 * (2 ** attempt)` s) on HTTP `429`/`503`. No DPR content, BOQ values, or project identifiers are ever transmitted to Gemini.

---

## 7. Multi-Environment Deployment Blueprints & Operational Governance

MARG's packaging supports four distinct deployment tiers from air-gapped single-workstation installations to geo-distributed cloud clusters, using the exact same backend and frontend codebase.

### 7.1 Environment Topology Matrix

| Deployment Profile | Manifest / Config | Compute & Process Model | Persistence & Auth | Target Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **1. Sovereign Local Docker** | `compose.yaml` | `frontend` (Nginx Alpine `:8080`) + `backend` (FastAPI `:8000`, `MARG_MODE=local`, `MARG_ENABLE_OCR=1`) | Docker volume `marg_data:/data` (SQLite + local blobs/checkpoints) | Air-gapped NHAI Regional Offices (ROs) & PIUs; zero cloud egress |
| **2. Shared Production Docker** | `compose.shared.yaml` | `frontend` + `backend` (`MARG_MODE=shared`) + horizontally scalable `worker` (`python -m marg.worker`) | External PostgreSQL (PostGIS + pgvector) + Supabase Auth/Storage/Realtime + optional private `OLLAMA_URL` | Enterprise NHAI HQ multi-RO collaboration & high-volume ingestion |
| **3. Cloud Free-Tier Hybrid** | `render.shared.yaml` + `frontend/wrangler.jsonc` | Cloudflare Workers static SPA edge (`marg.24070579.workers.dev`) + Render Python web service (`MARG_INPROCESS_WORKER=1`) | Managed Supabase PostgreSQL/Storage/Auth | Hackathon evaluation, stakeholder pilot demos, zero fixed monthly cost |
| **4. Presentation Isolated Mode** | `render.yaml` | Single Docker container on Render (`MARG_MODE=local`, `MARG_DISABLE_AUTH=1`, `MARG_DATA_DIR=/data/presentation`) | Ephemeral container `/data/presentation` seeded with synthetic Western Bypass demo | Public interactive showcase without modifying shared production tenant data |

### 7.2 Container Security & Supply-Chain Hardening

- **Non-Root Execution (`backend/Dockerfile`):** Creates dedicated system group/user `marg` (`UID/GID 10001`), pre-provisions `/data` and `/data/cache` (`XDG_CACHE_HOME=/data/cache`), installs `poppler-utils` and `tesseract-ocr-eng`, and drops root privileges (`USER marg`) before launching `uvicorn`.
- **Static Edge Bundle (`frontend/Dockerfile`, `frontend/wrangler.jsonc`):** Multi-stage build compiles Next.js `16.5.0` static export (`34` chunks totaling `4,750,716` bytes / `~4.53 MiB`) in `874 ms` (`TypeScript` in `3.5 s`, static export in `174 ms`) with **`0` production npm audit vulnerabilities** and **zero server-side secrets** in the client bundle, served via either Nginx Alpine (`:8080`) or Cloudflare Workers SPA asset routing (`"not_found_handling": "single-page-application"`).

### 7.3 Role-Based Access Control (RBAC) & Tenant Isolation Matrix

Scalable multi-regional NHAI deployment requires strict separation of duties across project administrators, appraisal officers, DPR consultants, domain experts, field engineers, and statutory auditors. `backend/marg/api.py` enforces role authorization (`authorize(project, user, allowed)`) on every endpoint, returning `HTTP 404` when a caller is not a member of the project (preventing tenant enumeration) and `HTTP 403` when a member's assigned role lacks permission for the requested operation.

| Role | Scope & Operational Mandate | Permitted Write Operations | Restricted / Denied Operations |
| :--- | :--- | :--- | :--- |
| **`owner`** | Project Administrator / Chief Engineer | Project creation, member role assignment (`POST /members`), source uploads, rule drafting & activation, clause registration, observation adjudication, crossing registration, field task assignment | Cannot reassign own `'owner'` role (`HTTP 409`); cannot mutate `marg.audit` (`audit_append_only` trigger) |
| **`officer`** | NHAI Appraisal Officer | Source uploads & revisions (`supersedes`), evidence region review, observation decisions (`confirmed`, `rejected`, `clarification_requested`, `resolved`), crossing review, field task assignment, field photo review | Cannot assign/modify project members (`HTTP 403`) |
| **`expert`** | Domain / Standards Specialist | Clause library registration (`POST /clauses`), rule drafting (`POST /rules`), rule activation (`POST /rules/{id}/approve`) | Cannot manage members or delete audit events |
| **`uploader`** | DPR Consultant / Submission Team | Upload initial packages & replacement revisions (`POST /uploads`), poll job status | Cannot adjudicate observations, approve rules, or assign field tasks |
| **`committee`** | Appraisal Review Committee | Read-only portfolio, observations, facts, crossings, and exports (`facts-r{n}.csv`, `review-r{n}.json`) | Read-only (`READ` scope); cannot mutate state |
| **`auditor`** | Statutory / CAG Auditor | All `READ` endpoints plus immutable `GET /events` (`marg.audit` history) | Strictly read-only across all engineering & administrative mutations |
| **`field`** | Site Inspection Engineer | Read assigned field tasks; upload geotagged inspection photos (`POST /field-tasks/{task_id}/evidence`) | **Isolated to `field` view**: denied access (`HTTP 403`) to crossings, observations, and original DPR PDF downloads in `marg-private` |

### 7.4 Multi-Year Storage & Bandwidth Projection Model

To validate storage sustainability across a 5-year NHAI highway governance lifecycle, we compute steady-state storage and egress growth using verified NH-999 empirical telemetry (`1,614` pages = `4,183,151` B PDF, `68` gzipped batch packets):

1. **Per-Package Baseline Storage (Revision 1):**
   - Original DPR PDF volumes (average 4 volumes / ~1,600 pages): $\approx 4.2\text{ MiB}$ native (or $\approx 32\text{ MiB}$ if mixed with high-resolution scanned annexures across multiple upload batches).
   - `68` gzipped `page_batches` evidence packets (`~18–45 KiB` each compressed): $\approx 2.1\text{ MiB}$ total in `marg-private`.
   - `marg.workspaces.state` JSON (summary facts, normalized records, `2,897` checks, `16` observations): $\approx 1.4\text{ MiB}$.
   - Field inspection photos (average 40 site captures/package at `~350 KiB` compressed JPEG): $\approx 14.0\text{ MiB}$.
   - **Total Initial Package Footprint:** $\approx 21.7\text{ MiB}$ (native) to $\approx 49.5\text{ MiB}$ (mixed).
2. **Incremental Revision Growth (Revisions 2–5 via `supersedes`):**
   - Because `commit_upload()` and `page_batches.py` address blobs by SHA-256 and retain unchanged active sources, revising a single 12-page GAD or BOQ sheet adds only $\approx 0.6\text{ MiB}$ of new source/batch blobs and $\approx 80\text{ KiB}$ of delta audit events—a **>96% storage reduction** compared to duplicating the entire 1,600-page package on every submission cycle.
3. **5-Year NHAI National Portfolio Projection (1,250 DPR Packages × 4 Revisions):**
   - Total object storage (`marg-private`): $1,250 \times (21.7 + 3 \times 0.6)\text{ MiB} \approx 29.4\text{ GiB}$ (native-heavy) or $\approx 64.1\text{ GiB}$ (with field photos & mixed scans).
   - Total PostgreSQL relational footprint (`workspaces`, `audit`, `ingestion_jobs`, `marg_locations`, `marg_clause_index`, `marg_events`): $\approx 3.8\text{ GiB}$ including GiST, GIN, and 768-dimensional `pgvector` HNSW/flat indexes.
   - **Operational Conclusion:** An entire 5-year national highway appraisal archive fits comfortably within a single 100 GiB enterprise PostgreSQL + object storage allocation, costing orders of magnitude less than SaaS document-AI per-page pipelines.

---

## 8. Incremental Revision Lineage, Governance UI & Export Sustainability

Long-term sustainability in highway governance depends not on initial ingestion speed alone, but on how efficiently the platform handles **revisions, rule evolution, and archival exports** across a 3–5 year DPR-to-construction lifecycle.

![MARG Overview Dashboard](../assets/screenshots/02-overview-dashboard.png)

### 8.1 Content-Addressed Revision Deduplication (`backend/marg/api.py`, `validation.py`)

When a consultant uploads a revised GAD or BOQ sheet via `supersedes`, MARG does not discard history or re-parse unaffected volumes:
1. Unchanged active sources retain their immutable `source_id` and SHA-256 hash; duplicate uploads of an identical `(name, role, sha256)` tuple are skipped automatically (`commit_upload()` lines 465–471).
2. Deterministic `check_results` deduplication computes a canonical fingerprint for every validation check, marking only newly introduced or outcome-changed checks (`changed_checks`) per revision (`Revision 1` -> `Revision 2` tracked cleanly in `GET /projects/{id}/revisions/{number}`).
3. Verified in `test_officer_pdf_review_acceptance`: re-uploading a 1-page corrected drawing completed in **`0.173 s`** (vs `0.509 s` initial), updating only **`1/5` checks** while reusing unchanged snapshots.

![Revision Lineage and Changed-Check Comparison](../assets/screenshots/10-revisions-lineage.png)

### 8.2 Governed Rule Registry & Clause Library

Sustainability requires engineering thresholds to evolve without rewriting application binaries. The **Standards & Rules** module (`frontend/src/modules.tsx`) enforces dual-control governance:
- Only `owner` and `expert` roles can register clauses or draft rules (`compare`, `product`, `minimum`).
- Newly drafted technical `minimum` rules remain in `draft` state (or gated at `409 Conflict`) until explicitly activated with a written `reason` (`minLength=6`), triggering a deterministic validation re-run and an immutable `rule.activated` audit record.

![Standards, Rules, and Hybrid Clause Registry](../assets/screenshots/12-rules-and-standards.png)

### 8.3 Archival Exports & CSV Formula-Injection Protection

Every revision can be exported in machine-readable, archival formats via `GET /api/v1/projects/{project_id}/exports/{kind}`:
- **Facts Register (`facts-r{revision}.csv`):** UTF-8-SIG encoded CSV stream containing every normalized claim, unit, asset link, source ID, and locator. Every cell passes through `csv_safe()`, which prefixes leading `=`, `+`, `-`, or `@` characters with a single quote (`'`) to neutralize Excel/LibreOffice CSV formula-injection payloads (e.g., `=CMD()` -> `'=CMD()`).
- **Review Pack (`review-r{revision}.json`):** Complete self-contained JSON bundle filtering by `severity`, `state`, and `asset`, embedding project metadata, source inventory, filtered observations, officer decisions, and all deterministic `checks`.

![Paginated Data Explorer and Provenance Filter](../assets/screenshots/13-data-explorer.png)

---

## 9. Scalability Verification Matrix, Known Bottlenecks & Sustainability Roadmap

### 9.1 Verified Scalability & Reliability Benchmarks

| Verification Suite / Benchmark | Scope & Environment | Verified Result | Source Reference |
| :--- | :--- | :--- | :--- |
| **Backend Automated Test Suite (`pytest`)** | `test_workflow.py` (39) + `test_providers.py` (8) | **47 / 47 passed** in `45.80 s` | `docs/audit/` & `15_REGRESSION_TEST_REPORT.md` |
| **Live Shared Supabase Infrastructure** | Auth, RLS (7 tables), Storage (`marg-private`), PostGIS `3.3.7`, pgvector `0.8.2`, Realtime, Leased Worker + expired-lease reclaim, Ollama, Gemini, Poppler, Docling `2.156.0` + RapidOCR `3.10.0`, DuckDB `1.4.3` | **ALL PASSED** | `test_shared_live.py`, `check_services.py` |
| **NH-999 Master DPR (1,614 Pages)** | Full extract + Poppler residuals & validation | `173.446 s` extract, `0.987 s` validate, `80.94 MiB` peak heap, `68` batches | `docs/audit/11_PERFORMANCE_BENCHMARKS.md` |
| **NH-48E 7-Volume DPR (1,608 Pages)** | Rebuilt synthetic DPR (`seed=20261206`) | `0` sparse pages, `103` seeded defects (`0` unmatched locations) | `Sample_DPR_NH48E_Master.pdf` |
| **Parsing Precision/Recall (`evaluate_parsing.py`)** | Native PDFs (`sample_gad`, `schedule`, `drawing`, `corrected-drawing`) + Mixed/Scanned (`OCR=1`) | **100% precision & recall** on native fixtures (`0.120–0.251 s`); **0 unflagged misses** on mixed/scanned (`abstained` cleanly) | `fixtures/officer-review/labels.json` |

### 9.2 Honest Bottleneck Register & Mitigation Status

A rigorous engineering dossier documents remaining scaling boundaries transparently:

| Bottleneck ID | Technical Constraint Observed | Current Mitigation in Production | Target Remediation Roadmap |
| :--- | :--- | :--- | :--- |
| **SCAL-01** | `marg.workspaces.state` stores the active project state as a single serialized JSON column; very large projects (>50k facts) incur higher JSON serialization overhead on write transactions. | Offloaded bulk per-page evidence and bounding-box geometry into gzipped `page_batches` in `marg-private` object storage; `?summary=true` trims overview payloads. | **Phase 2:** Normalize `facts`, `checks`, and `observations` into partitioned relational PostgreSQL tables with incremental delta writes. |
| **SCAL-02** | `actor()` performs a synchronous `httpx.get` to `/auth/v1/user` (8 s timeout) per authenticated API request in `shared` mode. | Keeps zero stale revoked-token state and satisfies strict session revocation. | **Phase 2:** Local JWKS / Supabase JWT symmetric/asymmetric signature verification with a 30-second revocation cache, eliminating 1 network RTT per API call. |
| **SCAL-03** | `MARG_MAX_BYTES` (`24 MiB`) single-upload cap matches free-tier Supabase Storage limits (`25,165,824` bytes), requiring multi-volume DPRs >24 MiB per PDF to be split by volume. | Multi-file upload accepts up to 20 files within 24 MiB per batch; NH-999 (1,614 pages = 3.99 MiB) fits well within limit. | **Phase 3:** Direct browser-to-S3/Supabase TUS resumable multipart uploads with backend-signed upload tickets for >100 MiB CAD/scanned archives. |
| **SCAL-04** | Scanned image-only PDFs route candidates to human review (`0%` auto-assign recall on pure scans, `21.212 s/page` including RapidOCR weight initialization). | Persistent worker process amortizes model weight loading; zero unflagged misses (`3/3` review items flagged). | **Phase 3:** Pre-warmed GPU/ONNX OCR worker pool (`worker-ocr` queue tier) separated from CPU native-PDF workers. |
| **SCAL-05** | `providers.embed()` requires private VPC/LAN reachability to an Ollama instance; not bundled on free-tier PaaS web dynos. | Automatic single-query PostgreSQL `tsvector` FTS fallback when embeddings are `NULL` or Ollama is unconfigured. | **Phase 2:** Managed private-VPC embedding sidecar (`nomic-embed-text`) on NHAI Kubernetes/Docker Swarm nodes. |

### 9.3 Failure-Mode & Graceful Degradation Matrix

To sustain zero silent failures under degraded network, worker, or storage conditions, MARG enforces deterministic failure boundaries across every subsystem:

| Subsystem | Failure Mode | Detection Mechanism | Automated Recovery / Degradation | Data Integrity Guarantee |
| :--- | :--- | :--- | :--- | :--- |
| **24-Page Batch Extractor** (`page_batches.py`) | Dense CAD/BOQ page exceeds `ITEM_LIMIT = 40,000` | `packet['coverage'].get('overflow')` flag checked before caching | Recursive binary bisection (`24 -> 12 -> 6 -> 3 -> 2 -> 1`) isolates offending page | Neighboring pages remain parsed and cached; no OOM crash |
| **Worker Process** (`worker.py`) | Container OOM-kill or host preemption mid-job | 60-second heartbeat stops renewing `lease_until`; 45-minute lease expires | Another worker reclaims via `FOR UPDATE SKIP LOCKED` (`attempt < 3`) and resumes from completed `.json.gz` checkpoints | Fenced commit (`attempt=? AND lease_until > now()`) blocks stale zombie commits |
| **ZIP Archive Intake** (`extraction.py`) | Zip-bomb, symlink, path traversal (`..`), or nested depth >= 2 | `safe_zip()` streaming byte counter (`MAX_BYTES = 24 MiB`), `ARCHIVE_LIMIT = 100`, `flag_bits` check | Rejects unsafe archive cleanly before extraction; never trusts header `file_size` | Host filesystem and memory remain bounded under adversarial uploads |
| **Ephemeral Analytics** (`api.py`) | `duckdb` native wheel unavailable or memory-constrained | `try: import duckdb ... except ImportError:` | Transparent fallback to deterministic Python dictionary aggregation (`'engine': 'python'`) | `/analytics` endpoint returns identical counts with zero downtime |
| **Clause Semantic Search** (`repository.py`) | Ollama unreachable (`OLLAMA_URL` down) or `embedding IS NULL` | `providers.embed()` optional check + `< 25` vector row check | Single-trip PostgreSQL `tsvector` FTS fallback (`plainto_tsquery('simple', ?)`) | Clause search continues working across 100% of registered clauses |
| **External Help Hints** (`providers.py`) | Gemini API `429`/`503`, timeout, or `MARG_ENABLE_GEMINI=0` | `httpx` retry loop (3 attempts, `0.5 * 2^n` s) + HTTP 503 catch | Returns HTTP 503 for optional `/help/{topic}` only; core appraisal workflows unaffected | Zero engineering decisions or validation outputs ever depend on Gemini |
| **Audit Ledger** (`202612020001_marg.sql`) | Attempted `UPDATE`, `DELETE`, or `TRUNCATE` on `marg.audit` | `audit_append_only` PostgreSQL trigger (`BEFORE UPDATE OR DELETE OR TRUNCATE`) | Database raises `'Audit events are append-only'` and aborts statement | Tamper-proof compliance trail across all project lifetimes |

### 9.4 Phased NHAI Enterprise Sustainability Roadmap

1. **Phase 1 — Pilot Corridor Deployment (Months 1–3, Current Baseline):** Deploy `compose.shared.yaml` on an NHAI PIU/RO VM with 2 worker replicas, native PDF + Poppler residual auditing, PostGIS field geofencing, and manual clause registration. Cost: infrastructure-only (zero per-page LLM fees).
2. **Phase 2 — Relational Normalization & Official IRC/MoRTH Corpus (Months 4–6):** Migrate `facts`/`checks` out of `workspaces.state` into indexed PostgreSQL tables, enable local JWKS JWT verification, and ingest the licensed official IRC/MoRTH clause library into `marg.marg_clause_index` via private Ollama embeddings.
3. **Phase 3 — Dedicated OCR/CAD Micro-Workers & Resumable Multipart Uploads (Months 7–12):** Split `marg.ingestion_jobs` into `native_cpu` and `ocr_gpu` queues, add TUS resumable uploads for >100 MiB scanned archives, and integrate DWG/DGN vector conversion into the deterministic geometry pipeline.

---

## 10. Conclusion

MARG proves that **national-scale highway DPR governance does not require fragile, expensive, opaque LLM wrappers**. By combining **24-page checkpointed batching with recursive bisection**, **`FOR UPDATE SKIP LOCKED` leased workers with 60-second heartbeats**, **strict two-schema PostgreSQL/PostGIS/pgvector isolation with RLS**, **ephemeral DuckDB analytics**, and **zero-cost CPU-first deterministic arithmetic**, MARG processes **1,614-page DPRs in under 3 minutes inside an 81 MiB heap**, preserves 100% data sovereignty, and transitions seamlessly from an air-gapped field workstation to a horizontally scaled NHAI enterprise cloud.
