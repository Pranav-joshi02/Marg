# Functionality (i): Automated Information Extraction — Engineering Project Report

> **NHAI Innovation Hackathon 8.0 — Problem Statement Area (i)**  
> *"Extraction of relevant information from DPR reports, technical schedules, tables, drawings, General Arrangement Drawings (GADs), BOQs and cost estimates."*
>
> **Workspace:** `MARG` (Multi-source Audit & Road Governance) · **Verified Codebase Baseline:** `backend/marg/` (`extraction.py`, `pdf_layout.py`, `dimensions.py`, `workbook.py`, `cost_register.py`, `curve_register.py`, `page_batches.py`, `evaluate_parsing.py`) · **Document Classification:** Publication-Grade Engineering Project Report  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## Executive Abstract

Detailed Project Reports (DPRs) submitted to the National Highways Authority of India (NHAI) are not monolithic structured datasets; they are heterogeneous, multi-volume engineering dossiers spanning 1,500+ pages per highway corridor package. A single submission routinely mixes vector-authored CAD General Arrangement Drawings (GADs), multi-page tabular Structure Schedules, Bill of Quantities (BOQ) and Rate Analysis schedules formatted with Indian `2,2,3` digit grouping, scanned legacy annexures embedded inside otherwise native PDFs, multi-sheet Microsoft Excel workbooks containing merged headers and dynamic formulas, AutoCAD DXF plans, Word/PowerPoint narratives, and GeoJSON/KML alignment corridors.

Conventional document parsers fail on highway DPRs along three predictable axes:
1. **Silent Evidence Truncation:** Memory-naive parsers crash or silently truncate long volumes when confronted with 1,600+ pages, leaving downstream reviewers unaware that critical BOQ rows or structure sheets were never inspected.
2. **Hallucinated Precision on Unstructured Regions:** Generic LLM/OCR wrappers coerce noisy raster scans, multi-column aligned text without explicit headers, or ambiguous CAD dimension lines into authoritative numeric fields—corrupting downstream geometric and financial audits.
3. **Loss of Spatial and Revision Provenance:** Stripping text into flat strings discards Current Transformation Matrix (CTM) coordinates, header-cell lineage across page continuations, and cryptographic source hashes, making it impossible for an NHAI Technical Officer to verify *where* a number originated.

**MARG** solves these failures through a deterministic, evidence-accounting extraction architecture (`backend/marg/extraction.py` and companion modules). Every uploaded byte is SHA-256 content-addressed into immutable private object storage (`marg-private` in shared Supabase mode or `.marg/objects/` locally), dispatched via magic-byte inspection across seven primary format families, parsed with native-first structural visitors, audited for visual completeness via Poppler (`pdftoppm`) 32×32 box-resampled residual ink detection, and guarded by strict abstention rules whenever header alignment, numeric grouping, or OCR certainty is incomplete. On the 1,614-page `Synthetic_DPR_NH999_Master.pdf` benchmark, MARG processes all **68 checkpointed 24-page batches** in **`173.446 s`** (`0.107 s/page` with Poppler residual boxing; `95.2 s` or `0.059 s/page` native-only) within an **`80.94 MiB`** Python `tracemalloc` peak heap, emitting **`27,874` blocks/facts** and **`3,305` structured records** with **zero unflagged page drops**. On native fixture suites (`sample_gad.pdf`, `schedule.pdf`, `drawing.pdf`, `corrected-drawing.pdf`), MARG achieves **`100%` assignment precision** and **`100%` automatic recall** with **zero silent misses**.

![Automated Information Extraction Pipeline Architecture](../../assets/diagrams/arch_08_extraction_pipeline.png)

---

## 1. Problem Statement Scope & Highway DPR Artifact Taxonomy

### 1.1 Anatomy of an NHAI Multi-Volume DPR Submission

In NHAI highway appraisal workflows (covering Engineering, Procurement, and Construction [EPC], Hybrid Annuity Model [HAM], and Build-Operate-Transfer [BOT] corridors), a DPR consultant package typically spans seven to ten bound volumes plus digital appendices. Our empirical reconstruction of a realistic 48.5 km four/six-lane corridor (`Sample_DPR_NH48E_Master.pdf`, Khed–Shirur Section, Km 120+000 to Km 168+500, `seed=20261206`) demonstrates the exact structural distribution that an automated extractor must handle without dropping a single page or row:

| Volume | Domain Role in NHAI DPR | Typical Formats | NH-48E Page Count | Structural Extraction Challenges |
|---|---|---|---:|---|
| **Vol I — Main Report** | Executive summary, traffic, project scope, crossing consultation decisions | `.pdf`, `.docx`, `.txt` | 70 | Narrative prose embedding formal commitments (*"Village road underpass U-04 approved"*), repeated section headers, mixed inline tables |
| **Vol II — Design & Geometric Report** | Horizontal curve schedules, VIP vertical curves, superelevation calculations, structure design sheets | `.pdf`, `.xlsx` | 200 | 12-column curve tables (`Curve`, `PI Ch`, `Delta`, `R`, `Ls`, `e`, `TS`, `SC`, `CS`, `ST`, `Lc`, `Dir`), `km+m` chainage notation, multi-page continuation headers |
| **Vol III — Technical Schedules** | Schedule A (existing road), Schedule B (proposed structures: bridges, VUPs, LVUPs, culverts) | `.pdf`, `.csv`, `.xlsx` | 166 | Multi-tier merged column headers, chainage reference system transitions (`existing` vs `design`), split rows across page boundaries |
| **Vol IV — Cost Estimates & BOQ** | Bill of Quantities, Chapter subtotals, Abstract of Cost, Rate Analysis schedules | `.pdf`, `.xlsx`, `.xlsm` | 508 | Indian `2,2,3` comma grouping (`12,34,567.89`), formula-driven Excel cells (`=C4*D4`), nested Rate Analysis sub-tables with component rows and `Direct cost (Rs):` footers |
| **Vol V — Surveys & Investigations** | Geotechnical boreholes, Pavement Design (CBR), Topographic surveys, Hydrology | `.pdf`, `.csv`, `.geojson` | 237 | Scanned borehole logs (raster images embedded in PDF), rotated A3 appendix tables (`page.rotation != 0`), GeoJSON/KML centerline coordinates |
| **Vol VI — Engineering Drawings & GADs** | Plan & Profile sheets, Bridge General Arrangement Drawings (GADs), Cross-sections | Vector `.pdf`, `.dxf`, raster scans | 319 | CAD vector line segments (`m`, `l`, `S`), perpendicular witness lines bounding horizontal dimension strings (`25 m`), plan curve callout annotations (`HC-01 R=2000 m Ls=120 m e=3.5% PI 14+250`) |
| **Vol VII — Annexures & Clearances** | Utility shifting, Forest/LA proposals, Signed committee minutes | Scanned `.pdf`, `.png`, `.tiff` | 108 | Image-only pages with stamps, signatures, and handwritten annotations requiring selective OCR or explicit `review_required` quarantine |
| **Total Master Package** | **Complete Corridor Submission** | **Mixed Multi-Source** | **1,608** | **`0` sparse pages; `103` seeded multi-volume defects across cost, geometry, consistency, completeness, and documentation** |

### 1.2 Architectural Design Tenets for Safety-Critical Extraction

Because NHAI DPR outputs directly govern multi-crore public infrastructure appraisals, MARG enforces four non-negotiable architectural invariants across its extraction layer:

1. **Zero Silent Truncation & Complete Page Accounting:** Every file in a multi-file upload or ZIP archive and every page in a multi-volume PDF must enter an explicit accounting ledger (`source['coverage']`). If an extraction budget (`ITEM_LIMIT = 40,000` blocks per batch) or page limit (`> 120` pages) is reached, MARG transitions into recursive 24-page checkpointed batching (`page_batches.py`) rather than silently dropping trailing pages.
2. **Exact Separation of Native Facts vs. Unverified Candidates:** Text extracted deterministically from PDF content streams (`method='native_pdf'`) or OOXML spreadsheets (`method='native_office'`) is distinguished structurally from OCR outputs (`method='ocr'`), CAD graphical estimates, and Poppler visual residual regions (`method='coverage'`). Unverified blocks carry `review_required=True` and are strictly excluded from automated pass/fail validation (`usable=False` in `validation.py:make_fact`) until an authorized officer reviews and maps them.
3. **Immutable Content-Addressed Provenance:** Raw binary payloads are hashed (`SHA-256`) and written atomically to private storage under `{project_id}/sources/{sha256}` before any parser executes. Every extracted block retains its exact locator (`Page 74 / curve_schedule / HC-01 / radius_m`, `Sheet1 · B14`, `Layer BRIDGE · entity 4F2A`) and normalized `[left, top, right, bottom]` bounding box (`0..1`).
4. **Abstention Under Ambiguity:** Where a PDF contains rotated layouts, merged spreadsheet cells without clear subheader mappings, repeated identical lines on a single page, Excel cells backed by unevaluated formulas (`formula is not None`), or ambiguous thousand/decimal commas (e.g., `12,345` without a decimal point), MARG abstains from automatic numeric assignment and surfaces the evidence block for human confirmation.

---

## 2. System Architecture & Multi-Stage Extraction Pipeline

### 2.1 End-to-End Ingestion and Extraction Topology

Extraction operates identically across MARG's dual runtime modes (`MARG_MODE=local` using SQLite + filesystem object storage, and `MARG_MODE=shared` using Supabase PostgreSQL + `marg-private` Storage + leased background worker), ensuring offline field parity and cloud scalability.

```mermaid
flowchart TD
    Client["Officer / Uploader Client (SPA or API)"] -->|"POST /api/v1/projects/{id}/uploads (<=20 files, <=24 MiB)"| Auth["authorize(EDITOR | uploader) + budget guard"]
    Auth -->|"MARG_MODE=local"| SyncExtract["extract(name, data, role, project_id)"]
    Auth -->|"MARG_MODE=shared"| StageBlob["put_blob(project/sources/sha256) + queue_ingestion() -> HTTP 202"]
    StageBlob --> Worker["marg.worker (45-min lease, 60s heartbeat, SKIP LOCKED)"]
    Worker --> SyncExtract

    SyncExtract --> Identify["identify(name, data): Magic Bytes + Null-Byte Probe"]
    Identify --> PersistRaw["put_blob() Immutable Original"]
    PersistRaw --> Router{"Format Adapter Dispatch"}

    Router -->|".zip"| ZipGuard["safe_zip(): Traversal/Symlink/Bomb Guard (depth<=2, <=100 entries)"]
    ZipGuard -->|"infer_role()"| SyncExtract

    Router -->|".csv / .tsv"| CsvAdapter["UTF-8-SIG Reader + unpack_rows() (R{row}C{col})"]
    Router -->|".xlsx / .xlsm"| XlsxAdapter["workbook.py: defusedxml + sharedStrings + merged header inference"]
    Router -->|".docx / .pptx"| OfficeAdapter["defusedxml paragraphs + table gridSpan/vMerge check"]
    Router -->|".json / .geojson"| GeoAdapter["geo_features() WGS84 validation + JSON row flattening"]
    Router -->|".kml / .gpx / .xml"| XmlAdapter["defusedxml element walk + GeoJSON import advisory"]
    Router -->|".dxf"| DxfAdapter["ezdxf modelspace: TEXT/MTEXT vs CAD geometry flags"]
    Router -->|".png / .jpg / .tiff / .webp"| ImgAdapter["Manual review flag + optional Tesseract TSV OCR"]
    Router -->|".pdf"| PdfGate{"len(pdf.pages) > 120?"}

    PdfGate -->|"No (<=120p)"| ExtractPdf["extract_pdf(): Native CTM + Vector + Residuals + Selective OCR"]
    PdfGate -->|"Yes (>120p)"| BatchEngine["page_batches.extract_batches(): 24p Checkpoints + Binary Split"]
    BatchEngine --> ExtractPdf

    ExtractPdf --> Commit["commit_upload(): Deduplicate (name, role, sha256) -> revision(project, new_ids)"]
```

### 2.2 Magic-Byte Identification & Security Boundary (`identify` & `safe_zip`)

File extensions in consultant submissions are frequently mislabeled or spoofed. MARG's `identify(name, data)` function in `backend/marg/extraction.py` inspects the leading byte signature before consulting the POSIX suffix (`PurePosixPath(name).suffix.lower()`):

| Priority | Magic Byte / Content Signature | Resolved Suffix | Assigned MIME Type | Security & Handling Rationale |
|---:|---|---|---|---|
| 1 | `b'%PDF-'` | `.pdf` | `application/pdf` | Prevents non-PDF binaries disguised with `.pdf` from entering `PdfReader`, and routes genuine PDFs even if extensionless. |
| 2 | `b'\x89PNG\r\n\x1a\n'` | `.png` | `image/png` | Exact 8-byte PNG header verification. |
| 3 | `b'\xff\xd8\xff'` | `.jpg` | `image/jpeg` | JPEG SOI + marker prefix check. |
| 4 | `b'II*\x00'` or `b'MM\x00*'` | `.tiff` | `image/tiff` | Covers both little-endian (`II`) and big-endian (`MM`) scanned survey TIFFs. |
| 5 | `b'RIFF'` + `data[8:12] == b'WEBP'` | `.webp` | `image/webp` | RIFF container validation for WebP field captures. |
| 6 | `b'PK\x03\x04'` | `.docx`, `.xlsx`, `.xlsm`, `.pptx`, or `.zip` | `application/octet-stream` | Distinguishes OOXML ZIP containers from generic archives; all pass through `safe_zip()`. |
| 7 | Extension in `{.csv, .tsv, .txt, .json, .geojson, .kml, .gpx, .dxf, .xml}` AND `b'\x00' not in data[:4096]` | `ext` | `text/plain` | Null-byte scan over the first 4 KiB blocks binary payloads disguised as text formats. |
| 8 | Fallback | `''` | `application/octet-stream` | Sets `status='unsupported'`, retains immutable original, and logs diagnostic without crashing batch upload. |

When handling ZIP archives or OOXML packages (`.xlsx`, `.xlsm`, `.docx`, `.pptx`), `safe_zip(data)` enforces five defense-in-depth protections against archive attacks:
- **Decompression Bomb Defense:** Tracks actual streamed bytes (`remaining = MAX_BYTES = 24 MiB`) using `65,536`-byte reads rather than trusting uncompressed header metadata, plus an entry count ceiling (`ARCHIVE_LIMIT = 100`).
- **Path Traversal & Drive-Letter Prevention:** Normalizes Windows backslashes to `/`, then rejects any entry where `path.is_absolute()`, `'..' in path.parts`, or `':' in str(path)`.
- **Case-Insensitive Collision Guard:** Rejects duplicate normalized paths (`str(path).casefold() in names`).
- **Encryption & Symlink Rejection:** Rejects encrypted entries (`item.flag_bits & 1`) and POSIX symbolic links (`(item.external_attr >> 16) & 0o170000 == 0o120000`).
- **Recursion Cap:** Nested archives (`suffix == '.zip'`) are limited to `depth < 2`; breaching depth or budget sets `source['status'] = 'quarantined'` and clears partial children (`children.clear()`).

---

## 3. Seven Format Adapters & Domain Normalization Rules

MARG normalizes every DPR artifact into two uniform internal structures on each `source` object:
- **`blocks`:** Granular evidence atoms (`id`, `locator`, `field`, `raw`, optional `bbox`, `method`, `formula`, `header`, `header_page`, `header_locator`, `section_role`, `review_required`, `dimension`, `candidates`).
- **`records`:** Row-level relational groupings (`locator`, `fields: {col_key: block}`, optional `section_role`) used by `validation.py:source_facts()` to construct canonical asset identities (`{chainage_system}:{ASSET_ID}`).

### 3.1 Tabular Text Adapter (`.csv`, `.tsv`)
Decodes with `utf-8-sig` (stripping BOMs commonly emitted by Excel exports in Indian government offices), parses column headers from Row 1 (`R1C{i}`), normalizes header names via `clean_key()` (`re.sub(r'[^a-z0-9]+', '_', key.lower()).strip('_')`), and invokes `unpack_rows()` to emit cell-addressed blocks (`CSV · R2C5`). Duplicate headers within a single row are disambiguated by appending `_{cell}` (`field_R2C5`) so no column value is overwritten.

### 3.2 OOXML Spreadsheet Adapter (`.xlsx`, `.xlsm` via `workbook.py`)
Rather than using `openpyxl` or `pandas` (which can trigger slow style parsing, external workbook link resolution, or excessive memory overhead), `backend/marg/workbook.py` parses `xl/workbook.xml`, `xl/_rels/workbook.xml.rels`, `xl/sharedStrings.xml`, and `xl/worksheets/*.xml` directly via `defusedxml.ElementTree.fromstring` (immune to XXE/billion-laughs XML attacks). Key domain behaviors include:
- **External Relationship Filtering:** Ignores relationships with `TargetMode="External"` to prevent SSRF or external link injection.
- **Hidden Sheet & Embedded Media Detection:** Any worksheet with `state != 'visible'` emits a `Hidden sheet: {title}` diagnostic; any entry under `xl/media/`, `xl/charts/`, `xl/embeddings/`, or `xl/drawings/` emits an `embedded object` block with `review_required=True` so hidden BOQ rate workings or embedded CAD screenshots cannot escape notice.
- **Two-Row Merged Subheader Resolution:** Highway BOQs and Structure Schedules frequently use a merged parent header in Row 1 (e.g., `Clearance (m)` spanning `D1:E1`) above subheaders in Row 2 (`Horizontal`, `Vertical`). MARG detects `mergeCell` spans on `first_no`, verifies that Row 2 contains known engineering aliases (`ALIAS`) and zero digits, and synthesizes combined keys (`clean_key(parent + ' ' + raw)`) while preserving original `header` and `header_locator` lineage.
- **Repeated Header Suppression:** Multi-page printouts exported to Excel often repeat the column header row every 40 rows. MARG detects rows where all non-formula cells match `headers[c][0]` and emits `field='repeated header'` blocks rather than polluting `records` with false asset rows.
- **Formula Quarantine:** Every cell carrying an `<f>` formula tag retains both cached value `<v>` and `formula` string; `source_facts()` explicitly marks formula-backed cells as `usable=False, status='unresolved'` when verifying identities or numeric claims unless audited, preventing stale Excel cached values from masking formula errors.

### 3.3 Word & Presentation Adapter (`.docx`, `.pptx`)
Unpacks via `safe_zip()` and scans `word/document.xml`, `word/header*.xml`, `word/footer*.xml`, `word/footnotes.xml`, `word/endnotes.xml`, `word/comments.xml`, `ppt/slides/slide*.xml`, and `ppt/notesSlides/notesSlide*.xml` using `defusedxml`. Embedded media/charts/diagrams trigger `review_required=True`. Paragraphs (`}p`) are parsed via `text_rows()` (`Key: Value` or `Key = Value` regex `^\s*([\w \-/().]{2,64})\s*[:=]\s*(\S.*)`). Tables (`}tbl`) check for `gridSpan` or `vMerge` attributes; if merged cells exist, MARG abstains from automatic header mapping and emits a `merged table` review block (`Verify header hierarchy`).

### 3.4 Geographic & Alignment Adapter (`.json`, `.geojson`, `.kml`, `.gpx`, `.xml`)
For `.json`/`.geojson`, `geo_features(payload)` validates up to `5,000` GeoJSON features, enforcing strict coordinate geometry types (`Point`, `LineString` up to `10,000` vertices, `MultiLineString` up to `100` parts) and finite WGS84 bounds (`-180 <= lon <= 180`, `-90 <= lat <= 90`). Invalid features are counted (`omitted`) and reported (`status='partial'`) while valid features populate `source['geometry']` for MapLibre/Three.js rendering. Tabular JSON objects/arrays also unpack via `unpack_rows()` using JSONPath locators (`$[0].chainage`, `$.highway`). For `.kml`/`.gpx`/`.xml`, `defusedxml` indexes all non-empty text nodes and advises officers to import verified route geometry as GeoJSON (`status='partial'`).

### 3.5 AutoCAD DXF Adapter (`.dxf`)
Uses `ezdxf.read()` on `modelspace()`. Text entities (`TEXT`, `MTEXT`) are extracted with exact layer and DXF handle locators (`Layer {layer} · entity {handle}`) via `text_rows()`. Non-text geometric entities (`LINE`, `LWPOLYLINE`, `DIMENSION`, `INSERT`, `ARC`, etc.) emit `CAD {dxftype}` review blocks (`review_required=True`) with diagnostic `"Native labels indexed. Dimension associations and drawing scale require review."`—reflecting the engineering reality that CAD block scales and unlabelled polylines require human verification.

### 3.6 Raster Image & Plain-Text Adapters (`.png`, `.jpg`, `.tiff`, `.webp`, `.txt`)
Standalone images always register a `review_required=True` manual verification block (`status='partial'`) and, when `MARG_ENABLE_OCR=1`, append line-grouped Tesseract TSV `OCR candidate` blocks with normalized bounding boxes. Plain `.txt` files pass directly through `text_rows()`.

### 3.7 PDF Multi-Engine Adapter (`.pdf`)
PDFs represent >90% of NHAI DPR pages and trigger MARG's richest multi-layer extraction pipeline: `inspect_layout()` (CTM text & image XObject capture), `text_rows()` (key-value runs with unique line bounds), `dimensions.page_content()` (vector witness-line dimension recovery on drawings), `cost_records()` (BOQ + Rate Analysis + Component registers), `curve_records()` (12-column horizontal curve schedules + plan callouts), `table_rows()` (general schedules with continuation), `residuals()` (Poppler 32×32 visual ink accounting), selective crop/batch Tesseract OCR, and `page_batches.extract_batches()` (checkpointed 24-page scalability).

---

## 4. Deep Dive: PDF Layout Visitor, Vector Geometry & Visual Residual Accounting

### 4.1 `pypdf` Current Transformation Matrix (CTM) Visitor (`pdf_layout.py`)

Standard `pdf.extract_text()` flattens a PDF page into a linear string, destroying column alignment, bounding boxes, and embedded image locations. MARG's `inspect_layout(page)` attaches two low-level `pypdf` visitor callbacks—`visitor_text=text_run` and `visitor_operand_before=painted`—to extract exact MediaBox-normalized coordinates in a single pass.

Let the PDF page MediaBox have origin $(o_x, o_y) = (\text{left}, \text{bottom})$ and dimensions $(w, h) = (\text{width}, \text{height})$. Given an affine Current Transformation Matrix $\mathbf{C} = [a, b, c, d, e, f]$ and Text Matrix $\mathbf{T} = [t_0, t_1, t_2, t_3, t_4, t_5]$, MARG computes the anchor point $(x, y)$ in PDF user space and effective font height $s$ as:

$$x = a \cdot t_4 + c \cdot t_5 + e, \qquad y = b \cdot t_4 + d \cdot t_5 + f$$

$$s = |size| \cdot \sqrt{a^2 + b^2} \cdot \sqrt{t_0^2 + t_1^2}$$

The text run bounding box in PDF coordinates $[x,\; y - 0.3s,\; x + 0.57s \cdot |\text{raw}|,\; y + s]$ is then projected into top-left normalized viewport coordinates $[l, t, r, b] \in [0, 1]^4$ via `box(x, y, right, top)`:

$$l = \text{clamp}\!\left(\frac{x - o_x}{w}\right), \quad t = \text{clamp}\!\left(1 - \frac{\text{top} - o_y}{h}\right), \quad r = \text{clamp}\!\left(\frac{\text{right} - o_x}{w}\right), \quad b = \text{clamp}\!\left(1 - \frac{y - o_y}{h}\right)$$

Simultaneously, `painted(op, args, cm, tm)` intercepts PDF `Do` XObject invocations (filtering `/Subtype == /Image`) and `INLINE IMAGE` operators. Transforming the unit square $[0,1]^2$ through $\mathbf{C}$ yields the four corners $(e, f)$, $(a+e, b+f)$, $(c+e, d+f)$, $(a+c+e, b+d+f)$, whose min/max envelope produces the exact normalized bounding box of every raster image painted on the page (capped at `1,000` images and `40,000` text runs per page).

### 4.2 Vector Witness-Line Dimension Extraction (`dimensions.py`)

General Arrangement Drawings (GADs) encode structural spans and clearances not as tables, but as CAD vector strokes paired with floating numeric labels (`25 m`, `12.5 m`). Simply running regex over extracted PDF text yields unassociated numbers (`25 m` could be overall length, clear span, skew width, or a note example). MARG's `dimensions.py:page_content(page, number, drawing)` performs geometric association directly on the PDF vector path operators (`m` moveto, `l` lineto, `S/s/B/B*/b/b*` stroke, `n/f/F/f*` no-op/fill discard, `c/v/y/h/re` curve/close reset) when `drawing=True`, `page.rotation == 0`, and no `/XObject` masks the vector content:

![Vector Dimension Witness-Line and Crossing Architecture](../../assets/diagrams/arch_03_vector_dimension_crossings.png)

1. **Path Collection (Bounded at 3,500 segments):** Every stroked path segment $(x, y, u, v)$ is transformed via `point(x, y, cm)` into user space.
2. **Vertical Witness-Line Indexing:** Segments with $|u - x| < 0.5\text{ pt}$ and $|v - y| \ge 4\text{ pt}$ are indexed into `vertical[round(x)]` as vertical intervals $[\min(y, v), \max(y, v)]$.
3. **Horizontal Dimension-Line Verification:** Segments with $|y - v| < 0.5\text{ pt}$ and $|x - u| \ge 10\text{ pt}$ are accepted as valid dimension lines $(a, y, c)$ if and only if **both** endpoints $(x, y)$ and $(u, y)$ intersect vertical witness lines within a $\pm 1\text{ pt}$ horizontal and vertical tolerance (`round(x) - 1 .. round(x) + 1`, `low <= y + 1 and high >= y - 1`).
4. **Unambiguous Label Binding:** Candidate dimension strings matching `\d+(?:\.\d+)?\s*(?:m|mm|cm)` (up to `300` labels/page) at $(x_L, y_L)$ match a dimension line $(a, b, c)$ iff $a < x_L < c$ and $0 \le y_L - b \le 16\text{ pt}$. If `len(matches) != 1`, MARG abstains to avoid cross-binding stacked dimension tiers.
5. **Context Capture & Officer Candidate Flagging:** Up to `120` surrounding line segments within $[a - 16, c + 16] \times [b - 20, y_L + 20]$ are stored in `dimension['context']` for UI vector rendering (as seen in the `U-04` crossing view), and the block is emitted with `review_required=True` and `candidates=['clear_span_m', 'overall_length_m']` so an officer confirms whether the physical drawing stroke represents clear span or overall bridge length.

**Worked Example (`sample_crossing.pdf` & `04-crossings-u04.png`):**  
On `Crossing GAD.pdf` (Page 1), `page_content()` detects horizontal line $[a, b, c, b]$ bounded by two vertical witness ticks beneath the label `25 m` at $(x_L, y_L)$. It computes the MediaBox-normalized `bbox` (`[ (line[0]-left)/w, (top-y-12)/h, (line[2]-left)/w, (top-line[1]+5)/h ]`), packages up to 120 context vectors (abutment walls and deck profile), and links the `dimension candidate` block to crossing case `U-04`'s `drawing` slot.

### 4.3 Table Row Alignment & Cross-Page Continuation (`table_rows`)

MARG's `table_rows(cells, prior, page_no)` enforces strict geometric discipline to prevent garbled multi-column merges:
- **Line Clustering:** Sorts all text runs top-to-bottom (`-y`), then left-to-right (`x`), grouping runs into visual rows whenever consecutive $y$ coordinates satisfy $|\Delta y| \le 2\text{ pt}$.
- **Explicit Header Band Recognition:** A row is promoted to `header` only if it contains $\ge 2$ cells, at least one normalized key maps via `ALIAS` to `'asset_id'`, and at least one maps to `'span_m'`, `'width_m'`, `'quantity'`, `'rate'`, `'amount'`, or `'chainage_m'`.
- **Continuation Guard:** A page inherits `prior` (the active header from page $n-1$) **if and only if** the page contains an explicit continuation marker matching `\bcontinu(?:ed|ation)\b` (case-insensitive) and has `page.rotation == 0`. Without this marker, headers reset at page boundaries—verified by `test_native_table_continuation_requires_explicit_marker`.
- **Strict Column Alignment & Unmapped Flagging:** Data rows must match `len(line) == len(header)` and every cell must align horizontally within $|x_{\text{cell}} - x_{\text{col}}| \le 4\text{ pt}$ (and contain no embedded newlines). Any multi-cell row containing digits that fails these constraints is **never silently dropped**; its union bounding box is emitted as an `unmapped columns` review block (`Verify column headers and units.`).

### 4.4 32×32 Poppler Visual Residual Boxing (`residuals`)

Even if a PDF contains zero `/Image` XObjects and zero native text on a table, vector-drawn tables, scanned stamps rendered via Form XObjects, or vector-outlined fonts still leave visible ink on the rendered page. `pdf_layout.py:previews()` invokes Poppler's `pdftoppm -f <start> -l <end> -scale-to 768 -gray` in bounded 8-page windows (unlinking `.pgm` files immediately after copying into PIL so memory stays flat).

Then `residuals(image, covered)` executes a five-step visual accounting algorithm:
1. Convert the 768 px grayscale preview to luminance mode `'L'`.
2. **White-Out Masking:** Paint solid white (`fill=255`) rectangles over every covered native text run and `/Image` XObject bounding box, expanded by a `2 px` margin (`max(0, left*w - 2) .. right*w + 2`).
3. **Ink Thresholding:** Binarize remaining pixels: `255 if p < 205 else 0` (capturing dark ink marks while ignoring light scanner paper noise).
4. **32×32 Box Downsampling:** Resize the binary ink mask to a $32 \times 32$ grid using `Image.Resampling.BOX` (area-averaging filter). Any grid cell with average intensity $\ge 3$ (i.e., $\ge 3/255 \approx 1.18\%$ ink coverage in that tile) is marked `live`.
5. **4-Connected Component Grouping:** Perform Breadth-First Search (`deque`) over 4-neighbors `(x±1, y), (x, y±1)` of `live` tiles. Each connected cluster yields a normalized bounding box `[min_x/32, min_y/32, (max_x+1)/32, (max_y+1)/32]`, sorted top-to-bottom, left-to-right, and emitted as an `unassigned visual region` block (`review_required=True`).

**Why 32×32 Box Resampling?** On an A4 page at 768 px height, each grid tile covers roughly $24 \times 17\text{ px}$ (~6.6 mm × 9.3 mm). Single-pixel rendering anti-aliasing artifacts around masked text fall below the `< 3` tile average threshold, while genuine uncaptured tables, hand-drawn sketches, stamps, or vector-outlined numbers trigger contiguous tile clusters with sub-millisecond CPU cost.

---

## 5. Specialized Engineering Register Parsers (`cost_register.py` & `curve_register.py`)

Generic table extraction cannot distinguish an item's unit BOQ rate from the unit rate of a sub-component inside a Rate Analysis table—a distinction that causes catastrophic false positives in cost audits. MARG therefore pairs `table_rows()` with two specialized state-machine register parsers.

### 5.1 Cost & Rate Analysis Register Parser (`cost_register.py`)

`cost_records(runs, number)` operates on top-to-bottom (`sorted(lines.items(), reverse=True)`) native text runs and tracks three distinct `section_role` schemas:

1. **BOQ Line Items (`section_role='boq'`):** Triggered by a header containing all 7 required column keys (`row -> bill_row`, `item -> item_id`, `description -> description`, `ref -> scope`, `unit -> pay_unit`, `quantity -> quantity`, `rate (rs) -> rate`, `amount (rs) -> amount`, plus optional `specification`). Subsequent rows must align within `[left - 3, next_col - 2)` and satisfy the strict `MONEY` regex on `quantity`, `rate`, and `amount`:
   ```regex
   ^[+-]?(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?$
   ```
   This regex natively accepts both **Western grouping** (`1,234,567.89`) and **Indian 2,2,3 grouping** (`12,34,567.89`), stripping commas into exact `Decimal` strings (`numeric_value`).
2. **Rate Analysis Headers & Footers (`section_role='rate_analysis'`):** Initiated by a single-cell line matching `Rate analysis <item_id>`, capturing `Item: ... -> description`, `Unit: ... -> pay_unit`, `Specification: ... -> specification`, and `Rate per unit (Rs): ... -> analysis_rate`, plus optional `Direct cost (Rs): ... -> direct_cost` and `component_count`.
3. **Rate Component Sub-Tables (`section_role='rate_component'`):** Triggered inside an active `Rate analysis` block when a row exactly matches `['component', 'type', 'quantity', 'basic rate (rs)', 'amount (rs)']`. Five-column numeric component rows are linked to `analysis['item_id']` and verified for completeness (`complete` flag remains `True` only if no malformed line interrupts the table before `Direct cost (Rs):`).

Both BOQ and Rate Analysis records also capture single-occurrence page revision stamps (`Doc. No. ... Rev <id>`) into `document_revision`, ensuring `B02` (BOQ vs. Rate Analysis) never compares rates across mismatched document revisions.

### 5.2 Horizontal Curve Schedule & Plan Callout Parser (`curve_register.py`)

`curve_records(runs, page)` extracts both sides of NHAI alignment verification (`X04`) within native PDFs:
- **12-Column Curve Schedule (`section_role='curve_schedule'`):** Requires exact matching of all 12 canonical columns: `Curve` (`asset_id`), `PI Ch` (`pi_station`), `Delta (deg)` (`deflection_deg`), `R (m)` (`radius_m`), `Ls (m)` (`transition_m`), `e (%)` (`superelevation_pct`), `TS` (`ts_station`), `SC` (`sc_station`), `CS` (`cs_station`), `ST` (`st_station`), `Lc (m)` (`circular_length_m`), and `Dir` (`direction`). Rows must align within `[left - 3, next_col - 2)` and have `asset_id` matching `[A-Z][A-Z0-9]*-\d+` (e.g., `HC-01`).
- **Plan & Profile Callouts (`section_role='curve_plan'`):** Scans individual drawing text runs against the compiled `PLAN` regex:
  ```regex
  (?P<asset_id>[A-Z][A-Z0-9]*-\d+)\s+R\s*=\s*(?P<radius_m>[+-]?\d+(?:\.\d+)?)\s*m\s+Ls\s*=\s*(?P<transition_m>[+-]?\d+(?:\.\d+)?)\s*m\s+e\s*=\s*(?P<superelevation_pct>[+-]?\d+(?:\.\d+)?)\s*%\s+PI\s+(?P<pi_station>\d+\+\d{3}(?:\.\d+)?)\b
  ```
- **Revision Stamp Binding:** Matches `Doc. No. ... Rev <id>` or `REV: <id>` when unique on the page into `printed_revision`, enabling `validation.py:curve_plan_checks()` to enforce revision and PI-station parity before comparing `radius_m`, `transition_m`, and `superelevation_pct`.

---

## 6. Selective OCR, Failure Modes & Checkpointed Batch Scalability

### 6.1 Selective Crop vs. Full-Page Batch OCR (`MARG_ENABLE_OCR`)

Running full-page OCR blindly over 1,600+ PDF pages destroys throughput and introduces OCR transcription risk on crisp native tables. MARG restricts OCR execution (`MARG_ENABLE_OCR=1`) strictly to pages where native extraction is insufficient:

1. **High-Resolution Mixed-Page Crop Path:** When a page has native text (`text.strip()`), zero rotation, a valid preview, and **exactly one** embedded `/Image` XObject covering between `1%` and `70%` of the page area (`0.01 <= area <= 0.70`), MARG renders only that single page at `scale=2200` via `previews()`, crops strictly to the image's normalized rectangle `(x0, y0, x1, y1)`, and runs `_tesseract_tsv()` (`tesseract <img_path> stdout --psm 6 tsv`) on the PNG crop. Returned word boxes `(l, t, r, b)` are projected back into full-page normalized coordinates:
   $$l_{\text{page}} = \frac{x_0 + l \cdot w_{\text{crop}}}{W_{\text{hi}}}, \qquad t_{\text{page}} = \frac{y_0 + t \cdot h_{\text{crop}}}{H_{\text{hi}}}$$
   If the crop yields zero OCR lines (`crop_read = False`), the page automatically falls back to the full-page OCR queue (`test_empty_crop_retries_page_ocr`).
2. **8-Page Batch Fallback Path:** Any page with un-cropped images, empty native text (`not text.strip()`), page rotation (`page.rotation != 0`), or unassigned visual ink residuals (`source['role'] != 'drawing'`) is appended to `ocr_pages`. After the native scan pass, `ocr_pages` is sliced into 8-page sub-PDFs via `PdfWriter`, rendered at `scale=1800` (capped at 200 pages per `ocr()` call), and processed with `tesseract ... --psm 6 tsv`.

### 6.2 `OcrUnavailable` & Dependency Failure Modes

Rather than silently returning empty arrays when the OCR binary or Poppler renderer is absent, MARG surfaces explicit, retryable operational diagnostics:

| Failure Condition | Module & Guard | Emitted Evidence / Behavior | Checkpoint Caching Behavior |
|---|---|---|---|
| `MARG_ENABLE_OCR != '1'` | `ocr()` returns `[]`; `extract_pdf` skips OCR | `no native text` / `embedded image` remain `review_required=True` | Cached normally under `OCR='0'` key |
| `MARG_ENABLE_OCR == '1'` and `shutil.which('tesseract') is None` | `_tesseract_tsv()` / `ocr()` raises `OcrUnavailable` | `OCR crop unavailable` or `OCR unavailable` block (`review_required=True`) | **Excluded from checkpoint cache** (`retry_fields`) so future worker runs retry once Tesseract is installed |
| `pdftoppm` missing on `PATH` | `previews()` yields `None` | `render unavailable` block (`Visual coverage could not be measured.`) | **Excluded from checkpoint cache** (`retry_fields`) |
| `tesseract` subprocess timeout (`30 s`) or non-zero exit | Caught in `extract_pdf()` `except Exception` | `OCR crop unavailable` / `OCR unavailable` with exception class name | **Excluded from checkpoint cache** |
| Single page exceeds `ITEM_LIMIT` (`40,000` blocks) | `len(blocks) >= ITEM_LIMIT` in `extract_pdf()` | Rewinds page blocks, sets `coverage['overflow'] = n`, emits `limit reached` block | If `last is None and count > 1`, triggers `extract_batches()`; inside batching, triggers binary split `[first, mid]` & `[mid+1, last]` |

### 6.3 Checkpointed 24-Page Batching & Binary Split (`page_batches.py`)

When `len(pdf.pages) > 120` (or an unbatched upload hits `ITEM_LIMIT`), `extract_pdf` delegates to `page_batches.extract_batches()`. The batch engine solves three large-DPR scalability problems:

![Checkpointed 24-Page Batch Worker & Binary Split Architecture](../../assets/diagrams/arch_05_scalability_batch_worker.png)

1. **Deterministic Content-Addressed Cache Keys:** The cache directory under `.marg/checkpoints/` is keyed by the SHA-256 of `[identity, [pdf_sha256, role, MARG_ENABLE_OCR, pypdf_version, pdftoppm_path, tesseract_path, adapters_code_signature]]`. Any code change to any of the 7 extractor modules (`page_batches.py`, `extraction.py`, `cost_register.py`, `curve_register.py`, `pdf_layout.py`, `dimensions.py`, `validation.py`) automatically invalidates stale checkpoints.
2. **Header-Continuation Stamping & Atomic Persistence:** Each 24-page batch (`first..last`) hashes the incoming `continuation_header` (`stamp = sha256(json.dumps(header))[:16]`) into `{first}-{last}-{stamp}.json.gz`, writes via temporary file + atomic `tmp.replace(path)`, and stores the gzipped batch payload in immutable blob storage (`{identity}/extraction/{sha256}.gz`) retrievable via `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}`.
3. **Dense-Page Binary Subdivision & Workspace Compaction:** If a 24-page batch hits `ITEM_LIMIT` (`40,000` blocks) and `first < last`, `process(first, last)` recursively bisects into `[first, mid]` and `[mid+1, last]` down to single-page granularity if required. To keep transactional workspace JSON lean, `extract_batches()` re-keys block IDs per source upload (`uuid5(NAMESPACE_URL, source['id'] + '/' + old)`) and groups repetitive per-page `text`, `unmapped columns`, and `unassigned visual region` blocks into page-level summaries while preserving full cell-level blocks inside the downloadable `.json.gz` batch artifact.

---

## 7. Empirical Benchmarks & Officer Acceptance Verification

### 7.1 Multi-Corpus Benchmark Summary

MARG's extraction pipeline has been empirically benchmarked across four distinct corpora—controlled single/multi-page officer acceptance PDFs (`fixtures/officer-review/labels.json`), the standalone GAD vector drawing (`backend/marg/sample_gad.pdf`), the 1,614-page mixed NH-999 stress DPR (`test/Synthetic_DPR_NH999_Master.pdf`), and the 1,608-page 7-volume NH-48E evaluator corpus (`Sample_DPR_NH48E_Master.pdf`):

![Parsing Precision, Recall & Zero Silent Misses](../../assets/charts/03_parsing_precision_recall.png)

| Corpus / Benchmark Document | Pages / Size | Configuration | Elapsed Time | Throughput | Auto Precision | Auto Recall | Silent Misses | Output & Review Accounting |
|---|---|---|---|---|---|---|---|---|
| `sample_gad.pdf` | 1 p (Native) | `OCR=0` | `0.141 s` (`0.151 s` JSONL) | `0.141 s/page` | **100%** (`6/6`) | **100%** (`6/6`) | **0** | `6/6` span/dimension facts verified |
| `schedule.pdf` | 1 p (Native) | `OCR=0` / `OCR=1` | `0.251 s` (`0.197 s` JSONL) | `0.251 s/page` | **100%** (`2/2`) | **100%** (`2/2`) | **0** | `2/2` regions (`IoU >= 0.5`), `0` review items |
| `drawing.pdf` | 1 p (Native) | `OCR=0` / `OCR=1` | `0.120 s` (`0.189 s` JSONL) | `0.120 s/page` | **100%** (`1/1`) | **100%** (`1/1`) | **0** | `1/1` region (`IoU >= 0.5`), `0` review items |
| `corrected-drawing.pdf` | 1 p (Native) | `OCR=0` / `OCR=1` | `0.135 s` (`0.097 s` JSONL) | `0.135 s/page` | **100%** (`1/1`) | **100%** (`1/1`) | **0** | `1/1` region (`IoU >= 0.5`), `0` review items |
| `mixed-report.pdf` | 2 p (1 native + 1 scan) | `OCR=1` | `2.902 s` (`2.775 s` JSONL) | `1.451 s/page` | **100%** (`1/1`) | **50%** (`1/2`) | **0** | `1/2` regions `IoU >= 0.5`; `3` review items (`0` unflagged misses) |
| `scanned-drawing.pdf` | 1 p (Raster scan) | `OCR=1` | `21.212 s` (`17.632 s` JSONL) | `21.212 s/page` | N/A (abstained) | **0%** (`0/1`) | **0** | `3` review items (`0` unflagged misses) |
| `Synthetic_DPR_NH999_Master.pdf` | 1,614 p (`4,183,151` B) | Native + Poppler residuals (`OCR=0`) | `173.446 s` (extract) + `0.987 s` (validate) | `0.107 s/page` | — | — | **0** page drops | `68` batches (24p), `80.94 MiB` `tracemalloc` peak, `27,874` blocks/facts, `3,305` records, `90` assets, `2,897` checks, `16` observations |
| `Synthetic_DPR_NH999_Master.pdf` | 1,614 p (`4,183,151` B) | Native-only (`OCR=0`, no Poppler) | `95.2 s` | `0.059 s/page` | — | — | **0** page drops | `68` batches, `1,691` structured records, `32,370` flagged regions, `3,228` grouped/individual review items; `RW-502` `-361 INR/cum`; `41` curves (`123` checks: `118` pass, `5` diff) |
| `Sample_DPR_NH48E_Master.pdf` | 1,608 p (7 Volumes) | Evaluator Generator (`seed=20261206`) | — | — | — | — | `0` sparse pages | `103` seeded defects (`19` Critical, `69` Major, `11` Minor, `4` Advisory; `0` unmatched locations) |

![NH999 Pipeline Throughput and Memory Footprint](../../assets/charts/02_nh999_pipeline_throughput.png)

### 7.2 Analysis of the `NH999` Scaling & `RW-502` / `X04` Extraction Proof

The `Synthetic_DPR_NH999_Master.pdf` (SHA-256 `da06b398e5f884315c221fb4d2f92d3a61ae4b625be6ba9e4882ad404315b53b`) benchmark highlights why bounded batching and role-isolated register parsers are essential:
- **Throughput Scaling:** At `0.059 s/page` native-only (`95.2 s` total) and `0.107 s/page` with full Poppler visual residual boxing (`173.446 s` total), the Python heap peak remained **`80.94 MiB`** across all 1,614 pages—confirming $O(1)$ per-batch memory overhead with respect to document length because `previews()` unlinks rendered `.pgm` rasters every 8 pages and `extract_batches()` flushes each 24-page checkpoint to gzipped blob storage.
- **Cross-Volume Within-Document Cost Extraction (`RW-502`):** Inside the single 1,614-page master PDF, `cost_records()` located BOQ line `R0012` (`item_id='RW-502'`, unit `cum`, rate `8,659` INR) on master **Page 955** and located `RW-502`'s Rate Analysis summary (`Rate per unit (Rs): 9,020`) on master **Page 1147**—emitting a signed `-361 INR/cum` discrepancy at `0.01` tolerance without cross-contaminating component unit rates.
- **Multi-Page Curve Extraction (`X04`):** `curve_records()` parsed all `41` horizontal curves from the schedule tables and all `41` corresponding plan annotations across the drawing pages, enabling `123` parameter comparisons (`radius_m`, `transition_m`, `superelevation_pct`: `118` pass, `5` diff at zero tolerance).
- **Officer Acceptance Incremental Revision (`test_officer_pdf_review_acceptance`):** Uploading initial `schedule.pdf` + `drawing.pdf` (`3` pages) took `0.509 s` (`99.8 MiB` sampled process RSS); replacing `drawing.pdf` with `corrected-drawing.pdf` (`1` page) took `0.173 s` and invalidated only `1` of `5` checks (`changed=True`), reusing the normalized snapshot of unchanged sources.

### 7.3 Understanding `evaluate_parsing.py` Precision vs. Abstention

In `evaluate_parsing.py` (`officer-review/labels.json`), `scanned-drawing.pdf` reports `facts_correct=0`, `automatically_assigned=0`, `automatic_recall=0.0`, and `misses_on_unflagged_pages=[]` (`3` review items flagged). This is **intentional safety behavior**, not a parser failure:
- `extract_pdf()` isolates OCR output into `field='OCR candidate'` blocks with `review_required=True` (`method='ocr'`).
- `source_facts()` marks `review_required=True` blocks as `usable=False`.
- Because `evaluate_parsing.py` scores *only* `f['usable']` facts for automatic precision/recall while checking that every missed ground-truth region lies on a flagged page (`misses_on_unflagged_pages`), MARG guarantees **100% precision on automated facts** and **0% silent misses** on scanned content. Once an officer confirms the bounding-box crop via `/evidence/{block_id}/review` (`disposition='mapped'`), the resulting `officer_verified` record becomes `usable=True` and immediately participates in revision validation.

---

## 8. Failure-Mode Matrix & Officer Disposition Governance

Every production extraction failure mode in MARG is mapped to an explicit containment boundary and deterministic recovery path:

| Failure Mode | Trigger Condition | Guard Mechanism | Resulting Source / Block State | Recovery / Officer Action |
|---|---|---|---|---|
| **Path Traversal / Zip Bomb** | `../` entry, symlink, encrypted entry, or $> 24\text{ MiB}$ / $> 100$ files | `safe_zip()` streaming byte counter & POSIX path check | `source['status'] = 'quarantined'`, `children.clear()` | Re-package clean archive and re-upload |
| **Encrypted PDF** | `pdf.is_encrypted == True` | `extract_pdf()` raises `ValueError` | `source['status'] = 'failed'`, diagnostic recorded | Upload authorized decrypted PDF |
| **Ambiguous Comma Grouping** | Single comma without decimal (e.g., `12,345`) | `validation.py:normalize()` regex check | `value=None, unit=None, status='unresolved'` | Officer disambiguates decimal vs thousands |
| **Unevaluated Excel Formula** | Cell contains `<f>` formula tag | `workbook.py` preserves `formula`; `source_facts()` gates `usable=False` | Fact recorded with `formula` string and `status='unresolved'` | Export static values or verify formula logic |
| **Rotated PDF Layout** | `page.rotation != 0` | `extract_pdf()` skips `table_rows`/`cost`/`curve`/`residuals` | `rotated layout` block (`[0,0,1,1]`, `review_required=True`) + queued for OCR | Officer inspects rotated preview or uploads unrotated PDF |
| **Unmapped Aligned Columns** | Multi-cell numeric row fails header alignment ($\Delta x > 4\text{ pt}$) | `table_rows()` captures union bbox | `unmapped columns` block (`review_required=True`) | Officer reviews bbox preview and maps fields |
| **Uncovered Ink / Stamps** | Ink $> 1.18\%$ in $32\times32$ grid outside native text & XObjects | `residuals()` BFS clustering | `unassigned visual region` block (`review_required=True`) | Officer marks `decorative`, `unreadable`, or `mapped` |
| **Tesseract / Poppler Outage** | Missing binary or subprocess error when `OCR=1` | `OcrUnavailable` exception caught per batch/crop | `OCR unavailable` / `render unavailable` block; **not cached** | Restore worker binary; next batch run retries automatically |
| **Dense Page Block Overflow** | `len(blocks) >= 40,000` (`ITEM_LIMIT`) | `extract_pdf()` rewinds page & triggers `extract_batches()` binary split | `coverage['overflow']` splits 24p batch down to 1p; if single page still overflows, emits `limit reached` | Inspect original PDF page directly |

---

## 9. Extracted Evidence in the MARG User Interface

To make extraction accounting actionable for NHAI Regional Officers, Authority Engineers, and Independent Engineers, MARG exposes four specialized UI surfaces backed directly by the extraction ledger:

| U-04 Crossing Vector Dimension Extraction (`/crossings`) | Evidence Region Inspector (`/evidence`) |
| :---: | :---: |
| ![U-04 Crossing Vector Dimension Extraction](../../assets/screenshots/04-crossings-u04.png) | ![Evidence Inspector](../../assets/screenshots/11-evidence-inspector.png) |

1. **Crossings & Vector Dimension Binding (`/crossings`, `04-crossings-u04.png`):** Displays vector witness-line candidates (`25 m`) alongside their `context` vector sketches and links them directly to crossing dossier slots (`request`, `decision`, `schedule`, `drawing`, `takeoff`, `boq`).
2. **Evidence Region Inspector (`/evidence`, `11-evidence-inspector.png`):** Renders per-source coverage banners (`X of Y pages inspected`, `structured rows extracted`, `regions flagged`, `items awaiting review`), provides downloadable 24-page `.json.gz` batch archives, overlays `#e55517` bounding boxes on on-demand `1400 px` Poppler PNG previews (`/preview`), and hosts the `RegionReview` disposition form (`mapped`, `decorative`, `unreadable`).

| Data Explorer (`/data`) | Cost & BOQ Register Extraction (`/cost`) |
| :---: | :---: |
| ![Data Explorer](../../assets/screenshots/13-data-explorer.png) | ![Cost BOQ Audit](../../assets/screenshots/06-cost-boq-audit.png) |

3. **Data Explorer (`/data`, `13-data-explorer.png`):** Paginates across all normalized claims (`raw`, `value`, `unit`, `status`, `formula`, `locator`) with instant filtering by keyword, asset, or source and formula-injection-safe CSV export (`csv_safe()`).
4. **Cost & BOQ Audit (`/cost`, `06-cost-boq-audit.png`):** Surfaces `boq_coverage` telemetry (`received`, `evaluated`, `insufficient`, `arithmetic active`) and cross-references extracted `B01`–`B04` cost blocks back to exact PDF page numbers and Excel cell coordinates.

---

## 10. Conclusion & Verified Readiness Assessment

MARG's Automated Information Extraction subsystem satisfies NHAI Problem Statement Area (i) with rigorous engineering discipline. By combining magic-byte format dispatch, `defusedxml` OOXML parsing, `pypdf` CTM layout capture, vector witness-line association, 32×32 Poppler visual residual boxing, selective crop/batch Tesseract OCR with explicit `OcrUnavailable` handling, and 24-page checkpointed batching, the system eliminates silent truncations and hallucinated numbers on multi-thousand-page DPRs. Verified by **47/47 passing `pytest` tests** (`45.80 s`), `evaluate_parsing.py` acceptance runs (`100%` native precision/recall, `0` silent misses), and the 1,614-page `NH999` stress test (`173.446 s`, `80.94 MiB` peak Python heap), the extraction engine provides a cryptographically traceable, officer-auditable foundation for downstream technical and financial validation.


---

## 11. Appendix: Multi-Format Adapter Risk Matrix & 7-Volume Extraction Coverage

### 11.1 Format-by-Format Security & Precision Boundary Matrix

| Input Format / Extension | Magic-Byte / Signature Check (`identify`) | Primary Extractor | Security / Resource Guard | Unresolved / Abstention Output |
|---|---|---|---|---|
| **PDF (`.pdf`)** | `%PDF-` header (`L21`) | `extract_pdf()` + `pdf_layout.py` + `page_batches.py` | Encrypted PDF rejected (`failed`); `ITEM_LIMIT=40,000`; `24p` batch bisection; `45 s` Poppler timeout | `rotated layout`, `unmapped columns`, `unassigned visual region`, `OCR candidate`, `no native text` |
| **Excel (`.xlsx`, `.xlsm`)** | `PK\x03\x04` ZIP + `xl/workbook.xml` | `workbook.py` (`defusedxml`) + `extraction.py` | External XML rels ignored; XXE blocked; `24 MiB` cap; hidden sheets still audited | Formula cells (`<f>`) tagged `usable=False`; embedded charts/media emit `embedded object` |
| **CSV / TSV (`.csv`, `.tsv`)** | Null-byte binary rejection (`L31`) | `csv.reader` + `unpack_rows()` | `ITEM_LIMIT = 40,000` rows/cells per source; exact `R{row}C{col}` locator | Ambiguous numeric strings (`"3,50"`) emit `status='unresolved'` |
| **Word / PowerPoint (`.docx`, `.pptx`)** | `PK\x03\x04` ZIP + `word/` or `ppt/` | `defusedxml` XML paragraph & table reader | `safe_zip` size/count caps; external links ignored | Embedded media (`word/media/`, `ppt/media/`) flagged as `embedded object` (`review_required=True`) |
| **AutoCAD DXF (`.dxf`)** | ASCII/UTF-8 text + `ezdxf.readfile` | `extraction.py` DXF entity walker | Entity count bounded; invalid syntax fails cleanly | `TEXT`/`MTEXT` indexed; geometry/block inserts flagged `review_required=True` |
| **GeoJSON / GIS (`.geojson`, `.kml`, `.gpx`)** | JSON/XML structural schema | `geo_features()` / `defusedxml` | Max `5,000` features, `10,000` coords/line, `100` parts, lat/lon range `[-90..90]`, `[-180..180]` | Out-of-bounds or degenerate geometries flagged with diagnostic warning |
| **Raster Images (`.png`, `.jpg`, `.tiff`, `.webp`)** | Binary header signature (`L22–L25`) | Pillow metadata + optional `_tesseract_tsv` | `Image.MAX_IMAGE_PIXELS = 26,000,000`; `30 s` Tesseract timeout | Emits `OCR candidate` or image `review_required=True` block (`0` unverified auto-facts) |
| **Compressed Archives (`.zip`)** | `PK\x03\x04` signature | `safe_zip()` streaming extractor | `<= 100` files, `<= 24 MiB` total streamed bytes, `depth < 2`, blocks `..`/symlinks/encrypted | Quarantines violating archives (`status='quarantined'`, `children.clear()`) |

### 11.2 Seven-Volume NH-48E Extraction Profile (`Sample_DPR_NH48E_Master.pdf`)

Across a full 7-volume NHAI DPR submission (`1,608` pages in `Sample_DPR_NH48E_Master.pdf`, `seed=20261206`), MARG's extraction adapters target distinct domain structures per volume:
- **Volume I (`Main Report`, `70` pages):** `text_rows()` and `table_rows()` extract salient project limits (`120+000` to `168+500`), structure count summaries (`15` minor bridges vs `14` in Schedule B), total LA area (`+6.57 ha` mismatch), and 49 kilometre-wise inventory tables (`Km 12` `Rolling` vs `Plain`).
- **Volume II (`Design Report`, `200` pages):** `curve_register.py` parses Table `2.1` (all `42` horizontal curves `HC-01`..`HC-42`) and individual curve design sheets; `table_rows()` captures Table `3.1` (`97` VIPs), Table `6.2`/`6.3` pavement design traffic (`P3` MSA discrepancy), Table `9.1` culverts (`CV-088` skipped), and `41` non-culvert structure design sheets (`VUP-03` `5.00 m`, `MNB-08` `10.50 m`).
- **Volume III (`Technical Schedules`, `166` pages):** Extracts Schedules A–E (`A-1` project end `168+850` defect, `B-1`..`B-6` structure/culvert/junction/TCS/pavement schedules, `49` km-wise schedule sheets, `41` structure data sheets, and `120` culvert data sheets).
- **Volume IV (`Survey & Investigation Reports`, `508` pages):** Batch-processed in `24`-page checkpoints (`page_batches.py`) covering 7-day hourly traffic counts (`TC-04` Day 7 missing), O-D & axle-load tables, `971` cross-sections, `96` subgrade lab test sheets, `108` borehole logs (`MJB-04`/`MNB-12` shallow bore depth), hydrology sheets (`MJB-02`/`MNB-10` HFL mismatch), and `40` material source sheets (`BA-17` blank `--`).
- **Volume V (`BOQ & Cost Estimate`, `237` pages):** `cost_register.py` parses the Abstract of Cost (`Utility shifting: To be furnished`), all `1,159` BOQ lines across `CH-1`..`CH-12` (detecting `B01` product errors, duplicate rows, and chapter subtotal mismatches), and all `49` Rate Analysis breakdowns (`B02`–`B04` joins).
- **Volume VI (`Engineering Drawings`, `319` pages):** `curve_register.py` extracts plan annotations (`HC-12`, `HC-22`, `HC-33` radius `+50 m` mismatch), `dimensions.py` extracts vector witness-line dimensions, `inspect_layout()` captures Plan & Profile / GAD text (`VIP-020`, `MNB-08`), and `residuals()` flags vector details requiring officer visual confirmation.
- **Volume VII (`Environmental, Social & Utility`, `108` pages):** Extracts statutory clearance status (`Forest clearance: TBD`), `900` trees, `53` village profiles, `1,022` LA plots, and `720` utility shifting items (`Total estimated utility shifting cost`).
