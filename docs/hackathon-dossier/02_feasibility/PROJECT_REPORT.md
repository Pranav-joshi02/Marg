# MARG — Criterion 2: Feasibility

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Project Report: Dual-Runtime Architecture, Security Hardening, Large-Volume Throughput, and Offline Field Deployability

**Project:** MARG (*Multi-source Audit & Road Governance*)  
**Submission Track:** NHAI Innovation Hackathon 8.0 — Detailed Project Report (DPR) Automated Review & Governance  
**Evaluation Criterion:** Criterion 2 — Feasibility (`30` Marks Weight)  
**Verified Codebase Baseline:** `backend/marg/` (`config.py`, `repository.py`, `worker.py`, `extraction.py`, `page_batches.py`, `api.py`, `providers.py`), `supabase/migrations/202612020001_marg.sql`, `frontend/src/lib/` (`api.ts`, `offline.ts`), `frontend/public/sw.js`

---

## 1. Executive Summary & Operational Feasibility Verdict

An engineering governance platform succeeds in public infrastructure only if it runs reliably under the real constraints of National Highways Authority of India (NHAI) divisions: **1,600-page mixed PDF/XLSX/CAD submissions, untrusted third-party contractor files, low-bandwidth field offices, zero-GPU departmental servers, strict multi-tenant data isolation, and disconnected rural highway inspection sites.**

MARG is engineered from the ground up for **CPU-first, dual-runtime operational feasibility**. The exact same FastAPI codebase (`backend/marg/`) and static Next.js 16.5.0 frontend (`frontend/out/`) execute seamlessly in two configurations switched by a single environment variable (`MARG_MODE`):
- **Air-Gapped / Single-Officer Local Mode (`MARG_MODE=local`):** Zero external cloud dependencies—persists workspace state and append-only audit history in local SQLite (`.marg/workspace.sqlite3`) and content-addressed blobs on disk (`.marg/objects/`), enabling instant offline DPR auditing on a standard laptop.
- **Multi-Tenant Cloud Shared Mode (`MARG_MODE=shared`):** Scales to multi-role division teams over Supabase (PostgreSQL, Auth JWT verification, Row-Level Security on all 7 tables, PostGIS `3.3.7` geofencing, pgvector `0.8.2` + Ollama 768-dim hybrid clause retrieval, private Storage bucket `marg-private`, Realtime `public.marg_events`, and a leased asynchronous `worker.py` queue with `FOR UPDATE SKIP LOCKED` and expired-lease reclaim).

Under full adversarial and performance testing (`docs/audit/`), MARG demonstrates verified end-to-end feasibility:
1. **100% Automated Regression Pass:** **47 / 47 `pytest` tests** pass in `45.80 s` (`39` workflow/security/extraction tests + `8` AI provider resilience tests), alongside **100% pass** on live shared Supabase integration (`test_shared_live.py` and `check_services.py`).
2. **Bounded-Memory 1,614-Page DPR Execution:** Ingested `test/Synthetic_DPR_NH999_Master.pdf` (`1,614` pages, `4,183,151` bytes) in **`173.446 s`** (`0.107 s/page`) with Poppler visual residual scanning (or **`95.2 s`** / `0.059 s/page` native), peaking at just **`80.94 MiB`** Python `tracemalloc` heap across `68` checkpointed 24-page batches, and validating **`2,897` checks** across `90` assets in **`0.987 s`**.
3. **Multi-Volume Ground-Truth Coverage:** Validated against the rebuilt 7-volume `Sample_DPR_NH48E_Master.pdf` (`1,608` pages, `0` sparse pages, `103` seeded defects) and `evaluate_parsing.py` (`100%` native precision/recall, `0` unflagged silent misses across scanned/mixed PDFs).
4. **Lightweight Edge Bundle & Offline Field PWA:** Production Next.js Turbopack build compiles in **`874 ms`** (`3.5 s` TypeScript, `34` static chunks totaling `4.53 MiB`, `0` npm production vulnerabilities), backed by a Service Worker (`sw.js`) and IndexedDB v2 outbox (`offline.ts`) verified across desktop (`1440×900`) and mobile (`390×844`, `25.34 px` clean header clearance).

![MARG Dual-Runtime Feasibility Architecture](../assets/diagrams/arch_04_feasibility_dual_runtime.png)

---

## 2. Problem Analysis: Real-World Deployment Constraints & Failure Modes

Deploying automated DPR inspection across NHAI headquarters, Regional Offices (ROs), and Project Implementation Units (PIUs) exposes software systems to five acute operational failure modes that routinely break academic AI prototypes.

### 2.1 Operational Constraint & Threat Matrix

| Constraint / Threat | Operational Manifestation in Highway Governance | Typical Failure in Conventional Prototypes | MARG Feasibility Control |
| --- | --- | --- | --- |
| **CON-01: Memory Exhaustion on Mega-DPRs** | A single DPR volume or master PDF exceeds 1,500 pages with embedded vector CAD sheets and scanned appendices. | Loading all page images or DOM nodes into RAM triggers `MemoryError` or 512 MiB cloud container OOM kills. | 24-page checkpointed batching (`page_batches.py`), 8-page Poppler render windows (`pdf_layout.py`), `ITEM_LIMIT = 40,000` adaptive halving, gzipped blob offloading. |
| **CON-02: Untrusted Contractor Payloads** | Uploaded ZIP bundles, Excel workbooks, SVGs, and CSVs may contain path traversals (`../`), ZIP bombs, XML XXE entities, Excel formulas, or CSV `=CMD()` payloads. | Blind `zipfile.extractall()` or `xml.etree` allows disk overwrite, RAM exhaustion, or spreadsheet RCE on officer PCs. | `identify()` magic-byte check, `safe_zip()` 64 KiB streaming byte budget (`24 MiB`), `defusedxml`, SVG `<script>`/`onload=` strip + `CSP: default-src 'none'`, `csv_safe()` prefixing. |
| **CON-03: Multi-Tenant & Cross-Role Leakage** | Consultants, field engineers, technical experts, auditors, and committee members share a cloud workspace; field staff must not leak unpublished BOQs or other corridors. | Missing server-side authorization or permissive PostgREST `anon` grants expose confidential project estimates. | Per-request JWT verification (`actor()`), strict `authorize()` role gates (`403`/`404`), `REVOKE ALL ON SCHEMA marg`, RLS on `public.marg_*`, private `marg-private` bucket. |
| **CON-04: Intermittent Rural Highway Connectivity** | Site engineers inspect bridges and culverts (`B-07` at `12+400`) inside cellular dead zones where browser uploads time out or duplicate on retry. | Lost inspection photos, duplicate database submissions, or unverified timestamps/coordinates on reconnect. | Offline-first PWA (`sw.js`), IndexedDB v2 outbox (`captures` + `tasks`), SHA-256 `request_signature` + `capture_id` idempotency (`201`/`409`), PostGIS `ST_Distance` geofence. |
| **CON-05: Fragile AI / External Service Dependencies** | Local Ollama servers or cloud Gemini APIs experience rate limits (`429`), transient `503` outages, or malformed JSON responses. | Core validation crashes (`500`) whenever an external LLM endpoint is unreachable or disabled. | **Zero LLM dependency** for extraction/validation; Ollama/Gemini strictly optional with 3-attempt backoff, envelope validation, and PostgreSQL FTS hybrid fallback. |

---

## 3. Dual-Runtime Architecture & Cloud-Native Topology

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

### 3.1 Single-Codebase Parity (`MARG_MODE=local` vs `MARG_MODE=shared`)

A decisive feasibility advantage of MARG is **behavioral parity between local evaluation and cloud production**. `backend/marg/config.py` validates startup invariants (`MODE in {'local', 'shared'}`) and configures `Repository` (`backend/marg/repository.py:20–179`) to speak identical SQL semantics across SQLite (`?` placeholders) and PostgreSQL (`%s` translation via `Repository.sql()`):

| Architectural Subsystem | Local Mode (`MARG_MODE=local`) | Shared Mode (`MARG_MODE=shared`) | Parity & Fail-Safe Behavior |
| --- | --- | --- | --- |
| **Identity & Auth** | Fixed `local-reviewer` (`api.py:105–106`) | Supabase Auth Bearer JWT (`GET /auth/v1/user`), optional `MARG_DISABLE_AUTH=1` presenter mode, `POST /auth/demo-session` | Both enforce project membership & RBAC inside `authorize()`; stale `401` triggers auto `signOut()` in `app.tsx`. |
| **Transactional State & Concurrency** | SQLite `BEGIN IMMEDIATE` write lock (`repository.py:84–85`) | PostgreSQL `SELECT ... FOR UPDATE` row lock (`repository.py:86`) with `SET LOCAL search_path TO marg, pg_catalog` | Identical atomic read-modify-write semantics inside `with repo.change(...)`. |
| **Immutable Audit Log** | SQLite `audit` table (`seq AUTOINCREMENT`) | `marg.audit` protected by `audit_append_only` trigger + `public.marg_events` Realtime broadcast | Both record identical JSON audit envelopes; PostgreSQL physically blocks `UPDATE`/`DELETE`/`TRUNCATE`. |
| **Object Storage** | Atomic temp-file rename in `.marg/objects/{key}` (`repository.py:192–197`) | Private Supabase Storage bucket `marg-private` (`25,165,824` B limit, `public=False`) | Content-addressed `{project_id}/sources/{sha256}` and `{project_id}/field/{sha256}` keys. |
| **Ingestion Execution** | Synchronous inside `POST /uploads` (`201 Created`) | Queued in `marg.ingestion_jobs` (`202 Accepted`), claimed by `worker.py` (or daemon thread if `MARG_INPROCESS_WORKER=1`) | 45-minute lease, 60-second heartbeat renewal, `FOR UPDATE SKIP LOCKED`, 3-attempt exponential backoff. |
| **Geofencing & Clause Search** | Exact spherical Haversine (`R = 6,371,008.8 m`) & keyword FTS fallback | PostGIS `extensions.ST_Distance` (`geography(Point, 4326)` GiST) & hybrid `pgvector` `<=>` + `tsvector` GIN | Seamless degradation if Ollama embeddings are unavailable (`embedding IS NULL`). |

### 3.2 Cost-Bounded Hosting Stack

Because MARG executes core extraction and `Decimal` checks on CPU without GPU inference or paid LLM tokens, the entire stack operates cleanly on free/entry-tier cloud footprints:
- **Edge Static UI:** Cloudflare Workers Static Assets (`frontend/wrangler.jsonc`, `not_found_handling: "single-page-application"`) or Nginx (`frontend/nginx.conf`) serving `4.53 MiB` of immutable Next.js static chunks.
- **API & Worker:** Standard CPU Python container (`1–2 vCPU`, `512 MiB–1 GiB RAM`; peak extraction RSS observed at `80.94–99.8 MiB`).
- **Database & Auth:** Supabase PostgreSQL + PostGIS + pgvector + Storage + Auth + Realtime.

---

## 4. Security Engineering, Untrusted Input Quarantine & Governance Controls

Handling contractor-submitted DPR packages requires defensive-in-depth engineering against both malicious files and unauthorized privilege escalation. MARG enforces verified controls across every ingress and egress boundary (`docs/audit/10_SECURITY_AUDIT.md`).

### 4.1 Ingress File Validation & Archive Quarantine (`extraction.py`, `api.py`)

1. **Magic-Byte Signature Identification (`identify()`, `extraction.py:19–32`):** Never trusts MIME headers supplied by browsers; inspects leading byte signatures for PDF (`%PDF-`), PNG (`\x89PNG\r\n\x1a\n`), JPEG (`\xff\xd8\xff`), TIFF (`II*\x00` / `MM\x00*`), WebP (`RIFF...WEBP`), OOXML/ZIP (`PK\x03\x04`), and NUL-free plain-text formats (`.csv`, `.tsv`, `.txt`, `.json`, `.geojson`, `.kml`, `.gpx`, `.dxf`, `.xml`).
2. **Streaming ZIP-Bomb & Path-Traversal Defense (`safe_zip()`, `extraction.py:35–56`):**
   - Caps archive entries at `ARCHIVE_LIMIT = 100`, nesting depth `< 2`, and combined upload budget at `MAX_BYTES = 24 MiB` (`25,165,824` bytes).
   - Rejects absolute paths, `..` traversal components, Windows drive colons `:`, case-insensitive duplicate filenames, encrypted entries (`flag_bits & 1`), and UNIX symbolic links (`(external_attr >> 16) & 0o170000 == 0o120000`).
   - Crucially—fixing finding **SEC-01**—`safe_zip()` does **not** trust spoofed `item.file_size` ZIP headers; it streams each entry via `archive.open(item)` in `65,536`-byte chunks, decrementing a shared `remaining` byte counter and aborting immediately with `ValueError` if uncompressed bytes exceed `MAX_BYTES`, quarantining the entire archive (`status='quarantined'`, clearing child sources).
3. **XML / OOXML / SVG / Image Hardening:**
   - **No XXE / Billion Laughs:** All `.xlsx`, `.xlsm`, `.docx`, `.pptx`, `.kml`, `.gpx`, and `.xml` payloads parse through `defusedxml.ElementTree.fromstring` (`workbook.py:3`, `extraction.py:472, 505`). Workbook relationship loading (`workbook.py:15`) filters out `TargetMode == 'External'` links.
   - **Decompression Bomb Guard:** `api.py:26` sets `Image.MAX_IMAGE_PIXELS = 26_000_000` before `PIL.Image.open(...).verify()`.
   - **SVG XSS & CSP Sandboxing (`api.py:279–290, 316–317`):** Rejects custom SVG project banners containing `<script`, `javascript:`, `onload=`, `onerror=`, or `<foreignobject`, and serves custom banners with `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'` plus global `X-Content-Type-Options: nosniff`.
   - **CSV Formula Injection Defense (`csv_safe()`, `api.py:948–950`):** Prefixes cells starting with `=`, `+`, `-`, or `@` with a leading apostrophe `'` on `GET /exports/facts` (`'=CMD()` verified in `test_workflow.py:775`).

### 4.2 Seven-Role RBAC, Database RLS & Immutable Audit Trail

MARG enforces defense-in-depth authorization across FastAPI middleware and PostgreSQL schema permissions (`supabase/migrations/202612020001_marg.sql`):

| Principal / Role | Workspace Read | Upload / Supersede | Review Regions / Observations / Crossings | Draft & Approve Rules / Clauses | Field Task Capture | Originals & Audit Events |
| --- | --- | --- | --- | --- | --- | --- |
| **`owner`** | Full | Allowed | Allowed | Allowed | Allowed (if assigned) | Allowed (`GET /events`) |
| **`officer`** | Full | Allowed | Allowed | Read only | Allowed (if assigned) | Allowed (`GET /events`) |
| **`uploader`** | Full | Allowed | Forbidden (`403`) | Read only | Forbidden (`403`) | Originals (`200`), Events (`403`) |
| **`expert`** | Full | Forbidden (`403`) | Forbidden (`403`) | Allowed (`owner`/`expert`) | Forbidden (`403`) | Originals (`200`), Events (`403`) |
| **`committee` / `auditor`** | Full | Forbidden (`403`) | Forbidden (`403`) | Read only | Forbidden (`403`) | `auditor`: Events (`200`); `committee`: (`403`) |
| **`field`** | Tasks & Photos only | Forbidden (`403`) | Forbidden (`403`) | Forbidden (`403`) | Assigned tasks only (`403` otherwise) | Forbidden (`403` on originals, obs, crossings) |

At the database layer, `REVOKE ALL ON SCHEMA marg FROM public, anon, authenticated` prevents PostgREST exposure of internal tables, `rowsecurity = true` is verified on all 7 tables, `public.marg_members` and `public.marg_events` permit `SELECT` solely to authenticated project members matching `(select auth.uid())`, and `marg.audit` enforces physical immutability via trigger `audit_append_only` (`BEFORE UPDATE OR DELETE OR TRUNCATE`).

---

## 5. Large-Scale DPR Performance, Batching & Parsing Precision

To prove MARG handles real-world NHAI DPR volumes without exhausting memory or dropping pages, the pipeline was benchmarked against both synthetic multi-volume mega-DPRs (`NH-999` and `NH-48E`) and human-labelled precision/recall fixtures (`evaluate_parsing.py`).

![NH999 1,614-Page Pipeline Throughput and Memory Footprint](../assets/charts/02_nh999_pipeline_throughput.png)

### 5.1 Checkpointed 24-Page Batching & Bounded Render Windows (`page_batches.py`, `pdf_layout.py`)

When an uploaded PDF exceeds `120` pages (`extraction.py:225`) or hits `ITEM_LIMIT = 40,000` blocks (`extraction.py:366`), `extract_pdf()` delegates seamlessly to `extract_batches()` (`page_batches.py:16–94`):
- **Content- & Code-Addressed Cache:** Computes a composite cache key from `sha256(pdf_bytes)`, `role`, `MARG_ENABLE_OCR`, `pypdf` version, `pdftoppm`/`tesseract` paths, and the SHA-256 of the 7 extractor Python source files (`page_batches.py:22–26`). Any code improvement automatically invalidates stale checkpoints.
- **Adaptive Halving on Dense Pages:** Processes pages in `24`-page slices. If a dense slice triggers `coverage['overflow']` (`>= 40,000` blocks), `process(first, last)` splits recursively into `[first, mid]` and `[mid+1, last]` (`page_batches.py:45–49`), isolating dense appendices without aborting the document.
- **Deterministic Re-Keying & Retry:** Successful slices compress into deterministic gzipped JSON (`mtime=0`) stored as `{identity}/extraction/{sha256}.gz`. Failed OCR/render slices are never cached (`retry_fields`, line 51), allowing clean recovery on retry (`test_checkpoint_retry_after_reader_recovers`).
- **Bounded Poppler Windows (`pdf_layout.py:16–41`):** `previews()` invokes `pdftoppm -gray -scale-to 768` in `8`-page chunks inside a `TemporaryDirectory`, yielding and unlinking each `.pgm` immediately so a 1,614-page DPR never holds more than 8 page rasters in memory at once.

### 5.2 Quantitative Benchmark Matrix (`NH-999`, `NH-48E`, `evaluate_parsing.py`, Frontend)

| Benchmark Corpus | Pages / Payload | Execution Timing | Peak Memory | Extracted / Validated Output |
| --- | --- | --- | --- | --- |
| **`test/Synthetic_DPR_NH999_Master.pdf` (Full + Poppler `residuals()`)** | `1,614` pages (`4,183,151` B) | Extract: **`173.446 s`** (`0.107 s/p`)<br>Validate: **`0.987 s`** | **`80.94 MiB`** (`tracemalloc` Python heap peak) | `68` batches × `24` p, `27,874` blocks/facts, `3,305` records, `90` assets, `2,897` checks, `16` observations |
| **`test/Synthetic_DPR_NH999_Master.pdf` (Native `OCR=0`, no Poppler)** | `1,614` pages (`4,183,151` B) | Extract: **`95.2 s`** (`0.059 s/p`) | Bounded batching | `1,691` structured records, `32,370` flagged regions, `3,228` review items; `RW-502` `-361 INR/cum`; `X04` `41` curves (`123` checks: `118` pass, `5` diff) |
| **`Sample_DPR_NH48E_Master.pdf` (7-Vol Khed–Shirur DPR, `seed=20261206`)** | `1,608` pages (`4,234,107` B across Vols I–VII) | Deterministic build via `generator/run_all.py` | — | **`0` sparse pages** (`<120` chars); **`103` seeded defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory; `0` unmatched locations) |
| **`evaluate_parsing.py` Native PDFs** (`sample_gad`, `schedule`, `drawing`, `corrected-drawing`) | `1` page each | `0.141 s`, `0.251 s`, `0.120 s`, `0.135 s` | `99.8 MiB` RSS (acceptance run) | **`100%` precision & `100%` recall** (`6/6`, `2/2`, `1/1`, `1/1`); `5/5` auto-spans, `5/7` regions `IoU >= 0.5` |
| **`evaluate_parsing.py` Mixed & Scanned PDFs** (`MARG_ENABLE_OCR=1`) | `mixed-report.pdf` (`2p`), `scanned-drawing.pdf` (`1p`) | `2.902 s` (`1.451 s/p`), `21.212 s` (includes weight load) | — | Mixed: `1/2` auto-assigned (native), `3` review; Scan: `0/1` auto-assigned (abstained), `3` review; **`0` unflagged silent misses** |
| **Next.js `16.5.0` Production Build (`npm run build`)** | `frontend/src/` (`34` output chunks) | Turbopack **`874 ms`**, TypeScript **`3.5 s`**, Export **`174 ms`** | `4,750,716` B (`~4.53 MiB`) static output | `0` TypeScript errors, `0` npm production audit vulnerabilities, `121` WebP frames (`frame_0001.webp`..`frame_0121.webp`) |

![Parsing Precision, Recall, and Zero Silent-Drop Coverage](../assets/charts/03_parsing_precision_recall.png)

Notice the deliberate engineering discipline captured in Chart 3 (`03_parsing_precision_recall.png`): on native PDFs MARG achieves `100%` automatic precision and recall; on pure scanned drawings (`scanned-drawing.pdf`), MARG prefers **0% automatic assignment with 100% region flagging (`0` silent misses)** rather than risking unverified OCR hallucinations entering deterministic engineering calculations.

---

## 6. Field PWA, PostGIS Geofencing & Offline Outbox Resilience

A DPR audit is incomplete if desk findings (`B-07` approach settlement, `U-04` crossing geometry) cannot be verified at the physical highway chainage. MARG delivers an installable Progressive Web App (`/field`, `manifest.webmanifest`, `sw.js`, `offline.ts`) designed for unstable rural 4G environments.

### 6.1 Offline Capture, Idempotency & Metric Geofencing (`offline.ts`, `api.py`, `repository.py`)

1. **Service Worker App-Shell Precaching (`frontend/public/sw.js`):** Precaches `/`, icons, `manifest.webmanifest`, and all `/_next/static/*.(js|css)` bundles at install time; serves cached `/` on offline navigation while strictly bypassing private API and photo endpoints so tenant data never leaks into shared HTTP caches.
2. **IndexedDB v2 Outbox (`frontend/src/lib/offline.ts`):** Upgrades database `marg-field` to version 2 with `captures` (indexed by `user` and compound `['user', 'project']`) and `tasks` stores. Field engineers retain cached task lists and queue up to `12` photos / `48 MiB` locally, each stamped with a stable client UUID `capture_id`, `captured` ISO timestamp, `consent=true`, and browser Geolocation coordinates (`latitude`, `longitude`, `accuracy`, `timestamp`).
3. **Cryptographic Idempotency (`api.py:869–880`):** On sync, the backend computes `request_signature = sha256(json([blob_sha256, captured, located, lat, lon, accuracy, notes]))`. Retrying the same `capture_id` after a dropped cellular ACK returns `HTTP 201` with the existing photo without creating duplicates; reusing a `capture_id` with altered payload returns `HTTP 409`.
4. **Honest Four-State Geofencing (`location_status()`, `api.py:828–836`):** Computes metric distance via PostGIS `extensions.ST_Distance` in shared mode (or spherical Haversine $R = 6,371,008.8\text{ m}$ in local mode):
   - `within`: $d + \text{accuracy} \le \text{radius}$
   - `outside`: $d - \text{accuracy} > \text{radius}$
   - `uncertain`: geofence radius intersects the GPS uncertainty circle ($d - \text{accuracy} \le \text{radius} < d + \text{accuracy}$)
   - `unverified`: missing target/coordinates, $\text{accuracy} > \text{max\_accuracy}$, or $|\text{captured} - \text{located}| > 60\text{ s}$.

### 6.2 Verified Desktop & Mobile Field Screenshots

| Cost & BOQ Discrepancy Audit (`/cost`, `E-02` ₹15,000 Diff) | Desktop Field Assignment & Photo Review (`/field`) |
| --- | --- |
| ![Cost and BOQ Audit Highlighting E-02](../assets/screenshots/06-cost-boq-audit.png) | ![Desktop Field Inspection and Officer Verification](../assets/screenshots/15-field-desktop.png) |

| Mobile Field Inspection (`390×844` Responsive `/field`) | Fact & Evidence Explorer (`/data`) |
| --- | --- |
| ![Mobile 390x844 Field Evidence Capture](../assets/screenshots/08-field-mobile.png) | ![Paginated Fact and Evidence Explorer](../assets/screenshots/13-data-explorer.png) |

### 6.3 Canonical Infrastructure, Worker & RLS Contracts (`supabase/migrations/202612020001_marg.sql`)

In shared production deployments, MARG enforces tenant isolation, geospatial precision, and crash-safe asynchronous ingestion directly inside PostgreSQL rather than relying solely on application-layer checks:

```sql
-- Leased ingestion queue with crash recovery & retry backoff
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

-- Row-Level Security for Realtime channel & membership projection
alter table public.marg_events enable row level security;
revoke all on public.marg_events from anon, authenticated;
grant select on public.marg_events to authenticated;
create policy marg_events_members on public.marg_events for select to authenticated using (
  exists (select 1 from public.marg_members member
          where member.project_id = marg_events.project_id and member.user_id = (select auth.uid()))
);

-- PostGIS geography(Point, 4326) GiST spatial target store
create table marg.marg_locations (
  project_id text not null references marg.workspaces(id),
  task_id text not null,
  point extensions.geography(Point, 4326) not null,
  primary key (project_id, task_id)
);
create index marg_locations_geo on marg.marg_locations using gist (point);
```

When `claim_ingestion()` runs (`repository.py:152–163`), PostgreSQL first retires any job whose lease expired three times (`attempt >= 3`), then atomically claims the next eligible row with `FOR UPDATE SKIP LOCKED`, extending `lease_until = now() + interval '45 minutes'`. While `worker.py` extracts multi-volume PDFs, a background heartbeat daemon renews `lease_until` every 60 seconds (`worker.py:20–28`), and `commit_upload()` completes the transaction only if `state='running' AND attempt=? AND lease_until > now()` still holds (`repository.py:90–94`).

---

## 7. Worked End-to-End Feasibility Case Studies & Corpus Breakdown

| Case Study | Operational Scenario | Measured Feasibility Evidence |
| --- | --- | --- |
| **`B-07` Desk-to-Field-to-Office Loop** | Officer creates field task at `design:B-07` (`18.612, 73.792`, `100 m` radius, `30 m` accuracy). Field user signs in on mobile (`390×844`), captures `site-photo.png`, syncs to private `marg-private` bucket; officer verifies image (`state -> verified`). | Verified in live Chromium (`390×844` zero horizontal overflow, `25.34 px` header gap) and `test_shared_live.py` (`0.0 m` PostGIS `ST_Distance` -> `within`; `field` role blocked `403` from DPR originals). |
| **`E-02` & `1,25,000` Indian BOQ Audit** | Officer audits `Bill of Quantities.csv` (`E-02`: `130 × 4500 = 585000` vs `570000`) plus Indian-grouped CSV (`1,25,000 × 10 = 12,50,000` vs `12,00,000`) containing `=CMD()` cell. | Flagged `E-02` (`₹15,000` diff) in `/cost`; parsed `1,25,000` cleanly (`VAL-01` fix); exported `'=CMD()` neutralized (`csv_safe`). |
| **`NH-999` 1,614-Page Worker Ingestion (`RW-502`)** | `1,614`-page mixed PDF (`4.18 MB`) processed through 24-page checkpointed batches; `RW-502` BOQ (`8,659` p.955) joined against Rate Analysis (`9,020` p.1147). | `173.446 s` full / `95.2 s` native (`80.94 MiB` heap peak), `0.987 s` validation across `2,897` checks; `RW-502` `-361 INR/cum` proof surfaced cleanly. |
| **`NH-48E` 7-Volume Ground-Truth DPR** | `Sample_DPR_NH48E_Master.pdf` (`1,608` pages across Vols I–VII) generated with `103` cross-volume defects (`D001` `HC-03`, `D002` `HC-16`, etc.) and `0` sparse pages. | Reproducible evaluation baseline (`expected_nh48e_summary.json` + `Ground_Truth_Answer_Key_NH48E.xlsx`) for third-party NHAI auditors. |
| **Worker Crash & Expired Lease Recovery** | Simulated worker crash leaving `marg.ingestion_jobs` row in `state='running'` with expired `lease_until`. | `claim_ingestion()` atomically reclaimed the expired job via `FOR UPDATE SKIP LOCKED`, incremented `attempt=2`, completed extraction, and cleared lease (`test_shared_live.py`). |

### 7.1 `NH-48E` 7-Volume Ground-Truth Corpus & `NH-999` Resource Budget

To enable independent third-party evaluation without proprietary consultant NDA restrictions, MARG ships two full-scale >1,600-page highway DPR packages:

1. **`Sample_DPR_NH48E_Master.pdf` (Khed–Shirur Section, Km `120+000` to `168+500`, `seed=20261206`):**

| Volume | Document Title | Page Count | Byte Size | Seeded Engineering Content & Defect Categories |
| --- | --- | --- | --- | --- |
| **Vol I** | `Vol_I_Main_Report.pdf` | `70` | `182,033` | Executive summary, corridor alignment overview, cross-referenced defects |
| **Vol II** | `Vol_II_Design_Report.pdf` | `200` | `411,960` | Horizontal curve design sheets (`HC-03`, `HC-16`, `HC-30`), superelevation & sight distance |
| **Vol III** | `Vol_III_Technical_Schedules.pdf` | `166` | `309,702` | Bridge, culvert, underpass, and pavement schedules |
| **Vol IV** | `Vol_IV_Survey_Investigation_Reports.pdf` | `508` | `1,274,067` | Geotechnical boreholes, traffic census, axle-load & topographic survey logs |
| **Vol V** | `Vol_V_BOQ_and_Cost_Estimate.pdf` | `237` | `673,544` | Priced BOQ items, rate analyses, component breakdowns (`27` BOQ/cost defects) |
| **Vol VI** | `Vol_VI_Engineering_Drawings.pdf` | `319` | `1,000,746` | Plan & profile sheets, GAD span/width registers, curve annotations |
| **Vol VII** | `Vol_VII_Env_Social_Utility.pdf` | `108` | `384,540` | Utility shifting, forest/environmental clearances, land acquisition tables |
| **Master** | `Sample_DPR_NH48E_Master.pdf` | **`1,608`** | **`4,234,107`** | **`0` sparse pages** (`<120` chars); **`103` defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory) |

2. **`Synthetic_DPR_NH999_Master.pdf` (`1,614` pages, `4,183,151` bytes) Stage Budget:**
   - **Native Layout + Structure Extraction (`MARG_ENABLE_OCR=0`, no Poppler):** `95.2 s` (`0.059 s/page`), producing `68` batches × `24` pages, `1,691` structured records, `32,370` flagged regions, `3,228` review items.
   - **Full Extraction + Poppler `residuals()` (`pdftoppm` 8-page windows):** `173.446 s` (`0.107 s/page`), peaking at `80.94 MiB` Python `tracemalloc` heap (`27,874` blocks/facts, `3,305` records, `90` assets).
   - **Deterministic Validation (`evaluate()`):** `0.987 s` across `2,897` checks (`0.34 ms` per check), surfacing `16` observations including `RW-502` (`-361 INR/cum`) and `123` `X04` curve checks (`118` pass, `5` diff).

### 7.2 Operational Failure-Mode & Resilience Matrix

| Failure Scenario | Trigger / Fault Condition | Verified System Response | Recovery Guarantee |
| --- | --- | --- | --- |
| **Crafted ZIP Bomb (`SEC-01`)** | Spoofed small `file_size` in ZIP central directory with $> 24\text{ MiB}$ stream | `safe_zip()` counts actual uncompressed chunks (64 KiB) and raises `ValueError` | Entire upload marked `quarantined`; zero OOM crash. |
| **Corrupt or Encrypted PDF** | Truncated `%PDF-1.4\nbad` or password-locked PDF (`pdf.is_encrypted`) | `extract()` catches exception and sets `status='failed'` with diagnostic | Original byte blob retained in `marg-private`; other files unaffected. |
| **OOXML External Entity / Link** | Malicious `<!ENTITY>` or `TargetMode="External"` in `.xlsx`/`.docx` | `defusedxml` rejects DTDs/entities; `read_workbook()` skips external rels | Zero SSRF or local file disclosure via crafted Office docs. |
| **Worker Process Crash Mid-Batch** | Container killed while `ingestion_jobs.state='running'` | 45-min `lease_until` expires; next `worker.py` reclaims via `SKIP LOCKED`; `page_batches.py` reuses completed 24p `.json.gz` checkpoints | Resumes without duplicating workspace revision or losing completed slices. |
| **Ollama / Gemini Outage** | Embedding service unreachable or Gemini returns HTTP `429`/`503` or bad JSON | `format_hint()` retries 3× (`0.5s, 1.0s, 2.0s`); `clauses()` falls back to PostgreSQL GIN FTS (`ts_rank`); core DPR checks unaffected | Zero impact on deterministic `Decimal` validation (`200 OK` on uploads/reviews). |
| **Offline Rural Field Capture** | Smartphone loses cellular network at bridge site `B-07` | `sw.js` serves cached shell; `offline.ts` persists photo + GPS in IndexedDB v2 `captures`; reconnect replays with fixed `capture_id` | Zero lost photos; `request_signature` guarantees `201` idempotent sync. |
| **Expired Supabase JWT (`AUTH-01`)** | Browser token revoked or expired (`GET /auth/v1/user` != 200) | Backend returns `401`; frontend catches `401`, invokes `supabase.auth.signOut()`, offers 1-click re-login | Eliminates dead-end error loops on stale sessions. |

---

## 8. Complete Verification & Bug Remediation Matrix

### 8.1 Comprehensive Verification Summary

- **Automated Backend Suite (`pytest`):** **47 / 47 passed** (`45.80 s`) covering `test_workflow.py` (`39`) and `test_providers.py` (`8`).
- **Live Shared Infrastructure (`test_shared_live.py` & `check_services.py`):** Verified PostgreSQL (`PostGIS 3.3.7`, `pgvector 0.8.2`), `rowsecurity = true` on 7 tables, `audit_append_only` trigger, 2-account RLS isolation (`404`/`[]`), `marg-private` bucket, `marg_events` Realtime, leased `worker.py`, Ollama 768-d embeddings, Gemini 429 retry/help, Poppler `pdftoppm`, `Docling 2.156.0` + `RapidOCR 3.10.0`, and `DuckDB 1.4.3`.
- **Browser Acceptance (Headless Chromium):** Verified all 18 desktop (`1440×900`) and mobile (`390×844`) routes, Rev 1 -> Rev 2 replacement, `B-07` bbox PDF preview, `U-04` crossing preview, field capture/review, and `POST /auth/demo-session` 1-click presenter sign-in with **0 console or network errors**.

### 8.2 Verified Bug & Fix Register (`docs/audit/12_BUG_AND_FIX_REGISTER.md`)

| Bug ID | Subsystem | Root Cause Discovered | Fix Implemented & Verified |
| --- | --- | --- | --- |
| **`SEC-01`** | `extraction.py` (`safe_zip`) | Trusted ZIP header `item.file_size` before `archive.read()`, exposing RAM to crafted zip-bombs. | Replaced with 64 KiB streaming read tracking cumulative `MAX_BYTES` (`24 MiB`); verified by `test_indian_number_formatting_and_security_edge_cases`. |
| **`VAL-01`** | `validation.py` (`normalize`) | Indian lakhs/crores `2,2,3` grouping (`1,25,000`) failed Western-only comma regex. | Added `indian` regex ($\ge 2$ commas) while keeping single-comma ambiguity rejection (`3,50`). |
| **`AI-02`** | `providers.py` & `repository.py` | Gemini lacked 429/503 retries & envelope checks; `clauses()` skipped FTS when vector results $< 25$. | Added 3-attempt exponential backoff, 300 s cache, strict JSON validation, and hybrid vector + FTS fallback. |
| **`UI-01`** | `frontend/src/landing.css` | At `390×844` mobile, `.marg-nav-pill` overlapped `"MARG"` brand by `22.38 px`. | Adjusted mobile pill sizing & offsets; re-verified `25.34 px` clean gap in headless Chromium. |
| **`DATA-01`** | `corridor3d.tsx` & `corridor3d-data.ts` | 3D Properties fabricated default dimensions when absent; `/facts` truncated at `200`; 30fps idle re-renders. | Displays `Not recorded`; paginates `/facts` up to `2,000`; filters non-spatial BOQ items; diffs screen signatures before `setState`. |
| **`AUTH-01` & `SEED-01`** | `api.py`, `repository.py`, `app.tsx` | Stale Supabase sessions trapped users; shared mode started empty without syncing task targets to PostGIS. | Added auto-`signOut()` on `401`, `/auth/demo-session`, per-user `uuid5` `seed_demo()`, and PostGIS insert in `repo.create()`. |

### 8.3 Service-by-Service Operational Feasibility Health (`S01`–`S14`)

Every service defined in `MARG_Complete_Service_Specifications.md` was audited across both local SQLite and live shared Supabase runtimes (`docs/audit/02_SERVICE_HEALTH_REPORT.md`):

| Service ID | Service Name | Completeness | Local + Shared + Browser Verification Evidence | Open Operational Limitation |
| --- | --- | --- | --- | --- |
| **`S01`** | Universal Intake & Registry | High | `test_workflow.py` (ZIP traversal/symlink/bomb, corrupt/locked PDF, 20-file / 24 MiB cap); live `worker.py` `202 -> completed` | Resumable chunked upload (`>24 MiB`) & ClamAV stream scan scoped for production |
| **`S02`** | Layout, OCR & Extraction | High | Native `100%` (`sample_gad.pdf` `6/6`, `schedule.pdf` `2/2`, `drawing.pdf` `1/1`); `Docling 2.156.0` + `RapidOCR 3.10.0` on mixed/scanned PDFs (`0` unflagged misses) | Pure image-only scan auto-recall is `0%` (explicitly routed to officer review) |
| **`S03`** | Tables, Schedules & BOQ | High | OOXML hidden sheets, formulas (`unresolved`), merged headers, `B01`–`B04`, Indian `1,25,000` CSV BOQ | Arbitrary multi-level PDF tables outside labelled/aligned patterns route to review |
| **`S04`** | Engineering Drawings & GAD | Moderate | Vector PDF horizontal witness dimensions (`25 m`, `30 m`), DXF text indexing, Poppler PNG bbox previews | Horizontal vector witness lines + DXF text only; DWG/DGN require external conversion |
| **`S05`** | Normalization & Entity Resolution | Moderate | Chainage (`12+400`, `1+200`), unit scaling (`m`, `mm`, `cm`, `km`, `ft`), `design` vs `unspecified` isolation | Manual synonym-merge/split UI & station equations scoped |
| **`S06`** | Highway Evidence Graph & GIS | High | GeoJSON + PostGIS `marg_locations`, MapLibre/deck.gl, Cytoscape, Three.js 3D corridor, linear chainage schematic | GeoJSON/point GIS only (KML/GPX indexed as XML) |
| **`S07`** | Clause Knowledge & Retrieval | Moderate | Live PostgreSQL FTS + Ollama 768-dim pgvector hybrid fallback; Gemini `429` retry & help | Official IRC/MoRTH corpus requires licensed import |
| **`S08`** | Engineering Rule Compiler | Moderate | Declarative `compare` & `product` rules, strict `HTTP 409` gate on `minimum` rules, zero `eval()` | Conditional applicability model for `minimum` rules gated |
| **`S09`** | Deterministic Validation Engine | High | Schedule vs GAD, `B01`–`B04` cost checks, `X04` curves, `COVERAGE`, abstention, DuckDB `/analytics` | Remaining PRD rule families (`B05`–`B10`, `G01`–`G07`) scoped |
| **`S10`** | Observations & Proof Gate | High | Dual locators, calculation trace, PDF bbox highlight, `machine_proposed` vs human decision verified | — (Verified Working without limitations) |
| **`S11`** | Revision Intelligence | High | Snapshot reuse (`0.173 s`), `check_results` deduplication, historical trace retention, `can_resolve` gate | Cross-PDF batch cache operates at 24-page slice granularity |
| **`S12`** | Governance Portal & Reporting | High | Supabase Auth, 2-user isolation (`404`/`403`), optimistic `409`, `audit_append_only`, CSV/JSON exports | Formatted PDF appraisal pack export & email invite UI scoped |
| **`S13`** | Mobile Field Inspection & PWA | High | `390×844` photo capture, PostGIS `ST_Distance` geofencing, `capture_id` idempotency, IndexedDB v2 outbox | Physical smartphone camera/GPS & airplane-mode replay trial open |
| **`S14`** | Operations & Performance | High | `/health`, `check_services.py` (7 probes OK), leased `worker.py` + expired lease reclaim, 1,614p NH999 | Prometheus/OTel metrics exporter scoped |

### 8.4 `evaluate_parsing.py` Per-Fixture Quantitative Breakdown

| Fixture File (`fixtures/officer-review/labels.json`) | Mode (`OCR`) | Elapsed | Precision | Recall | Regions (`IoU >= 0.5`) | Unflagged Misses | Review Items Flagged |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `sample_gad.pdf` (`1` p native) | `0` | `0.141 s` | `100%` (`6/6`) | `100%` (`6/6`) | — | `0` | `0` |
| `schedule.pdf` (`1` p native) | `0` | `0.251 s` | `100%` (`2/2`) | `100%` (`2/2`) | `2 / 2` | `0` | `0` |
| `drawing.pdf` (`1` p native) | `0` | `0.120 s` | `100%` (`1/1`) | `100%` (`1/1`) | `1 / 1` | `0` | `0` |
| `corrected-drawing.pdf` (`1` p native) | `0` | `0.135 s` | `100%` (`1/1`) | `100%` (`1/1`) | `1 / 1` | `0` | `0` |
| `mixed-report.pdf` (`2` p: 1 native + 1 scan) | `1` | `2.902 s` | `100%` (`1/1` auto) | `50%` (`1/2` auto) | Mapped + Flagged | **`0`** | `3` |
| `scanned-drawing.pdf` (`1` p scan) | `1` | `21.212 s` | N/A (`0` auto) | `0%` (`0/1` auto) | Flagged for review | **`0`** | `3` |

### 8.5 Worked Field Geofence & Idempotency Verification (`B-07` at `12+400`)

Consider the seeded field inspection task on `design:B-07` (`api.py:206–207`): target coordinates $\text{target} = [73.792, 18.612]$ (`lon, lat`), geofence $\text{radius} = 100\text{ m}$, maximum allowable GPS accuracy ceiling $\text{max\_accuracy} = 30\text{ m}$.
1. **Exact Match (`within`):** Field engineer stands at `[73.792, 18.612]` with $\text{accuracy} = 12\text{ m}$ and $|\text{captured} - \text{located}| = 4\text{ s} \le 60\text{ s}$. PostGIS `ST_Distance` returns $d = 0.00\text{ m}$. Since $0.00 + 12.0 \le 100$, `location_status()` records `('within', 0.0)`.
2. **Boundary Uncertainty (`uncertain`):** Engineer captures from $d = 95\text{ m}$ away with $\text{accuracy} = 10\text{ m}$. Because $95 + 10 = 105 > 100$ (could be outside) and $95 - 10 = 85 \le 100$ (could be inside), MARG refuses to lie and records `('uncertain', 95.0)`.
3. **Outside Geofence (`outside`):** At $d = 111\text{ m}$ with $\text{accuracy} = 10\text{ m}$, $111 - 10 = 101 > 100$, recording `('outside', 111.0)`.
4. **Stale / Poor Fix (`unverified`):** If GPS fix is missing, $\text{accuracy} = 45\text{ m} > 30\text{ m}$, or $|\text{captured} - \text{located}| = 90\text{ s} > 60\text{ s}$, `location_status()` returns `('unverified', None)`.
5. **Retry Idempotency:** Submitting the exact same `capture_id` UUID with identical `request_signature` returns `HTTP 201` with the existing photo record; submitting the same `capture_id` with an altered image or coordinate returns `HTTP 409`.

---

## 9. Comparative Deployment Trade-Offs & Production Hardening Roadmap

| Feasibility Factor | Cloud-Only GPU/LLM SaaS | Legacy Desktop Client (C# / Java) | MARG Dual-Runtime Architecture |
| --- | --- | --- | --- |
| **Offline Division Usability** | Fails completely without internet. | Works locally, lacks real-time cloud collaboration. | **Both:** `MARG_MODE=local` runs offline in SQLite; `MARG_MODE=shared` syncs via Supabase + Field PWA IndexedDB outbox. |
| **Hardware & Operating Cost** | Expensive GPU instances / per-token LLM billing on 1,600-page DPRs. | High OS packaging & IT maintenance burden. | **Zero-GPU CPU execution** (`80.94 MiB` peak heap, `0.059–0.107 s/page`); browser-native static SPA (`4.53 MiB`). |
| **Security & Audit Compliance** | Sensitive highway DPRs sent to third-party LLM APIs. | Local files easily edited/overwritten without audit trails. | **Self-hosted/private Supabase storage (`marg-private`)**, optional local Ollama, PostgreSQL `audit_append_only` trigger. |

### 9.1 Resource Sizing, Enforced Operational Caps & Free-Tier Envelope

| Operational Guard / Cap | Enforced Constant & Location | Hard Bound | Engineering Justification |
| --- | --- | --- | --- |
| Combined upload payload | `config.MAX_BYTES` (`config.py:15`), bucket `file_size_limit` (`25165824`) | `24 MiB` (`25,165,824` B) | Fits single-request FastAPI + Supabase Storage limits without OOM |
| Files per upload batch | `api.py:424` | `1`–`20` files (`1` for `supersedes`) | Prevents unbounded multipart request buffering |
| Archive entry & depth cap | `ARCHIVE_LIMIT`, `depth` (`extraction.py:14, 392`) | `100` files, depth `< 2` | Blocks recursive zip-bomb / directory-explosion attacks |
| Per-source evidence cap | `ITEM_LIMIT` (`extraction.py:15`) | `40,000` blocks | Triggers automatic 24-page batch checkpointing (`page_batches.py`) |
| Image pixel & banner cap | `Image.MAX_IMAGE_PIXELS` (`api.py:26`), `validate_banner_image()` | `26 MP`, `5 MiB` banner | Neutralizes PNG/JPEG decompression bombs before pixel decode |
| GeoJSON geometry cap | `geo_features()` (`extraction.py:65, 72, 80`) | `5,000` features, `10,000` pts/line | Keeps client MapLibre/deck.gl & Three.js rendering responsive |
| OCR page & timeout cap | `ocr()` (`extraction.py:151, 196`) | `200` pages, `30 s`/page | Bounds CPU runtime when OCR is explicitly enabled |
| Frontend static footprint | `frontend/out/_next/static` (`11_PERFORMANCE_BENCHMARKS.md`) | `4.53 MiB` (`34` chunks) | Compatible with Cloudflare Workers Free Tier (`<= 25 MiB`/file) |

### 9.2 Phase-2 Production Hardening & Field Qualification Roadmap

1. **Physical Smartphone HTTPS Field Qualification:** Execute physical Android Chrome and iOS Safari trials over live HTTPS (`marg.24070579.workers.dev`) to certify `capture="environment"` camera hardware, OS GPS accuracy variance, PWA install prompts, and airplane-mode IndexedDB outbox replay.
2. **Independent Multi-Division NHAI DPR Corpus:** Calibrate extraction precision/recall against unredacted historical NHAI DPR packages from diverse CAD/consultancy templates beyond `NH-999`, `NH-48E`, and `Western Bypass`.
3. **Production Perimeter & Scan Enhancements:** Attach ClamAV stream scanning at upload ingress, add FastAPI/reverse-proxy per-IP rate limiting (`SEC-02`), introduce resumable TUS/multipart uploads for multi-hundred-megabyte scanned drawing bundles (`> 24 MiB`), and cache JWT validation briefly (`<= 30 s`) with JWK verification to remove synchronous `/auth/v1/user` latency spikes.


---

## 10. Appendix: 9-Scenario Requirements Traceability & Live Infrastructure Verification

### 10.1 End-to-End Requirement Traceability Matrix (`03_REQUIREMENT_TRACEABILITY.md`)

| Scenario ID | Mandatory Verification Scope | Tested Input & Expected Outcome | Verification Result |
|---|---|---|---|
| **T01–T03** | Archive security, unsupported formats, generic field preservation | Zip-slip (`../invalid.csv`) quarantined; unknown `.bin` registered as `unsupported`; CSV locators & `generic.*` keys searchable | **PASSED** (`test_inventory_then_gate_unapproved_technical_rule`) |
| **T05 & T07** | Schedule vs. GAD span reconciliation & proof emission | `Structure Schedule.csv` (`30 m`) vs `GAD Bridge Register.pdf` (`25 m`) for `design:B-07` -> `Major` observation (`|30 - 25| = 5 m`, 2 locators) | **PASSED** (`test_comparison_proof_revision_and_review`, smoke test) |
| **T06** | Explicit abstention on missing evidence & `minimum` rule gate | `design:B-14` omitted from GAD -> `insufficient_evidence`; activating draft `minimum` rule raises `HTTP 409` | **PASSED** (`test_comparison_proof_revision_and_review`, `test_inventory_then_gate_unapproved_technical_rule`) |
| **T08 & T12** | Revision replacement, passing recheck & manual closure lock | Replacing GAD with `30 m` (`03_revised_gad_register.csv`) yields `Historical · Pass`, sets `can_resolve=True`, blocks stale `version` (`409`) | **PASSED** (`test_comparison_proof_revision_and_review`, `test_officer_pdf_review_acceptance`) |
| **T10** | Field capture idempotency & PostGIS geofence classification | Same `capture_id` + same payload returns `201` original; changed payload returns `409`; `within`/`uncertain`/`outside`/`unverified` classified | **PASSED** (`test_field_retry_and_geofence`) |
| **T13** | Filtered review JSON & formula-safe CSV export | `GET /exports/review?state=&severity=` preserves revision, histories, and inputs; `GET /exports/facts` neutralizes `'=CMD()` | **PASSED** (`test_indian_number_formatting_and_security_edge_cases`) |

### 10.2 Live Shared Supabase Infrastructure Verification Log (`test_shared_live.py` & `check_services.py`)

| Infrastructure Subsystem | Probe / Live Test Executed | Verified Result |
|---|---|---|
| **Supabase PostgreSQL 15** | Schema `marg` (`REVOKE ALL`), `PostGIS 3.3.7`, `pgvector 0.8.2`, `rowsecurity = true` on all 7 tables | **VERIFIED** (`audit_append_only` trigger present in `information_schema.triggers`) |
| **Two-Account RLS Isolation** | Authenticated User B queries User A's project, observation, original PDF, and PostgREST `public.marg_events` | **VERIFIED** (`404` on FastAPI routes; `[]` on direct PostgREST queries) |
| **Private Storage (`marg-private`)** | Direct unauthenticated download blocked (`public = false`, `24 MiB` limit); backend `SERVICE_KEY` upload/fetch succeeds | **VERIFIED** |
| **Leased Worker & Crash Recovery** | `python -m marg.worker` claims `marg.ingestion_jobs`; simulated expired lease reclaimed at `attempt=2` | **VERIFIED** (zero duplicate batch writes) |
| **AI & Analytical Services** | Ollama `768`-d embeddings (`nomic-embed-text`), Gemini API key, Poppler `pdftoppm`, `Docling 2.156.0` + `RapidOCR 3.10.0`, `DuckDB 1.4.3` | **VERIFIED** via `check_services.py` |


### 10.3 Multi-Environment Deployment Footprint & Operational Specifications

| Deployment Artifact | Target Runtime | Provisioned Services & Constraints |
|---|---|---|
| [`compose.yaml`](file:///d:/MARG.io/compose.yaml) | Local Docker (`MARG_MODE=local`) | Nginx SPA (`:8080`, `client_max_body_size 25m`, `proxy_read_timeout 300s`) + FastAPI (`:8000`) + persistent `marg_data:/data` volume + `/health` probe (`10s` interval, `8` retries) |
| [`compose.shared.yaml`](file:///d:/MARG.io/compose.shared.yaml) | Shared Docker (`MARG_MODE=shared`) | Adds standalone `worker` (`python -m marg.worker`), injects Supabase PostgreSQL/Auth/Storage env vars, and optional `--profile ollama` (`nomic-embed-text`, `768` dims) |
| [`render.yaml`](file:///d:/MARG.io/render.yaml) | Render Web (Presentation) | Python `3.12-slim` Docker image (`backend/Dockerfile`) with `Poppler`, `MARG_MODE=local`, `MARG_SEED_DEMO=1`, `MARG_DISABLE_AUTH=1`, `MARG_ENABLE_OCR=0` |
| [`render.shared.yaml`](file:///d:/MARG.io/render.shared.yaml) | Render Shared Python | Runs `uvicorn marg.api:app` with `MARG_MODE=shared`, `MARG_INPROCESS_WORKER=1`, `MARG_SEED_DEMO=1`, `MARG_ENABLE_DEMO_LOGIN=1` wired to external Supabase |
| [`frontend/wrangler.jsonc`](file:///d:/MARG.io/frontend/wrangler.jsonc) | Cloudflare Workers Static Assets | Serves static `./out` export (`4.53 MiB` across `34` chunks) with `"not_found_handling": "single-page-application"` and `NEXT_PUBLIC_API_URL` |

### 10.4 End-to-End Headless Browser & Mobile PWA Acceptance Summary

Verified in headless Chromium (`07_FRONTEND_UI_AUDIT.md`, `08_ANIMATION_AUDIT.md`, `09_MOBILE_PWA_AUDIT.md`, `15_REGRESSION_TEST_REPORT.md`):
- **Public & Narrative Routes (`/`, `/about`, `/working`):** Zero console errors; 121-frame WebP scroll diorama loaded `44` frames cleanly over desktop scroll sweep with `prefers-reduced-motion` toggle verified.
- **Desktop Officer Suite (`1440×900`):** Verified all 15 workspace views including `Overview` KPIs, `Documents` upload + `DprParsingLoader`, `Corridor` MapLibre + deck.gl + Cytoscape graph, `Model3D` Three.js corridor twin (`0` idle re-renders), `Crossings` `U-04` vector SVG + `+Rs. 1,92,000` preview, `Observations` `B-07` Poppler PNG crop, and `Revisions` Rev 1 -> Rev 2 resolution.
- **Mobile PWA (`390×844`):** Verified responsive header layout (`25.34 px` clean gap between brand badge and nav pill, `0` horizontal overflow at `375.2 px <= 390 px`), `FieldWorkspace` offline `IndexedDB` queueing, and officer photo review.
