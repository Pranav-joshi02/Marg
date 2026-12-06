# MARG — Scalability & Sustainability Functioning Documentation (Technical Operations & Architecture Manual)

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**System:** Multi-source Audit & Road Governance (MARG)  
**Criterion:** 03 — Scalability & Sustainability (Engineering & Operations Reference)  
**Scope:** Runtime configuration (`config.py`), 24-page checkpointed batching (`page_batches.py`), distributed leased workers (`worker.py`), dual-mode repository & SQLite/PostgreSQL translation (`repository.py`), PostgreSQL/PostGIS/pgvector/RLS migration (`202612020001_marg.sql`), ephemeral DuckDB analytics & exports (`api.py`), decoupled AI providers (`providers.py`), and Docker/Render/Cloudflare deployment manifests.

---

## 1. Runtime Architecture & Dual-Mode Bootstrap (`config.py`, `api.py`)

MARG operates from a single Python 3.12+ codebase (`backend/marg/`) that binds to either a self-contained local sovereign runtime (`MARG_MODE=local`) or a multi-tenant distributed cloud runtime (`MARG_MODE=shared`). Environment invariants are enforced at module import time in `backend/marg/config.py` so misconfigured deployments fail fast before accepting traffic.

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

### 1.1 Configuration Matrix (`backend/marg/config.py`)

```python
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(os.getenv('MARG_DATA_DIR', '.marg')).resolve()
MODE = os.getenv('MARG_MODE', 'local')
DATABASE = os.getenv('MARG_DATABASE_URL', '')
SUPABASE = os.getenv('SUPABASE_URL', '').rstrip('/')
ANON_KEY = os.getenv('SUPABASE_ANON_KEY', '')
SERVICE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')
BUCKET = 'marg-private'
ORIGINS = [origin.strip().rstrip('/') for origin in os.getenv(
    'MARG_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173'
).split(',') if origin.strip()]
MAX_BYTES = 24 * 1024 * 1024  # 25,165,824 bytes

if MODE not in {'local', 'shared'}:
    raise RuntimeError('MARG_MODE must be local or shared')
if MODE == 'shared' and not all((DATABASE, SUPABASE, ANON_KEY, SERVICE_KEY)):
    raise RuntimeError('Shared mode requires PostgreSQL and Supabase configuration')
```

| Environment Variable | Default | Required Mode | Functional Behavior & Bounds |
| :--- | :--- | :--- | :--- |
| `MARG_MODE` | `local` | Both | Selects `'local'` (SQLite + local `.marg/objects/`) or `'shared'` (PostgreSQL + Supabase Auth/Storage/Realtime) |
| `MARG_DATA_DIR` | `.marg` | Both | Root directory for local SQLite DB, local object store, and `checkpoints/` gzip cache (`/data` in Docker) |
| `MARG_DATABASE_URL` | `""` | `shared` | PostgreSQL DSN consumed by `psycopg.connect(config.DATABASE, connect_timeout=8)` |
| `SUPABASE_URL` | `""` | `shared` | Base URL for `/auth/v1/user` JWT verification and `/storage/v1/object/marg-private` |
| `SUPABASE_ANON_KEY` | `""` | `shared` | Passed as `apikey` header during Supabase `/auth/v1/user` verification |
| `SUPABASE_SERVICE_ROLE_KEY` | `""` | `shared` | Backend-only secret for authenticated `marg-private` Storage object read/write operations |
| `MARG_ENABLE_OCR` | `0` (`1` in Docker) | Both | Enables Docling `2.156.0` + RapidOCR `3.10.0` crop/page candidate generation (`1` = on, `0` = native only) |
| `MARG_INPROCESS_WORKER` | `0` | `shared` | When `'1'` (e.g., `render.shared.yaml`), spawns a daemon thread `marg-inprocess-worker` inside the API process |
| `MARG_DISABLE_AUTH` | `0` | `shared` / Demo | When `'1'`, falls back to `_demo_actor_id()` if no Bearer token is supplied (never used in production) |
| `MARG_SEED_DEMO` | `0` (`1` in Docker/Render) | Both | Seeds the synthetic Western Bypass Corridor demo workspace on startup |
| `OLLAMA_URL` / `OLLAMA_EMBED_MODEL` | `""` | Optional | Enables 768-dimensional semantic clause embeddings via `/api/embed` |
| `MARG_ENABLE_GEMINI` / `GEMINI_API_KEY` / `GEMINI_MODEL` | `0` / `""` | Optional | Enables `/api/v1/help/{topic}` non-engineering UI formatting hints |

### 1.2 Authentication Boundary & Local Fallback (`backend/marg/api.py`)

In `local` mode, `actor()` short-circuits immediately and returns `'local-reviewer'`. In `shared` mode, every protected route depends on `Actor = Annotated[str, Depends(actor)]`:
1. Validates `Authorization: Bearer <token>` header presence (returning `HTTP 401` unless `MARG_DISABLE_AUTH == '1'`).
2. Executes `httpx.get(f'{config.SUPABASE}/auth/v1/user', headers={'apikey': config.ANON_KEY, 'Authorization': authorization}, timeout=8)`.
3. Maps network timeouts or `5xx` upstream responses to `HTTP 503`, invalid/expired JWTs to `HTTP 401`, and valid responses to canonical `str(UUID(result.json()['id']))`.
4. Project authorization (`authorize(project, user, allowed)`) verifies `user in project['members']`, returning `HTTP 404` on non-membership (eliminating cross-tenant ID probing) and `HTTP 403` when the member's role is outside `allowed`.

---

## 2. Checkpointed 24-Page Batching & Recursive Bisection (`page_batches.py`)

Large multi-volume DPR PDFs cannot be parsed monotonically in a single in-memory list because every `pypdf` page inspection, layout run list, residual scan rectangle, and bounding-box coordinate accumulates Python objects. `backend/marg/extraction.py` and `backend/marg/page_batches.py` implement a bounded-memory, deterministic checkpointing engine.

![MARG Scalability Batching and Distributed Worker Architecture](../assets/diagrams/arch_05_scalability_batch_worker.png)

### 2.1 Trigger Conditions & Archive Safety Pre-Checks (`extraction.py`)

Before any PDF reaches `extract_pdf()`, `extract()` enforces archive and file-type validation:
- **Magic-Byte Identification (`identify()`):** Distinguishes `%PDF-`, PNG (`\x89PNG`), JPEG (`\xff\xd8\xff`), TIFF (`II*\x00`/`MM\x00*`), WebP (`RIFF...WEBP`), OOXML/ZIP (`PK\x03\x04`), and plain-text CAD/GIS extensions (`.csv`, `.tsv`, `.txt`, `.json`, `.geojson`, `.kml`, `.gpx`, `.dxf`, `.xml` without null bytes in the first `4,096` bytes).
- **Streaming Zip-Bomb Protection (`safe_zip()`):** Rejects archives exceeding `ARCHIVE_LIMIT = 100` files, nested archives (`depth >= 2`), path traversal (`..`), absolute paths, drive letters (`:`), duplicate case-folded paths, encrypted entries (`flag_bits & 1`), symlinks (`0o120000`), and—critically—enforces a **real-time decompressed byte counter** (`chunk = stream.read(min(65536, remaining + 1))`) capped at `MAX_BYTES = 24 MiB` (`25,165,824` bytes) so forged ZIP header `file_size` fields cannot trigger OOM.
- **Batching Delegation (`extract_pdf()`):**
  1. Encrypted PDFs raise `ValueError('Encrypted PDF requires authorized decryption')`.
  2. If `last is None and len(pdf.pages) > 120`, execution immediately hands off to `extract_batches(source, data, pdf, extract_pdf)`.
  3. If `len(pdf.pages) <= 120` but block emission crosses `ITEM_LIMIT = 40,000`, `extract_pdf()` rolls back the partial page (`del blocks[before:]`, `del records[record_start:]`), clears `blocks` and `records`, and delegates the entire PDF to `extract_batches()`.

### 2.2 Content-Addressed Cache Directory & Invalidation Hash

Inside `extract_batches(source, data, pdf, reader)` (`backend/marg/page_batches.py` lines 16–31):
1. Sets fixed window `size = 24` and computes `total = len(pdf.pages)`.
2. Determines tenant/project namespace `identity = source.get('key', '').split('/')[0] or 'evaluation'`.
3. Computes a cryptographic **code + environment + content signature**:
   - `digest = sha256(data).hexdigest()` (exact PDF byte hash).
   - `versions = [metadata.version('pypdf')]`.
   - `adapters = ('page_batches.py', 'extraction.py', 'cost_register.py', 'curve_register.py', 'pdf_layout.py', 'dimensions.py', 'validation.py')`.
   - `signature = sha256(b''.join(Path(__file__).with_name(name).read_bytes() for name in adapters)).hexdigest()`.
   - `options = [digest, source['role'], os.getenv('MARG_ENABLE_OCR', '0'), versions, shutil.which('pdftoppm'), shutil.which('tesseract'), signature]`.
   - `cache = config.ROOT / 'checkpoints' / sha256(json.dumps([identity, options]).encode()).hexdigest()`.
4. Initializes `source['page_batches'] = []` and resets `source['coverage']` counters (`pages=total, inspected=0, regions=0, unresolved=0, table_rows=0`).

### 2.3 Recursive Window Execution, Header Continuity & Atomic Caching

The inner recursive function `process(first, last)` executes across `range(1, total + 1, 24)`:

```python
def process(first, last):
    nonlocal header
    stamp = sha256(json.dumps(header).encode()).hexdigest()[:16]
    path = cache / f'{first}-{last}-{stamp}.json.gz'
    packet = None
    if path.exists():
        try:
            packet = json.loads(gzip.decompress(path.read_bytes()))
        except (OSError, ValueError, EOFError):
            packet = None
    if packet is None:
        packet = dict(role=source['role'], blocks=[], records=[], status='parsed', diagnostics=[])
        reader(packet, data, pdf=pdf, first=first, last=last, header=header)
        if packet['coverage'].get('overflow') and first < last:
            mid = (first + last) // 2
            process(first, mid)
            process(mid + 1, last)
            return
        blob = gzip.compress(json.dumps(packet, separators=(',', ':')).encode(), mtime=0)
        retry_fields = {'OCR unavailable', 'OCR crop unavailable', 'page extraction error', 'render unavailable'}
        if not packet['coverage'].get('overflow') and not any(b['field'] in retry_fields for b in packet['blocks']):
            tmp = path.with_suffix('.' + uuid4().hex)
            tmp.write_bytes(blob)
            tmp.replace(path)
    else:
        blob = path.read_bytes()
    header = packet.get('continuation_header')
    blobkey = f'{identity}/extraction/{sha256(blob).hexdigest()}.gz'
    put_blob(blobkey, blob, 'application/gzip')
```

Key operational behaviors visible directly in this control flow:
1. **Multi-Page Table Header Continuity (`stamp`):** When a table spans page 24 into page 25, `extract_pdf()` exports `packet['continuation_header']` at the end of batch `[1..24]`. The next batch `[25..48]` incorporates `stamp = sha256(json.dumps(header)).hexdigest()[:16]` into its filename so a change in an earlier batch's trailing table header automatically invalidates downstream batches cleanly.
2. **Binary Recursive Bisection:** If a 24-page window overflows `ITEM_LIMIT = 40,000` while `first < last`, `mid = (first + last) // 2` splits `[first, last]` into `[first, mid]` and `[mid + 1, last]` without writing the incomplete overflowing packet to cache. Even a 1-page overflow (`first == last`) terminates safely and marks `'limit reached'` instead of recursing infinitely.
3. **Transient Error Poisoning Prevention:** Batches containing `'OCR unavailable'`, `'OCR crop unavailable'`, `'page extraction error'`, or `'render unavailable'` are returned for immediate transparency **but never persisted to `checkpoints/`**, guaranteeing automatic retry once Poppler/OCR recovers.
4. **Deterministic Gzip Hashing & `uuid5` Re-Keying:** Compressing with `mtime=0` ensures identical JSON packets produce byte-identical `.gz` blobs and identical SHA-256 `blobkey` paths in `marg-private`. On assembly into `source['blocks']` and `source['records']`, cached block IDs are deterministically salted per upload instance via `str(uuid5(NAMESPACE_URL, source['id'] + '/' + value))`.
5. **Non-Record Block Coalescing:** Raw `'text'`, `'unmapped columns'`, and `'unassigned visual region'` blocks outside structured `records` are grouped by `(base_locator, field)` (`page_batches.py` lines 77–87), reducing workspace JSON size dramatically while preserving uncoalesced bounding boxes inside `{identity}/extraction/{sha256}.gz`.

### 2.4 Worked Walkthrough on `Synthetic_DPR_NH999_Master.pdf` (1,614 Pages)

- Total pages: $1,614$. Batch window: $24$.
- Total top-level windows: $\lceil 1614 / 24 \rceil = 68$ batches (`1–24`, `25–48`, ..., `1585–1608`, `1609–1614`).
- Peak Python heap (`tracemalloc`): **`80.94 MiB`** across all `1,614` pages (`4,183,151` bytes input PDF).
- Total wall-clock extraction time (with Poppler residual scanning): **`173.446 s`** (**`0.107 s/page`**); native extraction (`MARG_ENABLE_OCR=0`): **`95.2 s`** (**`0.059 s/page`**).
- Emitted summary artifacts: **`27,874` blocks/facts**, **`3,305` structured records**, **`90` assets**, validated against **`2,897` checks** in **`0.987 s`** yielding **`16` observations**.

![NH-999 1,614-Page Pipeline Throughput and Memory Profile](../assets/charts/02_nh999_pipeline_throughput.png)

---

## 3. Distributed Leased Worker & Queue Mechanics (`worker.py`, `repository.py`)

### 3.1 Worker Entrypoint & Execution Modes

MARG supports two worker topologies using the exact same `worker.process(job)` implementation:
1. **Dedicated Worker Container(s) (`compose.shared.yaml`):** Runs `command: ["python", "-m", "marg.worker"]`. Fails immediately with `SystemExit('The ingestion worker requires shared mode.')` if `MARG_MODE != 'shared'`. Multiple replicas can run concurrently against the same PostgreSQL cluster.
2. **In-Process Daemon Thread (`render.shared.yaml`):** When `MARG_INPROCESS_WORKER=1`, `POST /uploads` and `GET /jobs/{job_id}` (if `state == 'queued'`) call `_wake_inprocess_worker()`, signaling a singleton daemon thread (`marg-inprocess-worker`) that drains `repo.claim_ingestion()` in a loop and waits up to 30 seconds between wakes.

### 3.2 Atomic Lease Claim (`FOR UPDATE SKIP LOCKED`)

`Repository.claim_ingestion()` (`backend/marg/repository.py` lines 152–163) executes two SQL statements inside a single PostgreSQL transaction (`SET LOCAL search_path TO marg, pg_catalog`):

```sql
-- Step 1: Retire jobs that exhausted all 3 attempts after lease expiry
UPDATE ingestion_jobs
SET state = 'failed',
    result = '{"detail": "Worker lease expired three times."}'
WHERE state = 'running'
  AND lease_until < now()
  AND attempt >= 3;

-- Step 2: Atomically claim 1 eligible queued or expired-lease job
UPDATE ingestion_jobs
SET state = 'running',
    attempt = attempt + 1,
    lease_until = now() + interval '45 minutes'
WHERE id = (
    SELECT id
    FROM ingestion_jobs
    WHERE (
        (state = 'queued' AND available_at <= now())
        OR (state = 'running' AND lease_until < now())
    )
      AND attempt < 3
    ORDER BY available_at, id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
RETURNING id, project_id, actor, payload, attempt;
```

**Why `FOR UPDATE SKIP LOCKED` matters:** Under concurrent polling by $W$ worker pods, PostgreSQL acquires row-level `UPDATE` locks only on unlocked candidate rows and skips rows currently locked by sibling transactions, eliminating lock contention and guaranteeing zero duplicate claims.

### 3.3 Heartbeat Renewal (60 s) & Fenced Commit Protocol

Once `worker.process(job)` acquires a job:
1. Re-verifies RBAC (`authorize(repo.read(project_id), user, EDITOR | {'uploader'})`) to catch role revocations that occurred while the job sat queued.
2. Spawns a daemon heartbeat thread (`worker.py` lines 20–28):
   ```python
   def heartbeat():
       while not stop.wait(60):
           try:
               if not repo.renew_ingestion(job):
                   stop.set()
           except Exception as error:
               log.warning('Lease renewal failed for %s (%s)', job['id'], type(error).__name__)
   ```
3. `repo.renew_ingestion(job)` extends `lease_until = now() + interval '45 minutes'` **only** when `id=? AND attempt=? AND state='running' AND lease_until > now()`.
4. Before extracting each source in `payload['sources']`, `process(job)` checks `if stop.is_set(): raise RuntimeError('Ingestion lease expired')`.
5. Finally, `commit_upload()` invokes `repo.change(project_id, user, 'revision.changed', job=job)`. Inside the `FOR UPDATE` workspace lock, `Repository.change()` executes a **fenced completion update**:
   ```sql
   UPDATE ingestion_jobs
   SET state = 'completed', result = %s, lease_until = NULL
   WHERE id = %s AND attempt = %s AND state = 'running' AND lease_until > now()
   ```
   If `cursor.rowcount != 1`, `RuntimeError('Ingestion lease no longer belongs to the worker')` aborts the entire transaction—guaranteeing a delayed zombie worker can never overwrite a newer worker's committed revision.

### 3.4 Worker Failure & Backoff State Transitions

```
[queued, attempt=0]
   │  claim_ingestion() -> attempt=1, lease_until=+45m
   ▼
[running, attempt=1] ──(heartbeat every 60s renews +45m)──► [completed] (atomic w/ workspace + audit)
   │
   ├──(HTTPException: deterministic error)──► fail_ingestion(retry=False) ──► [failed]
   ├──(Exception: transient error, attempt<3)──► fail_ingestion(retry=True, available_at=+2^attempt s) ──► [queued]
   └──(Worker crash / lease_until < now())──► Reclaimed by next worker (attempt=2, then 3) ──► [failed after 3 expirations]
```

---

## 4. Dual-Mode Repository, PostgreSQL/PostGIS/pgvector Schema & RLS Trust Boundaries

### 4.1 SQLite-to-PostgreSQL Adapter (`backend/marg/repository.py`)

`Repository` abstracts SQLite (`local` mode) and `psycopg` PostgreSQL (`shared` mode) through three disciplined primitives:
- **Scoped Connection Context (`connect()`):** In `shared` mode, executes `SET LOCAL search_path TO marg, pg_catalog` on every connection so unqualified table references (`workspaces`, `audit`, `ingestion_jobs`, `marg_locations`, `marg_clause_index`) resolve strictly to the private `marg` schema while `public.marg_members`, `public.marg_events`, and `extensions.*` are explicitly schema-qualified.
- **Parameter Placeholder Translation (`sql()`):** Translates `?` placeholders to `%s` when `self.pg` is `True`.
- **Serialized Workspace Locking (`change()`):** Uses `BEGIN IMMEDIATE` in SQLite and `SELECT state FROM workspaces WHERE id=%s FOR UPDATE` in PostgreSQL, ensuring lost-update anomalies cannot occur when two officers simultaneously adjudicate observations or upload revisions.

### 4.2 Complete Database DDL & Security Architecture (`202612020001_marg.sql`)

![MARG Database ERD and Multi-Tenant RLS Security Architecture](../assets/diagrams/arch_06_database_erd_security.png)

The migration `supabase/migrations/202612020001_marg.sql` provisions **2 schemas**, **2 extensions**, **7 tables**, **6 secondary indexes**, **1 immutable trigger**, **2 Row-Level Security (RLS) policies**, **1 Realtime publication**, and **1 private Storage bucket**:

```sql
-- 1. Extensions & Private Schema Isolation
create schema if not exists extensions;
create extension if not exists postgis with schema extensions;
create extension if not exists vector with schema extensions;
create schema if not exists marg;
revoke all on schema marg from public, anon, authenticated;

-- 2. Private Transactional Tables (marg schema)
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
```

### 4.3 Append-Only Audit Trigger & Realtime RLS Projections

To guarantee statutory auditability, `marg.audit` is protected at the database engine level against any modification—even by superuser-level application bugs executing `UPDATE`, `DELETE`, or `TRUNCATE`:

```sql
create function marg.keep_audit() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'Audit events are append-only';
end;
$$;
create trigger audit_append_only before update or delete or truncate on marg.audit
for each statement execute function marg.keep_audit();
```

Meanwhile, browser clients subscribe to live project revision updates without exposing `marg.*` tables, via `public.marg_members` and `public.marg_events`:
- `public.marg_members`: `SELECT` granted exclusively to `authenticated` with RLS policy `using (user_id = (select auth.uid()))`.
- `public.marg_events`: Published to `supabase_realtime`, `SELECT` granted exclusively to `authenticated` with RLS policy:
  ```sql
  exists (
    select 1 from public.marg_members member
    where member.project_id = marg_events.project_id
      and member.user_id = (select auth.uid())
  )
  ```
- Every mutating transaction in `Repository.change()` appends a detailed event to `marg.audit` and a lightweight wake event (`project_id, revision, event_type`) to `public.marg_events`, triggering the frontend `ProjectShell` Realtime subscription (`supabase.channel('marg:' + id)`) to reload immediately.

### 4.4 PostGIS Geofencing & Hybrid pgvector/FTS Clause Indexing

- **PostGIS (`marg.marg_locations`):** Stores field task coordinates as `extensions.geography(Point, 4326)` indexed with `GIST`. When a field engineer uploads a geotagged capture, `Repository.distance(project_id, task_id, lon, lat)` computes exact WGS-84 spheroidal surface distance in meters via `extensions.ST_Distance(point, extensions.ST_SetSRID(extensions.ST_MakePoint(?,?),4326)::extensions.geography)`.
- **pgvector + FTS (`marg.marg_clause_index`):** Stores each clause's concatenated `title + locator + text`, a PostgreSQL generated column `fts tsvector generated always as (to_tsvector('simple', content)) stored` (GIN-indexed), and nullable `embedding extensions.vector(768)`. `Repository.clauses()` queries cosine distance (`OPERATOR(extensions.<=>)`) first if an embedding is present and backfills remaining slots up to 25 using `fts @@ plainto_tsquery('simple', ?)` ranked by `ts_rank`.

### 4.5 Private Storage Trust Boundary (`marg-private`)

```sql
insert into storage.buckets (id, name, public, file_size_limit)
values ('marg-private', 'marg-private', false, 25165824)
on conflict (id) do nothing;
```

All object reads/writes flow through `put_blob()` and `get_blob()` in `backend/marg/repository.py`:
- **Shared Mode:** Calls `{SUPABASE}/storage/v1/object/{BUCKET}/{key}` and `/object/authenticated/{BUCKET}/{key}` with `SUPABASE_SERVICE_ROLE_KEY` and a 60-second timeout. Note that `put_blob()` treats `409 Conflict` (duplicate SHA-256 content-addressed upload) as an idempotent success (`response.status_code in (200, 201, 409) or response.status_code == 400 and response.json().get('statusCode') == '409'`).
- **Local Mode:** Writes blobs atomically (`temp.write_bytes(data); temp.replace(path)`) under `.marg/objects/{key}` only if not already present.

---

## 5. Ephemeral DuckDB Analytics, Decoupled AI & Secure Exports

### 5.1 Ephemeral DuckDB OLAP (`GET /api/v1/projects/{project_id}/analytics`)

```python
@app.get(V1 + '/projects/{project_id}/analytics')
def analytics(project_id: str, user: Actor):
    project = authorize(repo.read(project_id), user, READ)
    checks = project['checks']
    try:
        import duckdb
    except ImportError:
        counts = {}
        for check in checks:
            counts[check['outcome']] = counts.get(check['outcome'], 0) + 1
        return {'revision': project['revision'], 'engine': 'python', 'counts': counts, 'total': len(checks)}
    with duckdb.connect() as db:
        db.execute('CREATE TABLE results (outcome VARCHAR)')
        if checks:
            db.executemany('INSERT INTO results VALUES (?)', [(check['outcome'],) for check in checks])
        counts = dict(db.execute('SELECT outcome, count(*) FROM results GROUP BY outcome ORDER BY outcome').fetchall())
    return {'revision': project['revision'], 'engine': 'duckdb', 'counts': counts, 'total': len(checks)}
```

Using `duckdb.connect()` with no file path creates a transient, zero-disk-footprint analytical engine scoped strictly to the HTTP request lifetime, avoiding persistent DuckDB lock conflicts across multi-worker processes while keeping analytical latency sub-millisecond.

### 5.2 Isolated AI Providers (`backend/marg/providers.py`)

- **`embed(text)` (Ollama):** Calls `POST {OLLAMA_URL}/api/embed` (`timeout=30`, `truncate=True`). Strictly validates that `payload['embeddings'][0]` has **exact length 768** and contains only finite numbers (`-sys.float_info.max <= value <= sys.float_info.max`). Returns `None` immediately when `OLLAMA_URL` or `OLLAMA_EMBED_MODEL` is unset.
- **`format_hint(question)` (Gemini):** Requires `GEMINI_API_KEY`, `GEMINI_MODEL`, and `MARG_ENABLE_GEMINI == '1'`. Accepts only `'mapping'` or `'proof'` keys. Uses an in-memory 300-second TTL cache (`_HELP_CACHE[(model, question)]`) and retries HTTP `429`/`503` up to 3 attempts with `0.5 * (2 ** attempt)` s backoff (`0.5 s`, `1.0 s`). Any failure raises an exception caught by `/help/{topic}` and mapped cleanly to `HTTP 503 'Optional AI help is unavailable.'`.

### 5.3 Formula-Safe CSV & JSON Review Pack Exports (`api.py`)

```python
def csv_safe(value):
    text = str(value if value is not None else '')
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text
```

- `GET /api/v1/projects/{project_id}/exports/facts`: Streams UTF-8-SIG CSV (`facts-r{revision}.csv`) with columns `['revision', 'key', 'raw', 'value', 'unit', 'status', 'asset', 'source_name', 'source', 'locator']`, passing every cell through `csv_safe()` to neutralize spreadsheet formula injection (`=CMD()`, `+1+1`, `-2+3`, `@SUM`).
- `GET /api/v1/projects/{project_id}/exports/review`: Emits `review-r{revision}.json` containing project metadata, filters (`state`, `severity`, `asset`), sanitized source inventory (`public_source()`), matching `observations` (with full decision history), and deterministic `checks`.

---

## 6. Operational UI Workflows Supporting Scale & Governance

Four workspace views expose the underlying scalability, lineage, and governance controls directly to appraisal officers and administrators:

1. **Overview Dashboard (`frontend/src/overview.tsx`):** Consumes `GET /api/v1/projects/{id}?summary=true` (omitting heavy full observation/fact arrays until drilled down) to display KPI cards, source coverage diagnostics, and the corridor alignment canvas.

![MARG Overview Dashboard](../assets/screenshots/02-overview-dashboard.png)

2. **Data Explorer (`frontend/src/review.tsx`):** Queries server-side paginated `GET /api/v1/projects/{id}/facts?offset=...&limit=100` (50 rows/page in UI, filtered by `q`, `asset`, `source`, `key`, `role`, `evidence_only`) so multi-thousand-fact DPRs like NH-999 (`27,874` blocks) browse smoothly without browser DOM freezes.

![Paginated Data Explorer](../assets/screenshots/13-data-explorer.png)

3. **Revisions Lineage (`frontend/src/modules.tsx`):** Fetches `GET /api/v1/projects/{id}/revisions/{number}` to display snapshot source counts, added/replaced sources, and the exact diff of `changed_checks`.

![Revisions Lineage View](../assets/screenshots/10-revisions-lineage.png)

4. **Standards & Rules (`frontend/src/modules.tsx`):** Allows `owner`/`expert` roles to register clauses (indexed into `marg.marg_clause_index`), draft internal rules, activate gated rules with written justification (`POST /rules/{id}/approve`), and run hybrid vector + FTS searches (`GET /clauses?q=...&semantic=true`).

![Standards and Rules Registry](../assets/screenshots/12-rules-and-standards.png)

---

## 7. Multi-Environment Deployment Blueprints & Commands

### 7.1 Local Sovereign Stack (`compose.yaml`)

```yaml
services:
  frontend:
    build: { context: ./frontend }
    depends_on:
      backend: { condition: service_healthy }
    ports: ["${MARG_BIND_ADDRESS:-127.0.0.1}:${MARG_WEB_PORT:-8080}:8080"]
  backend:
    build: { context: ./backend }
    environment:
      MARG_MODE: local
      MARG_SEED_DEMO: "${MARG_SEED_DEMO:-1}"
      MARG_ENABLE_OCR: "${MARG_ENABLE_OCR:-1}"
      MARG_ENABLE_GEMINI: "${MARG_ENABLE_GEMINI:-0}"
    volumes: ["marg_data:/data"]
```

Launch command:
```powershell
docker compose up --build -d
```

### 7.2 Shared Production Cluster (`compose.shared.yaml`)

Extends `compose.yaml` with PostgreSQL/Supabase credentials (`&supabase` anchor), sets `MARG_MODE=shared`, builds `marg-shared-backend:local`, injects `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` at frontend static build time, and launches a dedicated `worker` service running `python -m marg.worker`:

```powershell
docker compose -f compose.yaml -f compose.shared.yaml --env-file .env.shared up --build -d --scale worker=3
```

### 7.3 Free-Tier PaaS & Edge Hosting (`render.shared.yaml`, `render.yaml`, `frontend/wrangler.jsonc`)

- **Render Shared API (`render.shared.yaml`):** Runs `uvicorn marg.api:app --host 0.0.0.0 --port $PORT` on Python `3.12.10` with `MARG_MODE=shared`, `MARG_INPROCESS_WORKER=1`, `MARG_ENABLE_OCR=0` (keeping free-tier memory under 512 MiB by disabling heavy Docling/RapidOCR weights while preserving 100% native PDF extraction).
- **Render Presentation Sandbox (`render.yaml`):** Runs `backend/Dockerfile` in `MARG_MODE=local`, `MARG_DISABLE_AUTH=1`, `MARG_DATA_DIR=/data/presentation` for isolated zero-auth demos.
- **Cloudflare Workers Static Edge (`frontend/wrangler.jsonc`):** Deploys `frontend/out` globally with `"not_found_handling": "single-page-application"`, serving `https://marg.24070579.workers.dev/` at edge latency with zero origin compute overhead.

### 7.4 Container Definitions & Nginx Reverse-Proxy Configuration

1. **Backend Container (`backend/Dockerfile`):**
```dockerfile
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MARG_DATA_DIR=/data \
    XDG_CACHE_HOME=/data/cache
WORKDIR /app
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    set -eu; \
    apt-get update; \
    apt-get install -y --no-install-recommends poppler-utils tesseract-ocr tesseract-ocr-eng; \
    groupadd --gid 10001 marg; \
    useradd --uid 10001 --gid marg --create-home marg; \
    install -d -o marg -g marg /data /data/cache
COPY requirements.txt ./
RUN --mount=type=bind,from=ghcr.io/astral-sh/uv:latest,source=/uv,target=/usr/local/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    UV_SYSTEM_PYTHON=1 UV_LINK_MODE=copy uv pip install -r requirements.txt
COPY marg ./marg
USER marg
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "marg.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

2. **Frontend Nginx Reverse-Proxy (`frontend/nginx.conf`):**
```nginx
server {
    listen 8080;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;
    client_max_body_size 25m;

    resolver 127.0.0.11 valid=10s ipv6=off;
    set $marg_backend http://backend:8000;

    location /api/ {
        proxy_pass $marg_backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }

    location /_next/static/ {
        try_files $uri =404;
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    location ~ ^/(?:index\.html|sw\.js|manifest\.webmanifest)$ {
        try_files $uri =404;
        add_header Cache-Control "no-cache";
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

Notice the critical operational alignments in `nginx.conf`:
- `client_max_body_size 25m` matches the backend `24 MiB` (`25,165,824` bytes) multipart payload cap plus multipart boundary headers.
- `resolver 127.0.0.11 valid=10s` with a runtime variable (`set $marg_backend`) prevents Nginx from caching a stale Docker container IP when `backend` restarts.
- `proxy_read_timeout 300s` accommodates synchronous local-mode multi-volume extractions while `Cache-Control: no-cache` on `index.html`, `sw.js`, and `manifest.webmanifest` ensures PWA updates propagate immediately alongside 1-year `immutable` caching for hashed `/_next/static/` chunks.

---

## 8. Incremental Revision Deduplication & API Contract Reference

### 8.1 Incremental Fact Retention & `check_results` Deduplication (`backend/marg/validation.py`)

To prevent revision re-checks from scaling linearly with unmodified DPR volumes, `revision(project, changed)` in `backend/marg/validation.py` (lines 457–515) implements three-level deduplication:

1. **No-Op Policy + Source Short-Circuit:** Computes `policy = sha256(json.dumps([project['manifest'], [r for r in project['rules'] if r['state'] == 'active']], sort_keys=True).encode()).hexdigest()`. If `same_sources` is `True` (identical `NORMALIZATION_VERSION` and unchanged `project['active']` source list) and `prior.get('policy') == policy`, it skips `evaluate()` completely, reuses `result_set`, sets `changed_checks = 0`, and updates revision metadata in $O(\text{checks})$ memory copy.
2. **Incremental Fact Retention:** When `changed` source IDs are supplied (e.g., replacing one GAD sheet via `supersedes`), facts belonging to unmodified active sources are retained directly (`retained = (f for f in project['facts'] if f['source'] not in invalidated)`) rather than re-normalizing the entire package.
3. **SHA-256 Proof Fingerprinting & Historical Snapshot Reconstruction (`revision_checks()`):**
   ```python
   proof = [check['rule_version'], check['category'], check['outcome'],
            check['trace'], [i['id'] for i in check['inputs']]]
   check['fingerprint'] = sha256(json.dumps(proof).encode()).hexdigest()
   check['changed'] = not compatible or old is None or old['fingerprint'] != check['fingerprint']
   check['id'] = uid() if check['changed'] else old['id']
   if check['changed']:
       results[check['id']] = check.copy()
   ```
   Only changed checks are stored in `project['check_results']`; unchanged checks reuse their prior UUID (`old['id']`) and dictionary reference. When `GET /api/v1/projects/{id}/revisions/{number}` is queried, `revision_checks(project, snapshot)` reconstructs the exact revision view from `base['result_ids']` without duplicating unchanged check JSON across every revision snapshot.

### 8.2 Complete REST API Scalability & Governance Contract (`backend/marg/api.py`)

| Method & Route (`V1 = /api/v1`) | Role Scope | Sync / Async Behavior | Payload / Pagination Controls |
| :--- | :--- | :--- | :--- |
| `GET /health` | Public | Sync | Returns liveness status for Docker/Render probes |
| `POST /api/v1/auth/demo-session` | Public (if `MARG_ENABLE_DEMO_LOGIN=1`) | Sync | Provisions/returns isolated demo Supabase Auth session tokens |
| `GET /api/v1/projects` | Authenticated | Sync | Filters projects via `state::jsonb->'members'->>? IS NOT NULL` in PostgreSQL |
| `POST /api/v1/projects` | Authenticated | Sync | Creates project, inserts `public.marg_members` row & PostGIS `marg_locations` |
| `GET /api/v1/projects/{id}?summary=true` | `READ` | Sync | Strips heavy arrays when `summary=true`; trims `facts`, `blocks`, `records` for SPA overview |
| `POST /api/v1/projects/{id}/uploads` | `EDITOR \| {'uploader'}` | Async (`202`) in `shared`; Sync (`201`) in `local` | 1–20 files, `MAX_BYTES = 24 MiB` cumulative cap; `supersedes` takes 1 file |
| `GET /api/v1/projects/{id}/jobs/{job_id}` | `READ` | Sync poll (2 s UI interval) | Returns `{id, state, attempt, result}`; wakes in-process worker if `queued` |
| `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}` | `READ` | Sync blob fetch | Retrieves gzipped 24-page batch evidence JSON from `marg-private` |
| `GET /api/v1/projects/{id}/facts` | `READ` | Sync paginated | `offset`, `limit` (default `100`), `q`, `asset`, `source`, `key`, `role`, `evidence_only` |
| `GET /api/v1/projects/{id}/sources/{sid}/evidence` | `READ` | Sync paginated | Filters by `offset`, `block`, `unresolved`; `preview` renders `460×650` PNG crop |
| `POST /api/v1/projects/{id}/validation-runs` | `EDITOR` | Sync (`FOR UPDATE` lock) | Re-evaluates active rules and records revision snapshot |
| `GET /api/v1/projects/{id}/revisions/{number}` | `READ` | Sync | Reconstructs `revision_checks(project, snapshot)` |
| `POST /api/v1/projects/{id}/clauses` | `owner \| expert` | Sync + optional Ollama embed | Indexes into `marg.marg_clause_index` (`tsvector` GIN + `vector(768)`) |
| `GET /api/v1/projects/{id}/clauses` | `READ` | Sync | Hybrid pgvector `<=>` + `ts_rank` fallback (`LIMIT 25`) |
| `POST /api/v1/projects/{id}/rules` & `.../approve` | `owner \| expert` | Sync (`409` if unapproved minimum) | Approves draft rule with `reason` and triggers validation re-run |
| `POST /api/v1/projects/{id}/field-tasks/{tid}/evidence` | `EDITOR \| {'field'}` | Sync + PostGIS `ST_Distance` | Evaluates GPS accuracy & target radius -> `within \| outside \| uncertain \| unverified` |
| `GET /api/v1/projects/{id}/analytics` | `READ` | Sync ephemeral DuckDB | Runs `duckdb.connect()` in-memory `GROUP BY outcome` with Python fallback |
| `GET /api/v1/projects/{id}/exports/{kind}` | `READ` | Sync streaming | `facts` -> `csv_safe()` UTF-8-SIG CSV; `review` -> JSON review pack |
| `GET /api/v1/projects/{id}/events` | `EDITOR \| {'auditor'}` | Sync | Returns latest 250 immutable events from `marg.audit` (`ORDER BY seq DESC`) |
| `GET /api/v1/help/{topic}` | Authenticated | Sync cached (`300 s` TTL) | Whitelisted `'mapping'` or `'proof'` non-engineering hints via Gemini (`503` if disabled) |

### 8.3 Live PostgreSQL Verification SQL Inspection Queries

Database administrators auditing a live shared deployment can verify all schema, RLS, index, and trigger invariants directly with the following read-only SQL checks:

```sql
-- 1. Verify RLS is enabled on all 7 MARG tables
SELECT schemaname, tablename, rowsecurity
FROM pg_tables
WHERE schemaname IN ('marg', 'public')
  AND (schemaname = 'marg' OR tablename LIKE 'marg_%')
ORDER BY schemaname, tablename;

-- 2. Verify zero privileges for anon and SELECT-only on public projections for authenticated
SELECT table_schema, table_name, grantee, privilege_type
FROM information_schema.role_table_grants
WHERE (table_schema = 'marg' OR table_name LIKE 'marg_%')
  AND grantee IN ('anon', 'authenticated')
ORDER BY grantee, table_schema, table_name;

-- 3. Verify immutable audit_append_only trigger and supabase_realtime publication
SELECT trigger_schema, trigger_name, event_manipulation, action_timing
FROM information_schema.triggers
WHERE event_object_schema = 'marg' AND event_object_table = 'audit';

SELECT pubname, schemaname, tablename
FROM pg_publication_tables
WHERE pubname = 'supabase_realtime' AND tablename = 'marg_events';

-- 4. Inspect active ingestion job leases and stalled attempts
SELECT id, project_id, state, attempt, available_at, lease_until,
       now() - lease_until AS overdue_by
FROM marg.ingestion_jobs
WHERE state IN ('queued', 'running')
ORDER BY available_at ASC;
```

---

## 9. End-to-End Verification Runbook & Failure-Mode Matrix

### 8.1 Service Health & Regression Verification Commands

| Verification Target | Command | Expected Verified Output |
| :--- | :--- | :--- |
| **Backend Unit & Workflow Suite** | `pytest backend/tests` | **47 / 47 passed** (`39` in `test_workflow.py`, `8` in `test_providers.py`) in `~45.80 s` |
| **Live Infrastructure Probe** | `python -m marg.check_services` | Verifies PostgreSQL, PostGIS `3.3.7`, pgvector `0.8.2`, Supabase Storage, Auth, Realtime, Ollama, Gemini, Poppler, Docling, DuckDB |
| **Parsing Precision/Recall Harness** | `python -m marg.evaluate_parsing` | Verifies `sample_gad.pdf` (`6/6`), `schedule.pdf` (`2/2`), `drawing.pdf` (`1/1`), `corrected-drawing.pdf` (`1/1`), `mixed-report.pdf` (`0` unflagged misses), `scanned-drawing.pdf` (`0` unflagged misses) |
| **NH-48E 1,608-Page Ground-Truth Regression** | `python docs/hackathon-dossier/06_evaluator_testing_kit/generator/run_all.py` | Rebuilds 7-volume 1,608-page NH-48E DPR (`seed=20261206`) with `0` sparse pages and `103` ground-truth defects (`19` Critical, `69` Major, `11` Minor, `4` Advisory) |
| **Frontend Static Build & Audit** | `cd frontend && npm run build && npm audit --omit=dev` | Turbopack compile `874 ms`, TypeScript `3.5 s`, export `174 ms`, `34` chunks (`4,750,716` B), `0` vulnerabilities |

### 8.2 Operational Runbook & Failure Recovery Matrix

| Incident / Symptom | Root Cause Indicator | Diagnostic Check | Operator Remediation |
| :--- | :--- | :--- | :--- |
| **Job stuck in `running` after worker crash** | Worker container killed before `commit_upload()` or `fail_ingestion()` | `SELECT id, attempt, lease_until FROM marg.ingestion_jobs WHERE state='running';` | Automatic: waits up to 45m lease expiry, then reclaimed by healthy worker (`attempt < 3`) and resumes from `.json.gz` checkpoints in `.marg/checkpoints/` |
| **Job transitions to `failed` with `"Worker lease expired three times."`** | Pathological PDF or insufficient container RAM causing 3 consecutive lease expirations | Inspect worker logs for job ID; test PDF locally with `MARG_ENABLE_OCR=0` | Split oversized/corrupt PDF volume or scale worker RAM; retry upload without corrupt page |
| **Upload rejected with `HTTP 413`** | Combined multipart batch exceeds `MAX_BYTES` (`25,165,824` B / 24 MiB) | Check `Content-Length` and individual volume sizes | Upload multi-volume DPRs across sequential batches (up to 20 files / 24 MiB per request) |
| **Clause semantic search returns lexical results only** | `OLLAMA_URL` unset/unreachable when clause was inserted (`embedding IS NULL`) | `SELECT count(*) FROM marg.marg_clause_index WHERE embedding IS NULL;` | Restore Ollama connectivity (`OLLAMA_EMBED_MODEL`) and backfill embeddings; FTS (`marg_clause_fts`) continues serving queries transparently |
| **`HTTP 503` on `/api/v1/help/{topic}`** | `MARG_ENABLE_GEMINI=0`, invalid key, or Gemini API `429`/`503` | Inspect `MARG_ENABLE_GEMINI` and `GEMINI_MODEL` env vars | Non-critical: core DPR ingestion, validation, 3D twin, and exports remain 100% operational |
| **PostgreSQL error `'Audit events are append-only'`** | Script or operator attempted `UPDATE`, `DELETE`, or `TRUNCATE` on `marg.audit` | Trigger `audit_append_only` fired as designed | Expected security invariant; append a corrective audit event or archive rather than mutating history |

### 9.3 Worked Capacity Sizing & Configuration Tuning Guide

When provisioning MARG for a regional or national NHAI appraisal workload, operators tune four levers—`worker` replica count, `MARG_ENABLE_OCR`, `MARG_INPROCESS_WORKER`, and `MARG_DATA_DIR` volume sizing—against observed empirical throughput:

1. **Worked Worker Replica Sizing (Peak Batch Ingestion):**
   - Suppose an NHAI appraisal cycle ingests **120 multi-volume DPR packages** during a 4-hour submission window (`14,400 s`), averaging `1,614` pages per package (`Synthetic_DPR_NH999_Master.pdf` baseline).
   - **Native + Poppler Residual Scan (`173.446 s` extract + `0.987 s` validate = `174.433 s`/package):**
     $$\text{Packages per worker in 4 hours} = \left\lfloor \frac{14,400}{174.433} \right\rfloor = 82\text{ packages}$$
     Therefore, **2 worker containers** (`docker compose ... --scale worker=2`) deliver `164` packages in 4 hours with **~162 MiB** combined Python `tracemalloc` heap (`80.94 MiB` × 2) and ~`200 MiB` combined RSS.
   - **Pure Native Mode (`MARG_ENABLE_OCR=0`, `95.2 s` extract + `0.987 s` validate = `96.187 s`/package):**
     $$\text{Packages per worker in 4 hours} = \left\lfloor \frac{14,400}{96.187} \right\rfloor = 149\text{ packages}$$
     A **single worker container** handles the entire 120-package burst within 3.2 hours while maintaining < 200 MiB RSS.
2. **Checkpoint Disk Provisioning (`MARG_DATA_DIR/checkpoints`):**
   - Each 24-page compressed batch (`{first}-{last}-{stamp}.json.gz`) averages ~`30 KiB` (`~2.0 MiB` per 68-batch 1,614-page DPR).
   - Provisioning **10 GiB** for `/data/checkpoints` caches >`5,000` full 1,600-page DPR extraction trees locally across workers, while `marg-private` object storage holds canonical immutable copies across all stateless worker restarts.
3. **Free-Tier vs. Dedicated-Worker Tradeoff:**
   - **Free-Tier PaaS (`render.shared.yaml`):** Sets `MARG_INPROCESS_WORKER=1` and `MARG_ENABLE_OCR=0` so a single 512 MiB web container runs both FastAPI and the leased worker thread without spawning RapidOCR weight allocations (`21.212 s/page` on scans).
   - **Enterprise Cluster (`compose.shared.yaml`):** Sets `MARG_INPROCESS_WORKER=0` on the API container and scales dedicated `worker` containers (`MARG_ENABLE_OCR=1`) horizontally against PostgreSQL `FOR UPDATE SKIP LOCKED`, isolating HTTP p95 latency from CPU-heavy Poppler/Docling extraction bursts.
