# Functionality (i): Automated Information Extraction — Functioning Documentation & Technical Reference

> **System:** `MARG` (Multi-source Audit & Road Governance) · **Subsystem:** Automated Multi-Format DPR Extraction, Visual Coverage Accounting & Officer Disposition API  
> **Primary Backend Modules:** [`extraction.py`](file:///d:/MARG.io/backend/marg/extraction.py) (`564 L`), [`pdf_layout.py`](file:///d:/MARG.io/backend/marg/pdf_layout.py) (`134 L`), [`dimensions.py`](file:///d:/MARG.io/backend/marg/dimensions.py) (`69 L`), [`workbook.py`](file:///d:/MARG.io/backend/marg/workbook.py) (`46 L`), [`cost_register.py`](file:///d:/MARG.io/backend/marg/cost_register.py) (`84 L`), [`curve_register.py`](file:///d:/MARG.io/backend/marg/curve_register.py) (`49 L`), [`page_batches.py`](file:///d:/MARG.io/backend/marg/page_batches.py) (`94 L`), [`evaluate_parsing.py`](file:///d:/MARG.io/backend/marg/evaluate_parsing.py) (`72 L`), [`worker.py`](file:///d:/MARG.io/backend/marg/worker.py) (`63 L`), [`api.py`](file:///d:/MARG.io/backend/marg/api.py)  
> **Primary Frontend Modules:** [`modules.tsx`](file:///d:/MARG.io/frontend/src/modules.tsx), [`review.tsx`](file:///d:/MARG.io/frontend/src/review.tsx), [`dpr-parsing-loader.tsx`](file:///d:/MARG.io/frontend/src/components/dpr-parsing-loader.tsx)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. Module Architecture & Runtime Entry Points

MARG's Automated Information Extraction subsystem is implemented as a deterministic, stateless functional pipeline inside `backend/marg/` orchestrated by two entry points depending on deployment mode (`config.MODE`):
- **Synchronous Local Execution (`MARG_MODE=local`):** `POST /api/v1/projects/{project_id}/uploads` calls `extraction.extract(name, data, source_role, project_id)` inline and persists sources atomically into SQLite via `commit_upload()`.
- **Asynchronous Leased Worker Execution (`MARG_MODE=shared`):** `POST /api/v1/projects/{project_id}/uploads` writes raw bytes to Supabase Storage (`marg-private` bucket under `{project_id}/sources/{sha256}`), enqueues a job in `marg.ingestion_jobs` returning **`HTTP 202 Accepted`** (`{"job_id": "...", "state": "queued"}`), and wakes either an external `python -m marg.worker` process or the optional in-process worker thread (`MARG_INPROCESS_WORKER=1`).

![Extraction Pipeline Architecture](../../assets/diagrams/arch_08_extraction_pipeline.png)

### 1.1 Module Inventory & Exact Responsibilities

| Module Path | Lines | Public Symbols | Primary Functional Responsibility |
|---|---:|---|---|
| `backend/marg/extraction.py` | 564 | `identify`, `safe_zip`, `clean_key`, `geo_features`, `unpack_rows`, `text_rows`, `OcrUnavailable`, `ocr`, `extract_pdf`, `extract`, `infer_role` | Magic-byte classification, archive sandboxing, 7 format dispatchers, PDF orchestration, selective crop/batch Tesseract OCR |
| `backend/marg/pdf_layout.py` | 134 | `previews`, `inspect_layout`, `residuals`, `table_rows` | Bounded 8-page Poppler `pdftoppm` rendering, `pypdf` CTM text & `/Image` XObject visitor, $32\times32$ visual ink residual BFS, strict table alignment & continuation |
| `backend/marg/dimensions.py` | 69 | `page_content` | Vector path (`m`, `l`, `S/s/B`) state machine, vertical witness-line indexing, horizontal dimension-line & label association, context stroke capture |
| `backend/marg/workbook.py` | 46 | `read_workbook`, `sheet_rows`, `MAIN`, `REL`, `PKG` | `defusedxml` OOXML parser (`xl/workbook.xml`, `sharedStrings.xml`, worksheet cells), external relationship filtering, formula string preservation |
| `backend/marg/cost_register.py` | 84 | `cost_records`, `LABELS`, `MONEY` | Native PDF BOQ table (`row..amount`), Rate Analysis summary, 5-column Rate Component sub-tables, `Doc. No. ... Rev` stamps, Western & Indian comma `Decimal` validation |
| `backend/marg/curve_register.py` | 49 | `curve_records`, `COLUMNS`, `PLAN`, `NUMBER` | 12-column horizontal curve schedule extractor, drawing plan annotation regex matcher (`HC-01 R=... Ls=... e=... PI ...`), revision stamp capture |
| `backend/marg/page_batches.py` | 94 | `extract_batches` | 24-page checkpointed batching for PDFs $> 120$ pages, deterministic cache keying, recursive binary split on `40,000`-block overflow, gzipped blob storage & workspace compaction |
| `backend/marg/evaluate_parsing.py` | 72 | `overlap`, `measure`, `main` | IoU ($\ge 0.5$) region scorer, automatic precision/recall evaluator, silent-miss detector against `labels.json` manifests |
| `backend/marg/worker.py` | 63 | `process`, `main` | `FOR UPDATE SKIP LOCKED` job claimant, 45-minute lease with 60-second daemon heartbeat renewal, bounded 3-attempt exponential backoff |
| `backend/marg/config.py` | 20 | `ROOT`, `MODE`, `DATABASE`, `SUPABASE`, `BUCKET`, `MAX_BYTES` | Environment bootstrap (`MAX_BYTES = 24 * 1024 * 1024` = `25,165,824` bytes) |

---

## 2. Ingestion API, Deduplication & Worker Lease Protocol

### 2.1 Upload Endpoint Contract (`POST /api/v1/projects/{project_id}/uploads`)

Defined in `backend/marg/api.py` (`L420-L448`), the upload route enforces strict role-based authorization, payload budgets, and replacement invariants before any parser runs:

- **Authorized Roles (`api.py:L423`):** `EDITOR | {'uploader'}` where `EDITOR = {'owner', 'officer'}`. Any other role (`expert`, `committee`, `auditor`, `field`) receives `HTTP 403`.
- **Form Parameters:**
  - `files`: `list[UploadFile]` (`1 <= len(files) <= 20`). When `supersedes` is provided, `len(files)` must equal `1` (`HTTP 422` otherwise).
  - `role`: `Literal['auto', 'schedule', 'report', 'drawing', 'boq', 'alignment', 'other']` (default `'auto'`).
  - `supersedes`: `str | None` — ID of an active top-level source to replace (`HTTP 409` if inactive or nested child of a ZIP).
- **Combined Upload Budget:** Reads each stream sequentially against `budget = config.MAX_BYTES` (`25,165,824` bytes / `24 MiB`). Exceeding `budget` aborts immediately with **`HTTP 413: Upload exceeds the 24 MiB combined limit.`**
- **Filename Sanitization:** `PurePosixPath((file.filename or 'unknown').replace('\\', '/')).name[:240]` strips directory prefixes and truncates filenames to 240 characters.
- **Role Inference (`infer_role(name, fallback='other')`, `extraction.py:L559-L564`):** When `role == 'auto'` (and not superseding), matches case-insensitive filename substrings:
  - `'schedule'` $\rightarrow$ `'schedule'`
  - `'drawing'` or `'gad'` $\rightarrow$ `'drawing'`
  - `'report'` or `'dpr'` $\rightarrow$ `'report'`
  - `'boq'` or `'estimate'` $\rightarrow$ `'boq'`
  - `'alignment'` or `'geojson'` $\rightarrow$ `'alignment'`
  - fallback $\rightarrow$ `'other'` (or `'other'` during `extract()` ZIP recursion if unmatched).

### 2.2 Shared-Mode Ingestion Job Lifecycle (`worker.py` & `repository.py`)

In `shared` mode, `api.py` writes raw bytes via `put_blob()` and inserts a row into `marg.ingestion_jobs` (`supabase/migrations/202612020001_marg.sql:L19-L31`):

```sql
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

![Scalability Batch Worker & Lease Protocol](../../assets/diagrams/arch_05_scalability_batch_worker.png)

The worker executes a crash-safe lease state machine (`repository.py:L152-L179`, `worker.py:L14-L60`):
1. **Expired-Lease Dead-Lettering:** `claim_ingestion()` first marks any stale running job with `lease_until < now() AND attempt >= 3` as `state='failed'` (`"Worker lease expired three times."`).
2. **Atomic Job Claim (`SKIP LOCKED`):** Selects the oldest job where `(state='queued' AND available_at <= now() OR state='running' AND lease_until < now()) AND attempt < 3`, atomically increments `attempt = attempt + 1`, sets `state='running'`, and grants `lease_until = now() + interval '45 minutes'`.
3. **60-Second Heartbeat Thread:** `worker.process(job)` spawns a daemon thread (`stop.wait(60)`) calling `repo.renew_ingestion(job)` (`UPDATE ... SET lease_until = now() + interval '45 minutes' WHERE id=? AND attempt=? AND state='running' AND lease_until > now()`). If renewal returns `rowcount == 0`, `stop.set()` signals cancellation before `commit_upload()`.
4. **Atomic Lease-Checked Commit (`repository.py:L90-L95`):** `commit_upload()` runs inside `repo.change(project_id, user, 'revision.changed', job=job)`, which acquires `SELECT state FROM workspaces WHERE id=%s FOR UPDATE` and verifies `UPDATE ingestion_jobs SET state='completed', ... WHERE id=%s AND attempt=%s AND state='running' AND lease_until > now()`. If `rowcount != 1`, the transaction rolls back (`RuntimeError('Ingestion lease no longer belongs to the worker')`).
5. **Retry Backoff:** Non-`HTTPException` transient failures call `fail_ingestion(job, message, retry=True)`, re-queuing with `available_at = now() + make_interval(secs => 2 ** attempt)` (2s, 4s) for `attempt < 3`, whereas validation `HTTPException` errors immediately mark `state='failed'` (`retry=False`).

### 2.3 Upload Commit & Source Supersession (`commit_upload`, `api.py:L451-L483`)

- **Guard against Unparseable Replacement:** If `supersedes` is specified and `incoming[0]['status'] in {'failed', 'quarantined', 'unsupported'}`, `commit_upload()` rejects replacement with **`HTTP 422`** so an active source cannot be replaced by corrupt data.
- **Descendant Cascade:** Replacing a top-level ZIP archive recursively adds all child sources (`source['parent'] in removed`) to `removed` and filters them from `project['active']`.
- **Content Deduplication:** Top-level non-superseding uploads skip any `(name, role, sha256)` tuple already present in `project['active']` (along with its ZIP children), avoiding redundant revision bumps.
- **Revision Trigger:** Whenever `new_ids` is non-empty, `revision(project, new_ids)` runs incremental fact normalization and deterministic check re-evaluation.

### 2.4 Exact HTTP Request & Response Payloads

#### Shared-Mode Asynchronous Upload (`HTTP 202 Accepted`)
```http
POST /api/v1/projects/7e4a.../uploads HTTP/1.1
Authorization: Bearer <supabase_jwt>
Content-Type: multipart/form-data; boundary=----MARGBoundary

------MARGBoundary
Content-Disposition: form-data; name="role"

auto
------MARGBoundary
Content-Disposition: form-data; name="files"; filename="NH999_Vol_IV_BOQ.pdf"
Content-Type: application/pdf
<binary PDF payload>
------MARGBoundary--
```
```json
HTTP/1.1 202 Accepted
X-Request-ID: 4a9e67bc-1b3a-4c9a-9f11-8b2d03e12c44
Cache-Control: private, no-store
X-Content-Type-Options: nosniff

{
  "job_id": "8c51d2a0-4119-40be-a11d-9214f55a0e12",
  "state": "queued"
}
```

#### Job Polling (`GET /api/v1/projects/{project_id}/jobs/{job_id}`)
```json
// While running (worker lease active):
{
  "id": "8c51d2a0-4119-40be-a11d-9214f55a0e12",
  "state": "running",
  "attempt": 1,
  "result": null
}

// On completion (after atomic lease check):
{
  "id": "8c51d2a0-4119-40be-a11d-9214f55a0e12",
  "state": "completed",
  "attempt": 1,
  "result": {
    "revision": 3,
    "sources": [
      {
        "id": "a29c1140-...",
        "name": "NH999_Vol_IV_BOQ.pdf",
        "role": "boq",
        "sha256": "da06b398...",
        "bytes": 4183151,
        "mime": "application/pdf",
        "status": "partial",
        "adapter": ".pdf",
        "evidence_count": 27874,
        "page_batches": [{"first": 1, "last": 24, "inspected": 24, "blocks": 412}],
        "coverage": {"pages": 1614, "inspected": 1614, "regions": 32370, "unresolved": 3228, "table_rows": 3305}
      }
    ]
  }
}
```

---

## 3. Magic-Byte Dispatch & Format Adapter Specifications

### 3.1 `identify(name, data)` & `extract()` Dispatch State Machine

```mermaid
flowchart TD
    Start["extract(name, data, role, project_id)"] --> Magic["identify(name, data)"]
    Magic --> Hash["digest = sha256(data).hexdigest()<br/>put_blob(project/sources/digest, data, mime)"]
    Hash --> Switch{"suffix"}
    Switch -->|".zip"| Zip["depth < 2?<br/>safe_zip(data) -> recurse extract()"]
    Switch -->|".csv / .tsv"| Csv["utf-8-sig csv.reader -> unpack_rows()"]
    Switch -->|".xlsx / .xlsm"| Xlsx["read_workbook() -> sheet_rows() -> merged headers"]
    Switch -->|".pdf"| Pdf["extract_pdf(source, data)"]
    Switch -->|".png .jpg .tiff .webp"| Img["review_required block + optional ocr()"]
    Switch -->|".docx .pptx"| Docx["safe_zip() -> document/slides XML -> text_rows + tbl"]
    Switch -->|".json .geojson"| Json["geo_features() + unpack_rows()"]
    Switch -->|".kml .gpx .xml"| Xml["defusedxml root.iter() -> element blocks"]
    Switch -->|".dxf"| Dxf["ezdxf modelspace -> TEXT/MTEXT + CAD entity flags"]
    Switch -->|".txt"| Txt["text_rows(utf-8-sig)"]
    Switch -->|other| Unsup["status = 'unsupported'"]
    Zip & Csv & Xlsx & Pdf & Img & Docx & Json & Xml & Dxf & Txt & Unsup --> Tail["Check ITEM_LIMIT (40,000), partial flags & return [source, *children]"]
```

### 3.2 Canonical Block & Record Data Schemas

Every adapter appends entries to `source['blocks']` and `source['records']`:

```json
// Example 1: Native PDF table cell block (from pdf_layout.table_rows)
{
  "id": "b1f2a7c4-...",
  "field": "span_m",
  "raw": "30 m",
  "bbox": [0.3125, 0.2512, 0.3680, 0.2740],
  "method": "native_pdf",
  "header": "Span (m)",
  "header_page": 1,
  "locator": "Page 1 table row 1 col 4"
}

// Example 2: Unresolved Poppler visual residual block (from pdf_layout.residuals)
{
  "id": "9e8d120a-...",
  "field": "unassigned visual region",
  "locator": "Page 2 region 1",
  "raw": "Visible marks outside mapped text and images.",
  "method": "coverage",
  "review_required": true,
  "bbox": [0.09375, 0.21875, 0.65625, 0.4375]
}

// Example 3: Vector CAD dimension candidate block (from dimensions.page_content)
{
  "id": "4c71ab02-...",
  "raw": "25 m",
  "field": "dimension candidate",
  "locator": "Page 1 · dimension at (240.0, 412.5)",
  "method": "native_pdf",
  "review_required": true,
  "candidates": ["clear_span_m", "overall_length_m"],
  "bbox": [0.210, 0.480, 0.490, 0.515],
  "dimension": {
    "line": [125.0, 398.0, 295.0, 398.0],
    "label": [240.0, 412.5],
    "context": [[125.0, 350.0, 125.0, 420.0], [295.0, 350.0, 295.0, 420.0]]
  }
}
```

### 3.3 Exact Adapter Rules & Boundary Constraints

1. **Archive Sandbox (`safe_zip`, `extraction.py:L35-L56`):**
   - `ARCHIVE_LIMIT = 100` non-directory entries; `MAX_BYTES = 24 MiB` total expanded bytes.
   - Rejects `path.is_absolute()`, `'..' in path.parts`, `':' in str(path)`, duplicate casefolded path, encrypted entries (`flag_bits & 1`), and symlinks (`(external_attr >> 16) & 0o170000 == 0o120000`).
   - Any exception during `.zip` processing sets `source['status'] = 'quarantined'` and clears `children`.
2. **OOXML Spreadsheets (`workbook.py` & `extraction.py:L409-L461`):**
   - `read_workbook(entries)` parses `xl/workbook.xml`, `xl/_rels/workbook.xml.rels` (ignoring `TargetMode="External"`), and `xl/sharedStrings.xml`.
   - `sheet_rows(root, shared)` handles inline strings (`t="inlineStr"`), shared string table indexes (`t="s"`), error cells (`t="e"` $\rightarrow$ `None`), and preserves `<f>` formulas.
   - Embedded artifacts in `xl/media/`, `xl/charts/`, `xl/embeddings/`, `xl/drawings/` emit `review_required=True`.
   - Merged ranges (`mergeCell`) are recorded as `field='merged range'` blocks; if Row 1 contains merged cells spanning Row 2 subheaders that match `validation.ALIAS` with zero digits (`all(not re.search(r'\d', raw) ...)`), `headers[col]` combines parent + subheader (`parent + ' / ' + raw`).
   - Repeated header rows matching `headers[c][0]` across $>1$ non-formula cells emit `field='repeated header'` blocks and are skipped from `records`.
3. **Key-Value Text Extraction (`text_rows`, `extraction.py:L103-L126`):**
   - Regex `^\s*([\w \-/().]{2,64})\s*[:=]\s*(\S.*)` splits lines into `(key, value)`.
   - When `runs` are passed (unrotated PDFs), unique text runs (`raw` appearing once on the page) attach exact `bbox` coordinates; repeated identical lines set `bounds_by_line[raw] = None` so ambiguous spatial highlights are never fabricated.
   - Encountering a new `asset_id`, `structure_id`, or `bridge_id` when one already exists in `fields` flushes the current `record` and begins a new entity record.
4. **GeoJSON Validation (`geo_features`, `extraction.py:L63-L83`):**
   - Accepts `FeatureCollection`, `Feature`, or bare geometry up to `5,000` candidates.
   - Enforces `Point`, `LineString` (`2..10,000` positions), or `MultiLineString` (`<= 100` parts), finite floats, longitude in `[-180, 180]`, latitude in `[-90, 90]`.
   - Returns `(accepted, omitted_count)`. Non-zero `omitted_count` sets `status='partial'`.
5. **Global Evidence Ceiling (`ITEM_LIMIT = 40,000`):**
   - `unpack_rows`, XML iteration, DXF entity iteration, and `inspect_layout` enforce `40,000` blocks. Non-batched sources exceeding `ITEM_LIMIT` raise `ValueError('Extraction row limit reached')` (`status='partial'`), whereas PDFs trigger checkpointed `extract_batches()`.

### 3.4 Worked OOXML Two-Row Merged Header Resolution (`workbook.py` + `extraction.py`)

Consider a Structure Schedule Excel sheet (`Schedule_B.xlsx`) containing a merged parent cell `D1:E1` (`"Clearance (m)"`) above Row 2 subheaders `D2` (`"Span"`) and `E2` (`"Width"`), followed by Row 3 data (`B-07`, `30`, `12.5`, `=D3*2`):

1. `read_workbook(entries)` resolves `xl/workbook.xml` $\rightarrow$ `xl/_rels/workbook.xml.rels` (discarding any `<Relationship TargetMode="External"/>`) and loads `xl/sharedStrings.xml`.
2. `sheet_rows(root, shared)` yields:
   - Row `'1'`: `[('A', 'A1', 'Asset ID', None), ('D', 'D1', 'Clearance (m)', None)]`
   - Row `'2'`: `[('D', 'D2', 'Span', None), ('E', 'E2', 'Width', None)]`
   - Row `'3'`: `[('A', 'A3', 'B-07', None), ('D', 'D3', '30', None), ('E', 'E3', '12.5', None), ('F', 'F3', '60', 'D3*2')]`
3. `extract()` inspects `<mergeCell ref="D1:E1"/>`: `col_number('D') = 4`, `col_number('E') = 5`, adding `(4, 5, ('clearance_m', 'Clearance (m)', 'D1'))` to `merged_headers`.
4. Row 2 passes `is_subheader` because `clean_key('Span')` (`'span'`) and `clean_key('Width')` (`'width'`) exist in `validation.ALIAS` and neither contains digits (`not re.search(r'\d', raw)`).
5. `headers['D']` resolves `'clearance_m_span'` against `ALIAS` (not present) and falls back to `'span'` with display header `'Clearance (m) / Span'` at `'Schedule_B / D2'`.
6. Row 3 emits `records` with `fields['span'] = {'raw': '30', 'header': 'Clearance (m) / Span', 'header_locator': 'Schedule_B / D2', 'method': 'native_office'}` and `fields['column_f'] = {'raw': '60', 'formula': 'D3*2'}`—the formula cell is retained for audit transparency while `source_facts()` sets `usable=False, status='unresolved'` so unverified cached formula outputs never enter automated pass/fail math.

---

## 4. PDF Layout Engine, Vector Dimensions & Visual Coverage

### 4.1 `inspect_layout(page)` Coordinate Transform (`pdf_layout.py:L44-L75`)

`inspect_layout(page)` extracts both native positioned text runs and painted raster images in one `page.extract_text()` traversal:

```python
def box(x, y, right, top):
    return [max(0, min(1, v)) for v in ((x-ox)/w, 1-(top-oy)/h, (right-ox)/w, 1-(y-oy)/h)]

def text_run(raw, cm, tm, font, size):
    raw = raw.strip()
    if not raw or len(cells) >= 40000:
        return
    a,b,c,d,e,f = cm
    x, y = a*tm[4]+c*tm[5]+e, b*tm[4]+d*tm[5]+f
    size = abs(size) * hypot(a,b) * hypot(tm[0],tm[1])
    cells.append((x, y, raw, box(x, y-size*.3, x+size*.57*len(raw), y+size)))
```

- **MediaBox Normalization:** Converts PDF bottom-left origin `(ox, oy)` and `(w, h)` into CSS/viewport top-left normalized `[left, top, right, bottom]` clamped to `[0.0, 1.0]`.
- **Image XObject Tracking:** `painted(op, args, cm, tm)` inspects `b'Do'` (only when `/Resources/XObject/<name>` has `/Subtype == /Image`) and `b'INLINE IMAGE'`, projecting the `[0,1]x[0,1]` unit square through `cm = [a,b,c,d,e,f]` to capture up to `1,000` image bounding boxes per page.

### 4.2 `table_rows(cells, prior, page_no)` (`pdf_layout.py:L106-L134`)

1. **Row Grouping:** Sorts `cells` by `(-y, x)` and merges consecutive cells into the same horizontal line if `abs(lines[-1][0][1] - cell[1]) <= 2`.
2. **Header Recognition:** Within each line (sorted left-to-right by `x`), normalizes labels into `keys`. A line is recognized as a table header iff:
   - `len(keys) >= 2`
   - `any(ALIAS.get(k) == 'asset_id' for k in keys)`
   - `any(ALIAS.get(k) in ('span_m', 'width_m', 'quantity', 'rate', 'amount', 'chainage_m') for k in keys)`
3. **Explicit Continuation Marker:** `header` starts as `prior` *only* if `any(re.search(r'\bcontinu(?:ed|ation)\b', c[2], re.I) for c in cells)`.
4. **Row Alignment & Unmapped Fallback:** A row maps to `header` iff `len(line) == len(header)`, `all(abs(c[0] - col[0]) <= 4 for c, col in zip(line, header))`, and no cell contains `\n`. Otherwise, if `len(line) > 1` and at least one cell contains a digit (`\d`), its bounding envelope `[min_l, min_t, max_r, max_b]` is appended to `unmatched` and emitted as an `unmapped columns` review block.

### 4.3 `residuals(image, covered)` ($32 \times 32$ Visual Ink Accounting, `pdf_layout.py:L78-L103`)

1. **Bounded Poppler Rendering (`previews`, `L16-L41`):** Invokes `pdftoppm -f <start> -l <end> -scale-to 768 -gray` in 8-page increments inside a `TemporaryDirectory`, loading each `.pgm` into PIL via `src.copy()` and immediately calling `files[n].unlink()` so temporary disk and RAM remain bounded.
2. **Cover Masking:** Draws solid white (`fill=255`) rectangles over every box in `[r[3] for r in runs] + images`, padded by `2 px` on each side.
3. **Threshold & Downsample:** Applies `im.point(lambda p: 255 if p < 205 else 0)` and resizes via `Image.Resampling.BOX` to `(32, 32)`.
4. **Connected Component Clustering:** Collects all tiles `(x, y)` where `grid.getpixel((x, y)) >= 3`, runs 4-neighbor `deque` BFS, and outputs normalized boxes `[min_x/32, min_y/32, (max_x+1)/32, (max_y+1)/32]`.

### 4.4 `dimensions.page_content(page, number, drawing)` (`dimensions.py:L7-L69`)

![Vector Witness-Line Extraction](../../assets/diagrams/arch_03_vector_dimension_crossings.png)

- **Activation Guard:** Runs only when `drawing=True`, `page.rotation == 0`, and `/XObject` is absent from `/Resources` (`resources and '/XObject' in resources.get_object()`).
- **Path Grammar:** Interprets PDF content stream operators:
  - `m`: sets `cursor = point(*args, cm)`
  - `l`: appends `(*cursor, *end)` to `pending` (if finite) and updates `cursor`
  - `S`, `s`, `B`, `B*`, `b`, `b*`: commits `pending` to `segments`, clears `pending` and `cursor`
  - `n`, `f`, `F`, `f*`: discards `pending` (non-stroked paths)
  - `c`, `v`, `y`, `h`, `re`: resets `cursor = None`
  - **Overflow Guard:** Sets `overflow = True` and aborts vector extraction if `len(pending) + len(segments) > 3500`.
- **Geometric Pairing:**
  - Vertical witness segments: `abs(u - x) < 0.5 and abs(v - y) >= 4`, indexed by `round(x)`.
  - Horizontal dimension lines: `abs(y - v) < 0.5 and abs(x - u) >= 10` where both endpoints `(x, y)` and `(u, y)` touch a vertical witness segment within `±1 pt` horizontally (`range(round(x)-1, round(x)+2)`) and `±1 pt` vertically (`low <= y + 1 and high >= y - 1`).
  - Label matching: Up to `300` labels matching `r'\d+(?:\.\d+)?\s*(?:m|mm|cm)'` match a horizontal line `(a, b, c)` iff `a < x < c` and `0 <= y - b <= 16` and `len(matches) == 1`.

---

## 5. Specialized Engineering Register Parsers

### 5.1 `cost_register.py` — BOQ, Rate Analysis & Component Registers

| Register Role (`section_role`) | Header / Trigger Signature | Extracted Canonical Fields | Numeric Validation (`MONEY` regex) |
|---|---|---|---|
| `boq` | Row containing unique set `{bill_row, item_id, description, scope, pay_unit, quantity, rate, amount}` (+ optional `specification`) | `bill_row`, `item_id`, `description`, `scope`, `pay_unit`, `quantity`, `rate`, `amount`, optional `specification`, optional `document_revision` | `quantity`, `rate`, `amount` must match `MONEY`; parsed via `Decimal(raw.replace(',', ''))` into `numeric_value` |
| `rate_analysis` | Single-cell line `Rate analysis <item_id>` followed by `Item:`, `Unit:`, `Specification:`, `Rate per unit (Rs):`, optional `Direct cost (Rs):` | `item_id`, `description`, `pay_unit`, `specification`, `analysis_rate`, `direct_cost`, `component_count`, optional `document_revision` | `analysis_rate` and `direct_cost` validated against `MONEY`; emitted only if `{'item_id', 'description', 'pay_unit', 'analysis_rate'} <= analysis.keys()` |
| `rate_component` | Inside active `rate_analysis`: header `['component', 'type', 'quantity', 'basic rate (rs)', 'amount (rs)']` followed by 5-cell aligned rows | `item_id`, `component`, `resource_type`, `component_quantity`, `component_rate`, `component_amount`, optional `document_revision` | `component_quantity`, `component_rate`, `component_amount` must match `MONEY`; `complete` tracks unbroken component block |

**Column Band Alignment Constraint:** Every data cell `(x, _, _)` at column `i` must satisfy `x >= left - 3` and (if not last column) `x < next_col_left - 2`.

### 5.2 `curve_register.py` — 12-Column Curve Schedules & Plan Annotations

- **`curve_schedule` Header Map:**
  `{'curve': 'asset_id', 'pi ch': 'pi_station', 'delta (deg)': 'deflection_deg', 'r (m)': 'radius_m', 'ls (m)': 'transition_m', 'e (%)': 'superelevation_pct', 'ts': 'ts_station', 'sc': 'sc_station', 'cs': 'cs_station', 'st': 'st_station', 'lc (m)': 'circular_length_m', 'dir': 'direction'}`.
  Data rows require all 12 columns aligned within `[left - 3, next_col - 2)` and `asset_id` matching `[A-Z][A-Z0-9]*-\d+`.
- **`curve_plan` Regex:** Extracts `asset_id`, `radius_m`, `transition_m`, `superelevation_pct`, and `pi_station` from single plan callouts such as `HC-01 R=2000 m Ls=120 m e=3.5% PI 14+250`.
- **Printed Revision Capture:** `r'(?:\bDoc\.\s*No\..*?\bRev\s+|\bREV\s*:\s*)([\w.-]+)\s*$'` extracts `printed_revision` when exactly one revision marker appears on the page.

---

## 6. Selective OCR Pipeline, `OcrUnavailable` & Checkpointed Batching

### 6.1 `_tesseract_tsv` & Selective Routing (`extraction.py:L133-L208`, `L297-L365`)

```python
# Command executed per crop or rendered scan page:
subprocess.run(
    [binary, img_path, 'stdout', '--psm', '6', 'tsv'],
    capture_output=True, text=True, encoding='utf-8', timeout=30, check=True,
)
```

1. **TSV Line Aggregation:** Reads Tesseract TSV rows with `level == '5'` (word level), groups words by `(block_num, par_num, line_num)`, computes the union pixel box `[min_l, min_t, max_r, max_b]`, and normalizes by `(image.width, image.height)` rounded to 4 decimal places.
2. **Mixed-Page Single-Image Crop Optimization (`L297-L328`):**
   - Triggered iff `ocr_enabled`, `text.strip()` is non-empty, `len(images) == 1`, `not page.rotation`, `preview is not None`, and `0.01 <= (right - left) * (bottom - top) <= 0.7`.
   - Renders only page `n` at `scale=2200`, crops via `hi.crop((x0, y0, x1, y1))`, runs `ocr(crop_png, '.png')`, and maps normalized crop boxes back into full-page coordinates.
   - If the crop yields no text (`crop_read == False`), page `n` falls through to `ocr_pages` (`L329-L331`).
3. **8-Page Scan Batching (`L343-L365`):** Pages in `ocr_pages` are assembled into 8-page sub-PDFs using `PdfWriter`, rendered via `previews(data, pages, first=1, scale=1800)` (capped at `200` pages per `ocr()` call), and mapped back to original page locators `f'Page {batch[int(match[1])-1]}{match[2]}'`.
4. **`OcrUnavailable` Failure Isolation:** Missing `tesseract` binary raises `OcrUnavailable('Tesseract executable could not be found on PATH.')`; invalid/empty image raises `OcrUnavailable('No rendered image was available for OCR.')`. `extract_pdf` converts these into `field='OCR unavailable'` or `field='OCR crop unavailable'` review blocks (`review_required=True`).

### 6.2 `page_batches.extract_batches()` Execution Protocol (`page_batches.py:L16-L94`)

1. **Trigger Conditions:** `len(pdf.pages) > 120` on initial entry (`last is None`), or when an unbatched `extract_pdf` run hits `ITEM_LIMIT = 40,000` (`coverage.get('overflow') and last is None and count > 1`).
2. **Cache Directory Key:**
   ```python
   adapters = ('page_batches.py','extraction.py','cost_register.py','curve_register.py',
               'pdf_layout.py','dimensions.py','validation.py')
   signature = sha256(b''.join(Path(__file__).with_name(name).read_bytes() for name in adapters)).hexdigest()
   options = [digest, source['role'], os.getenv('MARG_ENABLE_OCR','0'), [metadata.version('pypdf')],
              shutil.which('pdftoppm'), shutil.which('tesseract'), signature]
   cache = config.ROOT / 'checkpoints' / sha256(json.dumps([identity, options]).encode()).hexdigest()
   ```
3. **Batch Execution (`size = 24` pages):**
   - Computes header stamp `stamp = sha256(json.dumps(header).encode()).hexdigest()[:16]` and checks `{first}-{last}-{stamp}.json.gz`.
   - On cache miss, runs `extract_pdf(packet, data, pdf=pdf, first=first, last=last, header=header)`.
   - If `packet['coverage'].get('overflow')` and `first < last`, recursively splits into `process(first, mid)` and `process(mid + 1, last)`.
   - Writes cache atomically (`tmp.replace(path)`) **only if** not overflowed and zero blocks match `retry_fields = {'OCR unavailable', 'OCR crop unavailable', 'page extraction error', 'render unavailable'}`.
4. **Blob Persistence & Workspace Compaction:**
   - Stores gzipped batch JSON at `{identity}/extraction/{sha256(blob)}.gz` via `put_blob()`.
   - Re-keys every block ID deterministically via `uuid5(NAMESPACE_URL, source['id'] + '/' + old_id)`.
   - Aggregates per-page `text`, `unmapped columns`, and `unassigned visual region` blocks into one summary block per `(page_locator, field)` inside `source['blocks']` while retaining the full ungrouped cell payload inside the `.json.gz` batch blob.

---

## 7. Evidence Inspection, Preview & Officer Disposition API

### 7.1 API Endpoints & Schemas (`api.py`)

| Method & Endpoint | Auth Role | Query / Body Parameters | Response & Side Effects |
|---|---|---|---|
| `GET /api/v1/projects/{pid}/sources/{sid}/evidence` | `READ` | `offset=0`, `block=''`, `unresolved=false` | Returns `{'source': public_source, 'data': blocks[offset:offset+100], 'total': len(rows)}`; if `block` is given, also returns linked `observations`. |
| `GET /api/v1/projects/{pid}/sources/{sid}/evidence/{bid}/preview` | `READ` | Path params only | Renders PDF page `number` at `scale=1400` via `previews()`. If `block['bbox']` exists, draws a `3 px` `#e55517` rectangle. Returns `image/png` (`Cache-Control: private, no-store`). Returns `503` if Poppler is unavailable, `404` if non-PDF or no page locator. |
| `POST /api/v1/projects/{pid}/sources/{sid}/evidence/{bid}/review` | `EDITOR` | `RegionReview` JSON (`revision`, `disposition`, `reason`, `values`, `more_rows`) | Validates optimistic lock, creates `officer_verified` blocks/records when `mapped`, updates `coverage`, runs `revision(project, [source_id])`, logs `extraction.reviewed` audit event. |
| `GET /api/v1/projects/{pid}/sources/{sid}/batches/{first}` | `READ` | Path param `first: int` | Streams `pages-{first}-{last}.json.gz` (`application/gzip`) from `get_blob(batch['key'])`. |
| `GET /api/v1/projects/{pid}/sources/{sid}/original` | `READ` | Path params only | Streams original uploaded file with RFC 5987 `Content-Disposition: attachment; filename*=UTF-8''...`. |
| `GET /api/v1/projects/{pid}/facts` | `READ` | `q`, `asset`, `source`, `key`, `role`, `evidence_only`, `offset`, `limit<=200` | Paginated normalized facts (`{'data': [...], 'total': int, 'revision': int}`). |
| `GET /api/v1/projects/{pid}/exports/facts` | `READ` | `q`, `asset`, `source` | UTF-8-SIG CSV (`facts-r{revision}.csv`) sanitized via `csv_safe()` (prefixes `'=`, `'+'`, `'-'`, `'@'` with `'` to neutralize CSV formula injection). |

### 7.2 Officer Region Disposition State Machine (`review_region`, `api.py:L531-L603`)

```python
class RegionReview(BaseModel):
    revision: int
    disposition: Literal['mapped', 'decorative', 'unreadable']
    reason: str = Field(min_length=3, max_length=1000)
    values: dict[str, str] = Field(default_factory=dict, max_length=32)
    more_rows: bool = False
```

Validation rules enforced atomically inside `repo.change(project_id, user, 'extraction.reviewed')`:
1. **Concurrency & Eligibility Guards:**
   - Returns **`HTTP 409`** if `source_id not in project['active']`, `project['revision'] != payload.revision`, or `parent.get('review')` is already set.
   - Returns **`HTTP 422`** if `not parent.get('review_required')`.
2. **Disposition `'mapped'`:**
   - Every `(alias, raw)` in `payload.values` must map to a known `ALIAS[alias]`, have non-empty `raw` (`len <= 500`), pass `normalize(key, alias, raw)[0] is not None`, and map to a unique canonical key (`HTTP 422` otherwise).
   - Must contain `'asset_id'` and at least one key in `NUMERIC` (`HTTP 422` otherwise).
   - Appends verified blocks (`method='officer_verified'`, `derived_from=block_id`, `locator=parent['locator']`) to `source['blocks']` and a structured row to `source['records']`.
   - If `payload.more_rows=True`, appends the review to `parent['reviewed_rows']` so additional rows in the same table region can still be transcribed; otherwise seals `parent['review']`.
3. **Disposition `'decorative'` or `'unreadable'`:**
   - Rejects non-empty `payload.values` (`HTTP 422`).
   - Seals `parent['review']` and updates `ledger['unresolved']` and `ledger['unreadable']`.
4. **Revalidation Trigger:** Invokes `revision(project, [source_id])`, promoting the newly `officer_verified` record into `project['facts']`, `project['assets']`, and active rule checks.

### 7.3 Exact Disposition Request/Response Examples

```json
// Request 1: Mapping an unresolved table region or OCR candidate
POST /api/v1/projects/00000000-.../sources/src-91a/evidence/blk-402/review
{
  "revision": 4,
  "disposition": "mapped",
  "reason": "Transcribed Span and Width for Bridge B-42 from scanned GAD crop on Page 2.",
  "values": {
    "asset_id": "B-42",
    "chainage_system": "design",
    "span_m": "25 m",
    "width_m": "12.0 m"
  },
  "more_rows": false
}

// Response: HTTP 200 OK
{
  "actor": "officer-uuid",
  "at": "2026-12-06T10:15:22.410231+00:00",
  "revision": 5,
  "disposition": "mapped",
  "reason": "Transcribed Span and Width for Bridge B-42 from scanned GAD crop on Page 2.",
  "values": {"asset_id": "B-42", "chainage_system": "design", "span_m": "25 m", "width_m": "12.0 m"},
  "more_rows": false
}
```

```json
// Error Response: Stale optimistic lock or duplicate review (HTTP 409 Conflict)
{
  "detail": "Evidence or revision changed. Reload before reviewing.",
  "request_id": "9f10b2c4-..."
}

// Error Response: Invalid numeric unit or missing asset_id (HTTP 422 Unprocessable Entity)
{
  "detail": "An asset or item ID and a numeric field are required.",
  "request_id": "3c71e8a1-..."
}
```

### 7.4 `evaluate_parsing.py` IoU Region Scoring & Ground-Truth Manifest Protocol

`backend/marg/evaluate_parsing.py` measures extraction accuracy independently of downstream validation rules using a labelled JSON manifest (`fixtures/officer-review/labels.json`):
1. **Fact-Level Precision & Recall:** Computes multiset intersection `correct = sum((predicted & expected).values())` over `(asset, key, value, unit)` tuples restricted to `f['usable'] and f['key'] in sample['scored_fields']`. Ambiguous or unverified blocks (`OCR candidate`, `dimension candidate`, `unmapped columns`) are intentionally excluded from `predicted` so automated precision stays `1.0` (`100%`) whenever `predicted` is non-empty.
2. **Wrong-Asset Swap Diagnostic:** Strips `asset` from `(missing, extra)` multisets via `without_asset()` to detect if a parser read the right numeric value (`25 m`) but attached it to the wrong bridge ID (`possible_wrong_asset_assignments`).
3. **Intersection-over-Union (`overlap(a, b) >= 0.5`) Region Scoring:** For each ground-truth region `{page, bbox, accept_fields}`, finds the highest-IoU unused extracted block on `page` with `b['field'] in label['accept_fields']`:
   $$\text{IoU}(A, B) = \frac{\max(0, \min(A_r, B_r) - \max(A_l, B_l)) \cdot \max(0, \min(A_b, B_b) - \max(A_t, B_t))}{\text{Area}(A) + \text{Area}(B) - \text{Intersection}(A, B)}$$
   If no block reaches `IoU >= 0.5`, `evaluate_parsing.py` checks whether **any** block on that page carries `review_required=True`. Only if none does is the miss added to `misses_on_unflagged_pages` (a silent miss). Across all `officer-review-ocr.jsonl` and `parsing-results.jsonl` runs, `misses_on_unflagged_pages` is strictly `[]` (`0` silent misses).

---

## 8. Frontend Extraction Interfaces

| Evidence Region Inspector (`/evidence`) | Data Explorer (`/data`) |
| :---: | :---: |
| ![Evidence Inspector](../../assets/screenshots/11-evidence-inspector.png) | ![Data Explorer](../../assets/screenshots/13-data-explorer.png) |

| U-04 Crossing Vector Dimension Extraction (`/crossings`) | Cost & BOQ Register Audit (`/cost`) |
| :---: | :---: |
| ![U-04 Crossings](../../assets/screenshots/04-crossings-u04.png) | ![Cost BOQ Audit](../../assets/screenshots/06-cost-boq-audit.png) |

1. **`Documents` & `DprParsingLoader` (`review.tsx:L26-L167`, `dpr-parsing-loader.tsx`):** Tracks XHR upload progress (`6%..36%`), polls `GET /jobs/{job_id}` every `2000 ms` in shared mode, and lists every uploaded source + ZIP child with `status` badges and diagnostics.
2. **`Evidence` & `RegionDetails` (`review.tsx:L205-L282`):** Renders extraction coverage metrics, `Show items awaiting review` filter (`unresolved=true`), `.json.gz` batch download buttons, on-demand `/preview` image toggle (revoking Object URLs on unmount), and the `RegionReview` form (`key=value` lines when `disposition='mapped'`, plus `More rows in this region need review` checkbox).
3. **`Facts` Data Explorer (`review.tsx:L169-L203`):** Queries `/facts?q=...&asset=...&source=...&offset=...&limit=50`, displays `key`, `raw` (with `Formula ...` sub-label), normalized `value + unit`, `status` badge, and deep-links `locator` directly to `/evidence?source={id}&block={id}`.

---

## 9. Empirical Benchmarks & Automated Test Verification

![Parsing Precision, Recall & Zero Silent Misses](../../assets/charts/03_parsing_precision_recall.png)
![NH999 Pipeline Throughput & Memory](../../assets/charts/02_nh999_pipeline_throughput.png)

### 9.1 Verified Automated Test Coverage (`backend/tests/test_workflow.py`)

All **47 / 47** `pytest` tests (`39` in `test_workflow.py`, `8` in `test_providers.py`) pass in `45.80 s`. Extraction-specific tests include:

| Test Function | Line Range | Verified Invariants & Exact Assertions |
|---|---|---|
| `test_inventory_then_gate_unapproved_technical_rule` | `L85-L101` | Path-traversal ZIP (`../invalid.csv`) returns `status='quarantined'`; `.bin` returns `status='unsupported'` |
| `test_workbook_preserves_cells_and_merged_ranges` | `L103-L121` | Hidden sheet diagnostic, `merged range` block retention, formula quarantine (`usable=False`), `xl/media/` review flag |
| `test_mixed_pdf_limits_ocr_to_blank_pages_and_retains_native_claims` | `L262-L285` | Selective OCR invokes `ocr()` only on image-only pages; native schedule claims preserved |
| `test_hybrid_table_review_and_source_preview` | `L472-L495` | `unmapped columns` & `unassigned visual region` bounding-box review (`more_rows=True` + `mapped`), PNG `/preview` (`200 OK`), `revision` increments |
| `test_native_table_continuation_requires_explicit_marker` | `L497-L508` | Page 2 without `continued`/`continuation` resets header and flags `unmapped columns`; with marker extracts continued row |
| `test_mixed_page_reader_receives_only_scan_crop` | `L510-L536` | Single-image mixed page invokes `ocr(..., '.png')` on the cropped image region (`area in [0.01, 0.70]`) and projects box back to full page |
| `test_large_pdf_archive_access` | `L559-L579` | $>120$-page PDF enters `extract_batches()`, generates 24-page `.json.gz` blobs, and serves `GET .../batches/{first}` |
| `test_checkpoint_retry_after_reader_recovers` | `L597-L612` | Failed batch with `OCR unavailable` is **not cached**; second run succeeds and caches cleanly |
| `test_nh999_native_curve_and_rate_excerpt` | `L614-L640` | 4-page excerpt `(74, 955, 1147, 1203)` of `NH999`: `HC-01` at `121058 m`, `radius_m=2000 m`, `X04` `3/3` pass, `RW-502` `-361` INR/cum fail |
| `test_officer_pdf_review_acceptance` | `L661-L747` | End-to-end 5-fixture review (`0.509 s` initial, `0.173 s` correction, `99.8 MiB` RSS, `5/5` native spans, `5/7` regions `IoU >= 0.5`) |
| `test_indian_number_formatting_and_security_edge_cases` | `L749-L786` | `12,34,567.89` Indian grouping, `csv_safe()` formula injection protection, SVG `<script>` rejection, decompression bomb guard |
| `test_tesseract_ocr_tsv_parsing` | `L844-L866` | Tesseract `--psm 6 tsv` word-to-line grouping and `[0.1, 0.1, 0.5, 0.27]` normalized box verification |
| `test_missing_tesseract_reports_unavailability` | `L868-L877` | `shutil.which('tesseract') is None` raises `OcrUnavailable` when `MARG_ENABLE_OCR=1`; returns `[]` when `0` |
| `test_empty_crop_retries_page_ocr` | `L888-L906` | Empty `.png` crop OCR automatically retries full-page `.pdf` OCR (`calls == ['.png', '.pdf']`) |

### 9.2 `test/benchmark_nh999_ocr.py` Four-Control Evaluation Protocol

`test/benchmark_nh999_ocr.py` constructs a controlled ablation directly from `test/Synthetic_DPR_NH999_Master.pdf` (Page `74` native curve schedule + Page `1203` native plan drawing) by rendering Page `1203` via Poppler (`scale=1800`) into a `150 DPI` raster PDF (`scan`):
1. `native_schedule_p74` (`[schedule]`) — baseline native table extraction (`HC-01` `2000 m`, `HC-02` `600 m`).
2. `native_plan_p1203` (`[plan]`) — native `curve_plan` regex extraction (`HC-01 R=2000 m ...`).
3. `scan_of_p1203` (`[scan]`) — pure rasterized control verifying that `MARG_ENABLE_OCR=0` abstains cleanly (`no native text`) and `MARG_ENABLE_OCR=1` emits `OCR candidate` lines containing `HC-01 R = 2000 m` without fabricating automatic `usable=True` assertions (`incorrect_radius_assignments=0`).
4. `mixed_p74_and_scan` (`[schedule, scan]`) — verifies that adding a scanned drawing page never degrades or slows native extraction of Page `74` and routes only the scanned page to OCR.

### 9.3 Runtime Configuration & Storage Layout Reference

| Variable / Constant | Default | Scope | Operational Effect |
|---|---|---|---|
| `MARG_MODE` | `'local'` | `config.py` | `'local'` uses `.marg/workspace.sqlite3` + `.marg/objects/`; `'shared'` requires `MARG_DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`. |
| `MARG_DATA_DIR` | `'.marg'` | `config.py` | Root directory for SQLite DB, immutable content-addressed blobs (`objects/`), and 24-page `.json.gz` batch checkpoints (`checkpoints/`). |
| `MARG_ENABLE_OCR` | `'0'` | `extraction.py`, `page_batches.py` | `'1'` enables `_tesseract_tsv()` for mixed-page crops (`scale=2200`) and 8-page scan batches (`scale=1800`); part of checkpoint cache signature. |
| `MARG_INPROCESS_WORKER` | unset (`'0'`) | `api.py` | `'1'` spawns daemon thread `marg-inprocess-worker` in shared mode when standalone `python -m marg.worker` is not deployed. |
| `MAX_BYTES` | `25,165,824` (`24 MiB`) | `config.py`, `extraction.py`, `api.py` | Combined multi-file upload limit, `safe_zip()` streaming decompression cap, and `marg-private` Supabase bucket `file_size_limit`. |
| `ITEM_LIMIT` | `40,000` | `extraction.py` | Maximum extracted blocks per non-batched pass before triggering `extract_batches()` or binary batch subdivision. |
| `ARCHIVE_LIMIT` | `100` | `extraction.py` | Maximum non-directory entries permitted across a ZIP upload (including depth-1 nested archives). |

### 9.4 Reproducible CLI Verification Runbook

Run all commands from `d:\MARG.io\backend` (unless noted):

```powershell
# 1. Full backend regression suite (47 tests)
python -m pytest -q

# 2. Officer acceptance timing & RSS memory printouts
python -m pytest -q -s -k officer_pdf_review_acceptance

# 3. Labelled parsing precision/recall/IoU evaluation (Native-only vs OCR-enabled)
$env:MARG_ENABLE_OCR="0"; python -m marg.evaluate_parsing ..\fixtures\officer-review\labels.json
$env:MARG_ENABLE_OCR="1"; python -m marg.evaluate_parsing ..\fixtures\officer-review\labels.json

# 4. NH999 native vs rasterized scan control benchmark
python ..\test\benchmark_nh999_ocr.py

# 5. Live shared infrastructure health & capability probe (PostGIS, pgvector, Poppler, Docling/RapidOCR, Ollama, Gemini)
python -m marg.check_services
```
