# MARG — Criterion 1: Innovation Level

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Project Report: Proof-Carrying Architecture, Deterministic Verification, and Spatial Corridor Governance

**Project:** MARG (*Multi-source Audit & Road Governance*)  
**Submission Track:** NHAI Innovation Hackathon 8.0 — Detailed Project Report (DPR) Automated Review & Governance  
**Evaluation Criterion:** Criterion 1 — Innovation Level (`30` Marks Weight)  
**Verified Codebase Baseline:** `backend/marg/` (Python 3.13 / FastAPI), `frontend/src/` (Next.js 16.5.0 / React 19 / TypeScript / Three.js / MapLibre / deck.gl / Cytoscape / ECharts), `supabase/migrations/202612020001_marg.sql`  
**Live Presentation Reference:** `https://marg.24070579.workers.dev/`

---

## 1. Executive Summary & Innovation Thesis

National Highway Detailed Project Reports (DPRs) routinely span 1,200 to 2,500 pages across seven heterogeneous volumes: Main Design Reports, Technical Schedules, Geotechnical and Traffic Surveys, Priced Bills of Quantities (BOQs) with Rate Analyses, General Arrangement Drawings (GADs), and Environmental/Social/Utility Annexures. Under conventional manual appraisal—and equally under naive Large Language Model (LLM) summarization wrappers—engineers face an epistemic failure: **claims about spans, carriageway widths, horizontal curve radii, crossing approvals, and unit rates drift silently across volumes, while review tools cannot prove whether a passing verdict reflects verified agreement or a missed extraction.**

MARG introduces a **proof-carrying, epistemic-abstention architecture** for highway DPR governance. Rather than using generative AI to guess compliance or synthesize ungrounded narratives, MARG separates *document parsing* from *deterministic engineering verification* and enforces five core architectural innovations verified in running code:

1. **Deterministic Fixed-Point Verification with Explicit Abstention (`validation.py`):** Every quantitative reconciliation—across structure schedules, CAD/PDF drawings, BOQ line extensions, rate analyses, and horizontal curve registers—executes in exact Python `decimal.Decimal` arithmetic with strict Indian `2,2,3` lakhs/crores and Western comma disambiguation. Whenever a counterpart document is absent, a unit is missing, a chainage reference system (`design` vs `existing` vs `unspecified`) is ambiguous, or duplicate values collide, MARG refuses to emit a pass and explicitly records `insufficient_evidence`.
2. **Proof-Carrying Observations with Dual Source Locators & Pixel Bounding Boxes (`api.py`, `pdf_layout.py`):** Every machine-proposed observation binds an exact calculation trace (e.g., `|30 − 25| = 5 m. Tolerance 0.10 m.`) to immutable input fact IDs, file/page/cell locators, and normalized `[left, top, right, bottom]` bounding boxes rendered live over original PDF pages via Poppler (`pdftoppm`) without trusting OCR prose alone.
3. **Vector PDF Witness-Line Dimension Extraction & Crossing Appraisal Simulator (`dimensions.py`, `crossings.py`):** Instead of sending engineering drawings to error-prone vision-LLM classifiers, MARG hooks directly into PDF graphics path operators (`m`, `l`, `S`/`s`) and text transformation matrices (`cm`, `tm`) to pair horizontal dimension lines with vertical witness lines and embedded text labels. Coupled with a 10-slot Crossing Appraisal Register, officers link consultation approvals to schedules, drawings, take-off sheets, and BOQ rates, then run exact `Decimal` commercial what-if simulations before contract award.
4. **Content-Addressed Revision Fingerprinting & Deduplicated Lineage (`validation.py`):** Replacing a DPR volume (e.g., uploading Revision 2 of a GAD register) invalidates only the superseded source facts, preserves unchanged facts, computes SHA-256 policy and proof fingerprints (`[rule_version, category, outcome, trace, input_ids]`), deduplicates unchanged checks into `check_results`, preserves officer decisions across identical proofs, and strictly gates observation resolution (`can_resolve`) on a passing recheck in the current revision.
5. **Interactive 3D Corridor Digital Twin, Evidence Graph, & Scroll-Driven Isometric Governance UX (`corridor3d.tsx`, `landing.tsx`):** Spatialized corridor structures (`Bridge`, `Underpass`, `Culvert`, `Roadway`) are projected from GeoJSON alignments and schedule coordinates into an interactive Three.js 3D twin synchronized with MapLibre GL + deck.gl geospatial layers, Cytoscape provenance graphs, and a 121-frame progressive WebP isometric landing narrative.

MARG's claims are verified across **47 / 47 passing `pytest` tests**, live multi-tenant Supabase execution, a **1,614-page `NH-999` stress benchmark** (`173.446 s` full / `95.2 s` native extraction, `0.987 s` validation across `2,897` checks), and a rebuilt **1,608-page 7-volume `NH-48E` ground-truth DPR** containing **103 seeded defects**.

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

---

## 2. Problem Analysis & Structural DPR Failure Modes

Reviewing a multi-volume NHAI DPR is fundamentally a cross-document integrity and governance problem, not a text-comprehension exercise. Field and desk appraisals break down across six recurring failure modes that existing PDF readers, spreadsheet macros, and LLM chatbots fail to solve safely.

### 2.1 Taxonomy of DPR Appraisal Failure Modes

| Failure Mode ID | Engineering Failure Pattern | Real-World NHAI Impact | Why Conventional Tools & Naive LLMs Fail | MARG Architectural Countermeasure |
| --- | --- | --- | --- | --- |
| **FM-01: Cross-Volume Numerical Drift** | A bridge span or width in Volume III (*Technical Schedules*) disagrees with Volume VI (*GAD Drawing*) or Volume II (*Design Report*)—e.g., `B-07` listed at `30 m` in schedule vs `25 m` on GAD. | Contractor quotes against `25 m` while schedule commits `30 m`, triggering post-award Variation Orders (VOs) and arbitration. | Ctrl+F misses drawing text or different units (`ft`, `mm`); LLMs hallucinate equivalence or lose page provenance across 1,600 pages. | Normalized `Decimal` cross-role comparison (`evaluate()`) binding immutable `source` + `locator` + `bbox` into proof-carrying `Observations`. |
| **FM-02: Silent Coverage & Scan Blind Spots** | Scanned annexures, rotated CAD sheets, embedded Excel charts, or omitted drawing sheets (`B-14` awaiting GAD) are skipped silently. | Unchecked structures pass appraisal by default; missing drawings are discovered only during construction mobilization. | Text-only extractors return empty strings without diagnostics; LLMs summarize whatever text exists and imply full coverage. | Explicit coverage accounting (`COVERAGE` rule, `residuals()` 32×32 ink-tile clustering, `review_required=True`, `insufficient_evidence` abstention). |
| **FM-03: Chainage Reference-System Collisions** | Structures use mixed *existing* vs *design* chainages (or omit the reference system entirely after realignment), causing false merges or false mismatches. | A culvert at existing Ch. `18+200` is erroneously compared against a bridge at design Ch. `18+200`. | Naive string matching on `B-07` or `18+200` conflates distinct coordinate frames without warning. | Strict composite identity `"{system}:{ASSET_ID}"` (`validation.py:105`); comparisons with `unspecified` system halt with `insufficient_evidence`. |
| **FM-04: BOQ Arithmetic, Rounding & Rate-Analysis Drift** | Quantity × Rate mismatches (`E-02`: `130 × 4,500 = 5,85,000` vs `5,70,000`), Indian `2,2,3` comma misreads (`1,25,000`), unverified Excel formulas, or BOQ unit rates diverging from Volume V Rate Analysis (`RW-502`: `8,659` vs `9,020 INR/cum`). | Direct financial leakage, inflated estimates, or unbalanced contractor bids exploiting rate-analysis gaps. | IEEE-754 `float` introduces binary rounding drift; Western regexes drop Indian lakhs; spreadsheets hide stale cached formula values. | `Decimal` exact arithmetic, display-precision ULP bounds (`B03`/`B04`), Indian `2,2,3` regex, OOXML formula suppression (`usable=False`), and `B01`–`B04` cost joins. |
| **FM-05: Unfulfilled Crossing Commitments** | Public consultations or state authorities approve an underpass (`U-04`), yet the structure is omitted from the Structure Schedule, GAD, Take-off, or priced BOQ—or approved conditionally without tracking sign-off. | Post-award public agitations, corridor blockades, and unbudgeted extra structures (`Change of Scope`). | Consultation minutes live in prose PDFs disconnected from CAD dimensions and Excel BOQ tables. | 10-slot Crossing Appraisal Register (`crossings.py`) with vector GAD dimension linking, provenance origin tracking, and `Decimal` commercial impact preview. |
| **FM-06: Revision Regression & Audit Erasure** | Consultant submits Revision 2 fixing `B-07` to `30 m`, but inadvertently introduces a width discrepancy on `C-12` (`7.6 m` vs `8.0 m`), or officers resolve findings verbally without recheck proof. | Resolved findings cannot be audited later; new defects introduced in revised drawings slip past spot checks. | Overwriting files destroys prior traces; manual trackers allow officers to mark issues "Closed" without a passing re-check. | Content-addressed `revision()` fingerprinting, `check_results` deduplication, historical trace retention, and `passing_recheck()` `409` resolution gate. |

### 2.2 Epistemic First Principles: Why MARG Refuses to Guess

Most document-AI prototypes optimize for *apparent recall* by forcing an LLM or heuristic parser to emit an answer for every page. In public infrastructure governance—where a single false pass on a ₹500 crore highway package creates legal liability—**an unverified guess is strictly worse than an explicit abstention**. MARG therefore enforces three epistemic invariants across its entire pipeline:

- **Invariant 1 (No Silent Drops):** Every byte uploaded is hashed (`SHA-256`), persisted in immutable object storage (`marg-private` or `.marg/objects/`), and inspected for native text, vector paths, embedded XObjects, annotations, and visual ink residuals. Any region that cannot be deterministically mapped enters the officer evidence review queue (`review_required=True`).
- **Invariant 2 (Strict Separation of Machine Proposal vs Human Decision):** Algorithms generate `machine_proposed` observations with full mathematical traces. Only an authorized `officer` or `owner` can transition an observation to `confirmed`, `rejected`, `needs_verification`, `clarification_requested`, or `resolved`—and `resolved` is programmatically blocked (`HTTP 409`) unless a subsequent revision proves the underlying check now passes.
- **Invariant 3 (No `eval()` and No Unbounded Float Math):** All rule evaluation uses a constrained declarative DSL (`compare`, `minimum`, `product`) over `NUMERIC` fields in `Decimal` fixed-point space, completely eliminating floating-point drift and arbitrary code execution risks.

---

## 3. Multi-Layer Architecture & Innovation Walkthrough

MARG is structured as a decoupled three-tier governance platform: an edge-served static React/Next.js SPA (`frontend/`), a deterministic FastAPI verification engine (`backend/marg/api.py`, `validation.py`, `extraction.py`, `dimensions.py`, `crossings.py`), and a dual-mode persistence layer supporting both zero-setup local SQLite and multi-tenant PostgreSQL/Supabase (`repository.py`, `worker.py`).

![MARG Proof-Carrying Validation Pipeline](../assets/diagrams/arch_02_innovation_proof_pipeline.png)

### 3.1 The Proof-Carrying Pipeline (`arch_02_innovation_proof_pipeline.png`)

Data flows through six deterministic stages between document upload and governance export:

1. **Universal Intake & Quarantine (`extraction.py`):** Accepts PDFs, CSV/TSV, XLSX/XLSM, DOCX/PPTX, DXF, GeoJSON/JSON, KML/GPX/XML, raster images (`PNG`, `JPEG`, `TIFF`, `WebP`), and ZIP bundles (up to 20 files / 24 MiB combined). Magic-byte inspection (`identify()`), streaming ZIP decompression (`safe_zip()`), and `defusedxml` XML parsing quarantine malformed or malicious payloads before extraction begins.
2. **Multi-Modal Layout & Vector Extraction (`extraction.py`, `pdf_layout.py`, `dimensions.py`, `cost_register.py`, `curve_register.py`):** Native PDF pages are traversed via `pypdf` visitor callbacks (`inspect_layout()`, `page_content()`) to capture positioned text runs with exact `[x, y, raw, bbox]` coordinates, painted XObject image boxes, vector horizontal dimension strings, BOQ/rate-analysis registers, and horizontal curve schedules/plans. Pages exceeding 120 pages or `ITEM_LIMIT` (`40,000` blocks) automatically checkpoint into 24-page gzipped batches (`page_batches.py`). When `pdftoppm` is present, Poppler renders grayscaled previews (`scale=768`) to compute 32×32 ink-residual clusters (`residuals()`), flagging any visible marks outside mapped text and images.
3. **Canonical Normalization & Identity Isolation (`validation.py`):** Raw cell strings pass through `normalize()`, which strips unambiguous Western/Indian thousands separators, rejects single-comma decimal ambiguities (`3,50`), parses highway chainage (`12+400`, `CH. 121 + 058`, `km 121.058`), and converts linear units (`m`, `mm`, `cm`, `km`, `ft`) into canonical metres (`m`). Each row constructs a composite asset key `"{system}:{ASSET_ID}"` only when a single unique `asset_id` and at most one `chainage_system` are present without Excel formulas.
4. **Deterministic Evaluation & Abstention (`validation.py`):** `evaluate()` indexes usable facts by `(asset, role, key)` and evaluates `COVERAGE`, `product` (`B01`), `compare` (schedule vs drawing/report), `embedded_cost_checks` (`B01`–`B04`), and `curve_plan_checks` (`X04`). Any missing, duplicate, or `unspecified`-system operand yields `insufficient_evidence` instead of a synthetic pass or crash.
5. **Revision Fingerprinting & Observation State Machine (`validation.py`, `api.py`):** Every check receives a SHA-256 fingerprint over `[rule_version, category, outcome, trace, input_ids]`. Unchanged checks reuse existing UUIDs and reference deduplicated `check_results`. Failed checks spawn `machine_proposed` observations; when a superseding file fixes a discrepancy, the prior observation transitions to `current=False, revalidation='pass'`, unlocking `can_resolve=True`.
6. **Spatial Twin, Crossing Register & Audit Export (`corridor3d.tsx`, `crossings.py`, `api.py`):** Verified assets, observations, crossings, and PostGIS field tasks populate the 3D corridor digital twin, MapLibre/deck.gl corridor map, Cytoscape evidence graph, and formula-safe CSV/JSON audit exports (`csv_safe()`).

### 3.2 Vector Dimension Extraction & Crossing Appraisal (`arch_03_vector_dimension_crossings.png`)

![Vector Dimension Extraction and Crossing Appraisal Simulator](../assets/diagrams/arch_03_vector_dimension_crossings.png)

Engineering drawings in highway DPRs frequently embed span, clearance, and width dimensions as vector linework alongside text labels—for example, `25 m` or `30 m` centered above a horizontal dimension line bounded by two vertical witness ticks. In `backend/marg/dimensions.py`, MARG reconstructs these geometric associations directly from PDF content streams without invoking OCR or vision models, and feeds them directly into the 10-slot Crossing Appraisal workflow (`backend/marg/crossings.py`).

---

## 4. Core Innovation Pillars & Engineering Design

### 4.1 Deterministic `Decimal` Arithmetic & Indian `2,2,3` Number Normalization

Highway BOQs and cost registers in India mix Western grouping (`1,250,000.00`), Indian lakhs/crores `2,2,3` grouping (`1,25,000`, `12,50,000`), mixed metric/imperial units (`30 m`, `2500 mm`, `12.5 ft`), and European/ambiguous single-comma notations (`3,50`). Using binary IEEE-754 floating-point arithmetic (`float`) introduces representation drift (e.g., `0.1 + 0.2 != 0.3`), which violates strict `0.01` INR BOQ tolerances at scale.

MARG solves this in `backend/marg/validation.py` (`decimal()` and `normalize()`, lines 45–87):
- **Bounded Fixed-Point Parsing:** `decimal(value)` converts strings via `Decimal(str(value).strip())` and rejects non-finite values (`NaN`, `Infinity`) or magnitudes exceeding `1e15`.
- **Unambiguous Comma Disambiguation:** When `,` appears in a numeric field, `normalize()` tests two mutually exclusive regular expressions:
  - Western thousands: `[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?`
  - Indian `2,2,3` lakhs/crores: `[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?`
  - Crucially, if a string contains **exactly one comma and no decimal point** (e.g., `"3,50"` or `"12,500"` where European decimal comma vs ungrouped thousands could be confused unless 3 trailing digits match, and specifically `text.count(',') == 1 and '.' not in text` is rejected in `validation.py:63`), MARG refuses to guess and returns `(None, None)`, routing the cell to `unresolved` review.
- **Display-Rounding Precision Bounds (`B03` / `B04`):** Printed rate-analysis tables round intermediate quantities and rates to 2 or 3 decimal places. Rather than flagging false positives due to printed rounding, `embedded_cost_checks()` (`validation.py:332–348`) computes exact interval-arithmetic rounding bounds from each `Decimal` exponent:
  $$\delta_v = \frac{10^{\text{exponent}(v)}}{2}, \qquad \text{tol}_{B03} = |r|\delta_q + |q|\delta_r + \delta_q\delta_r + \delta_a$$
  where $q$ is `component_quantity`, $r$ is `component_rate`, and $a$ is `component_amount`. Similarly, for direct-cost subtotals (`B04`), $\text{tol}_{B04} = \sum_i \delta_{v_i}$ across all component amounts and the printed footer. This guarantees zero false-positive rounding alerts while catching genuine arithmetic errors even of ₹0.02.

### 4.2 Chainage Reference-System Isolation & Epistemic Abstention

In highway widening and bypass DPRs, an existing corridor alignment (`existing` chainage) and a proposed realignment (`design` chainage) often share overlapping station numbers (e.g., `18+200`) at completely different geographic locations. Furthermore, spreadsheets frequently omit the `chainage_system` column.

MARG prevents cross-system contamination in `source_facts()` (`validation.py:100–105`) and `evaluate()` (`validation.py:253–257`):
1. Every table row inspects all `asset_id` aliases (`asset_id`, `structure_id`, `bridge_id`, `item_id`, `item_code`) and `chainage_system` aliases (`chainage_system`, `station_system`).
2. Only if a row yields **exact cardinality 1** for `asset_id`, **cardinality $\le 1$** for `chainage_system`, and **neither cell carries an Excel formula** does MARG mint a composite identity `f"{system}:{asset_id}"` (defaulting `system` to `"unspecified"`).
3. During cross-document evaluation (`schedule` vs `drawing` or `report`), if `asset['system'] == 'unspecified'` and both sides supply values, `evaluate()` explicitly emits `insufficient_evidence` with trace: `'Verify asset identity: chainage reference system is unspecified.'`
4. Equally, `numeric_check()` (`validation.py:385–389`) enforces strict operand cardinality (`len(inputs) == count`, `unique=True`, all `usable=True`, and non-empty `locator`). Thus, if a schedule lists two conflicting spans for `B-07` (`30 m` and `29 m`) or if `B-14` lacks a GAD counterpart, MARG preserves all candidate inputs and abstains (`insufficient_evidence`).

### 4.3 Vector PDF Witness-Line Dimension Extraction (`dimensions.py`)

General Arrangement Drawings (GADs) encode critical bridge spans and underpass clearances as vector geometry rather than tabular text. Running OCR over CAD drawings frequently garbles dimension ticks (`|25 m|` read as `125 m` or `25 in`), while vision-LLM APIs hallucinate dimensions not present on the sheet.

`backend/marg/dimensions.py` implements a deterministic vector geometry recognizer (`page_content()`, lines 7–69):
- **Pre-Filter:** Operates on unrotated vector PDFs (`not page.rotation`) without raster `/XObject` overlays, capped at `3,500` path segments and `300` numeric labels (`\d+(?:\.\d+)?\s*(?:m|mm|cm)`) per page to bound complexity.
- **CTM Transformation:** Hooks `pypdf`'s `visitor_operand_before` and `visitor_text` callbacks, applying the 6-element PDF Current Transformation Matrix $[a, b, c, d, e, f]$ to every `m` (moveto), `l` (lineto), stroke (`S`, `s`, `B`, `B*`, `b`, `b*`), and text matrix (`tm[4], tm[5]`) coordinate.
- **Witness-Line Pairing:** Classifies vertical segments ($|\Delta x| < 0.5\text{ pt}$, $|\Delta y| \ge 4\text{ pt}$) into rounded X-buckets, then qualifies horizontal dimension lines ($|\Delta y| < 0.5\text{ pt}$, $|\Delta x| \ge 10\text{ pt}$) whose left endpoint $(x, y)$ and right endpoint $(u, y)$ both intersect vertical witness segments within $\pm 1\text{ pt}$.
- **Unique Label Association & Context Clipping:** Associates a dimension text label $(x_L, y_L)$ with a horizontal line $(a, b, c)$ **only if** $a < x_L < c$, $0 \le y_L - b \le 16\text{ pt}$, and **exactly one** matching horizontal line exists (`len(matches) == 1`). Extracts up to 120 nearby vector segments within a $\pm 16\text{ pt}$ horizontal / $\pm 20\text{ pt}$ vertical window so the frontend (`crossings.tsx`) renders an interactive SVG proof preview of the exact drawing snippet alongside the PDF page preview.

### 4.4 Crossing Appraisal Dossiers & Commercial Draft Simulator (`crossings.py`)

Crossings (VUPs, LVUPs, PUPs, canal crossings, culverts) sit at the nexus of social commitments, geometry, and cost. MARG models each crossing as a versioned dossier (`SLOTS = ('request', 'decision', 'mapping', 'schedule', 'drawing', 'takeoff', 'boq', 'omission', 'exclusion', 'response')`) backed by `EvidenceIndex` (`crossings.py:15–49`):
- **Origin-Aware Provenance:** `suggestions()` surfaces prose mentions in `report` / `other` sources for officer triage without auto-creating commitments. When an officer links evidence to a slot, optional `origin` pointers distinguish primary records from repeated mentions across volumes (`provenance` graph).
- **Automated Open-Question Generation (`describe()`):** Dynamically audits every approved or conditional crossing for missing `schedule`, `drawing`, `takeoff`, or `boq` links, chainage-system mismatches requiring an explicit `mapping` link, or confirmed `omission` notices awaiting a signed scope `exclusion`.
- **Unit-Safe Commercial Simulator (`quantities()` & `draft_impact()`):** Verifies that the `takeoff` and `boq` records share a parsed status, matching `item_id`, volumetric unit (`m3` or `m³`), and `INR` currency before computing baseline rectangular concrete volume $V_0 = L \times W \times D$ and letting officers preview dimensional changes $(L', W', D')$ or upload a draft take-off CSV to compute $\Delta V = V' - V_0$ and $\Delta \text{Cost} = \Delta V \times \text{Rate}$ in exact `Decimal` arithmetic (`crossings.py:99–114, 183–191`).

### 4.5 Incremental Revision Fingerprinting & Resolution Gating (`validation.py`)

In multi-round DPR submissions, re-running all checks from scratch erases historical state and obscures what actually changed between Revision $k$ and Revision $k+1$. MARG's `revision()` engine (`validation.py:457–521`) achieves deterministic incrementalism:
- **Source Retention:** When `NORMALIZATION_VERSION` (`7`) matches the prior revision, only facts belonging to `changed` (newly uploaded or superseding) sources are re-materialized; all other facts are retained in $O(1)$ per source.
- **No-Op Snapshot Reuse:** If `same_sources` is true and the SHA-256 `policy` hash (active `manifest` + active `rules`) is unchanged, `revision()` skips evaluation entirely, reuses `result_set`, and records `changed_checks = 0` (measured at `0.173 s` in officer acceptance runs).
- **Check Deduplication (`check_results`):** Each check computes `fingerprint = sha256(json([rule_version, category, outcome, trace, input_ids]))`. When a check's fingerprint matches the prior revision, `check['changed'] = False` and its existing `id` is reused rather than duplicating full check objects in every revision history entry.
- **Lineage-Stable BOQ Keys (`boq_key()`):** Because BOQ rows shift line numbers when items are inserted in revised workbooks, `boq_key()` binds uniquely identified BOQ items by `[rule, 'boq', lineage[source], asset]` using `source_lineages()` (walking `supersedes` pointers back to the root source ID), while falling back to `[rule, 'boq', source, row]` for duplicate/anonymous rows.
- **Mandatory Passing-Recheck Gate (`passing_recheck()`):** An officer cannot mark an observation `resolved` unless `observation['revalidation'] == 'pass'` and a unique matching check in the *current* revision has `outcome == 'pass'` (`api.py:641–646, 673–677`), eliminating premature administrative closure.

### 4.6 Spatial Digital Twin & Scroll-Driven Governance Visualization (`corridor3d.tsx`, `landing.tsx`)

Highway appraisals span linear corridors that are notoriously difficult to visualize in tabular spreadsheets. MARG pairs a **121-frame progressive WebP isometric landing sequence** (`landing.tsx`) with a **Four-View Spatial Suite** inside the project workspace:
1. **Linear Chainage Schematic (`overview.tsx`):** Automatically renders ordered assets along chainage even when GeoJSON/GPS coordinates are absent (`GIS-01` fix).
2. **MapLibre GL + deck.gl Interactive Map (`visual/map.tsx`):** Overlays corridor GeoJSON alignments, asset markers, and PostGIS field-task targets.
3. **Cytoscape Evidence Provenance Graph (`visual/graph.tsx`):** Traces assets to observations, source documents, and rules interactively.
4. **Three.js 3D Corridor Twin (`visual/corridor3d.tsx`, `corridor3d-data.ts`):** Projects WGS84 coordinates into a local metric frame (`EARTH_R_LAT = 111320`, scaled via `metersPerUnit`), constructs a procedural valley terrain mesh (`72×56` grid) flanking a 3-layer Catmull-Rom road ribbon (shoulders, carriageway, median), extrudes Bridges (deck + dual piers), Underpasses (roof slab + wing walls), and Culverts (box), color-codes structures by Audit Status / Chainage System / Category, supports interactive 3D raycast distance/polygon area measurement, and displays **strictly verified facts** (showing `Not recorded` rather than fabricated defaults when dimensions are absent).

---

## 5. Worked End-to-End DPR Case Studies

Every innovation claim in MARG is grounded in concrete, reproducible DPR artifacts verified across the `Western Bypass Corridor` (`NH 48 / PKG-07`), `Synthetic_DPR_NH999_Master.pdf` (`1,614` pages), and `Sample_DPR_NH48E_Master.pdf` (`1,608` pages).

| Case ID | Corridor / Fixture | Role / Source Evidence | Exact Verified Numbers & Locators | MARG Outcome & Innovation Demonstrated |
| --- | --- | --- | --- | --- |
| **`B-07` (Rev 1 -> Rev 2)** | Western Bypass (`NH 48`) | `Structure Schedule.csv` vs `GAD Bridge Register.pdf` (`GAD-007`) -> `revised-gad.csv` | Schedule: `12+400` (`12400 m`, `design`), Span `30 m`, Width `12.5 m`, GPS `(18.612, 73.792)`. Rev 1 GAD p.1: Span `25 m`, Width `12.5 m`. Rev 2 GAD: Span `30 m`. | Rev 1 flags `SPAN` Fail (`\|30 − 25\| = 5 m > 0.10 m`) with PDF bbox proof dialog. Rev 2 incremental recheck (`0.173 s`) passes span, sets `revalidation='pass'`, unlocks `can_resolve=True`. |
| **`B-08`** | Western Bypass (`NH 48`) | `Structure Schedule.csv` vs `GAD Bridge Register.pdf` (`GAD-008`) | Schedule: `18+200` (`18200 m`, `design`), Span `24 m`, Width `10.5 m`. GAD p.2: Span `24 m`, Width `10.5 m`. | Both `SPAN` and `WIDTH` evaluate to `pass` (`\|24 − 24\| = 0 m`, `\|10.5 − 10.5\| = 0 m`), confirming baseline cross-document alignment. |
| **`C-12`** | Western Bypass (`NH 48`) | `Structure Schedule.csv` vs `GAD Bridge Register.pdf` (`GAD-012`) | Schedule: `25+550` (`25550 m`, `design`), Span `8 m`, Width `8 m`. GAD p.3: Span `8 m`, Width `7.6 m`. | `SPAN` passes (`0 m`); `WIDTH` fails (`\|8 − 7.6\| = 0.4 m > 0.10 m`), demonstrating field-level isolation (a passing span never masks a failing width). |
| **`B-14`** | Western Bypass (`NH 48`) | `Structure Schedule.csv` (no GAD entry; note: `"Drawing awaited"`) | Schedule: `33+700` (`33700 m`, `design`), Span `36 m`, Width `13 m`, GPS `(18.718, 73.682)`. GAD: absent. | `SPAN` and `WIDTH` both yield `insufficient_evidence` (epistemic abstention—zero silent drops or false passes). |
| **`E-02`** | Western Bypass (`NH 48`) | `Bill of Quantities.csv` | `item_id=E-02`, `Structural concrete`, Qty `130`, Rate `4500`, Declared Amount `570000`. | `B01`/`BOQ` product check flags `fail`: `130 × 4500 = 585000`, Declared `570000`, diff `15000` (`₹15,000`) at `0.01` tolerance. |
| **`U-04`** | Western Bypass (`NH 48`) | Consultation CSV + Schedule CSV + `Crossing GAD.pdf` + Take-off CSV + BOQ CSV | `18+910` (`design`), `Crossing GAD.pdf` vector dims `25 m` & `30 m`, Take-off `20 × 6 × 1 = 120 m³`, BOQ `12.3` `₹8,000/m³`. | Approved dossier with vector SVG preview (`25 m`). Draft simulator `[23, 6, 1]` computes `138 m³`, `+18 m³`, `+144000 INR` (`₹1,44,000`). 3D Properties shows `Not recorded` for missing `span_m`/`width_m`. |
| **`RW-502` & `HC-01`** | `Synthetic_DPR_NH999_Master.pdf` (1,614 p) | Master PDF native tables: BOQ p.955 (`R0012`) vs Rate Analysis p.1147; Curves p.74 vs p.1203 | `RW-502`: BOQ `8,659 INR/cum` vs Analysed `9,020 INR/cum`. `HC-01`: `PI 121+058` (`121058 m`), `R = 2000 m`. | `B02` flags `-361 INR/cum` (`tol 0.01`) with spec-verification advisory. `X04` evaluates `41` schedule vs `41` plan curves (`123` checks: `118` pass, `5` diff). |
| **`HC-03` & `HC-16`** | `Sample_DPR_NH48E_Master.pdf` (1,608 p) | 7-Volume Khed–Shirur DPR (`Km 120+000`–`168+500`, `seed=20261206`) | `HC-03` (`123+520`, 100 km/h): `R = 300 m` vs `360 m` min (`e=8.3% > 7.0%`). `HC-16` (`138+823`, 80 km/h): `R = 190 m` vs `230 m` min. | Ground-truth evaluator benchmark with `103` seeded defects (`19` Critical, `69` Major, `11` Minor, `4` Advisory) and `0` sparse pages. |

### 5.1 Visual Walkthrough of Live Workspace Evidence

| Scroll-Driven 121-Frame Diorama (`/`) | B-07 Proof Dialog & PDF Bounding Box (`/observations`) |
| --- | --- |
| ![MARG Scroll-Driven Isometric Diorama Landing Page](../assets/screenshots/01-landing-diorama-scroll.png) | ![B-07 Proof Dialog with Original PDF Page Highlight](../assets/screenshots/03-b07-proof-dialog-pdf.png) |

| U-04 Crossing Vector Dimension & Commercial Simulator (`/crossings`) | 3D Corridor Twin Highlighting B-07 (`/model`) |
| --- | --- |
| ![U-04 Crossing Vector Dimension Extraction and Commercial Preview](../assets/screenshots/04-crossings-u04.png) | ![3D Corridor Twin Highlighting B-07 Discrepancy](../assets/screenshots/05-3d-corridor-b07.png) |

| Revision Lineage & Check Diffing (`/revisions`) | Fact & Evidence Explorer (`/data`) |
| --- | --- |
| ![Revision Lineage Comparing Rev 1 and Rev 2](../assets/screenshots/10-revisions-lineage.png) | ![Paginated Fact and Evidence Explorer](../assets/screenshots/13-data-explorer.png) |

---

| Revision Lineage & Check Diffing (`/revisions`) | Fact & Evidence Explorer (`/data`) |
| --- | --- |
| ![Revision Lineage Comparing Rev 1 and Rev 2](../assets/screenshots/10-revisions-lineage.png) | ![Paginated Fact and Evidence Explorer](../assets/screenshots/13-data-explorer.png) |

### 5.2 Worked Mathematical Proofs & Proof-Carrying Traces

To make MARG's deterministic engine concrete, below are four end-to-end worked evaluations showing the exact input normalization, intermediate `Decimal` values, tolerance bounds, and SHA-256 revision fingerprinting behavior verified by `backend/tests/test_workflow.py`.

#### Proof A — Cross-Document Span Reconciliation (`B-07`, Rev 1 → Rev 2)
1. **Schedule Ingestion (`Structure Schedule.csv`, role `schedule`):**
   - Row 1 cells: `asset_id='B-07'`, `chainage='12+400'`, `chainage_system='design'`, `span_m='30'`, `width_m='12.5'`.
   - `source_facts()` (`validation.py:94–116`) verifies `len(identities) == 1` (`{'B-07'}`) and `len(systems) == 1` (`{'design'}`), minting `identity = 'design:B-07'`.
   - `normalize('chainage_m', 'chainage', '12+400')` computes `Decimal(12) * 1000 + Decimal(400) = Decimal('12400')`, unit `'m'`.
   - `normalize('span_m', 'span_m', '30')` emits `value='30'`, `unit='m'`, `usable=True`.
2. **GAD Drawing Ingestion (`GAD Bridge Register.pdf`, page 1, role `drawing`):**
   - `text_rows()` pairs `Asset ID: B-07`, `Chainage system: design`, `Span: 25 m` with positioned `bbox` coordinates from `inspect_layout()`.
   - `normalize('span_m', 'span', '25 m')` emits `value='25'`, `unit='m'`, `usable=True`.
3. **Evaluation (`evaluate()`, `SPAN` rule, `tolerance='0.10'`):**
   - `numeric_check()` computes `delta = abs(Decimal('30') - Decimal('25')) = Decimal('5')`. Since `5 > 0.10`, `outcome = 'fail'`.
   - Generated trace: `|30 − 25| = 5 m. Tolerance 0.10 m.`
   - Fingerprint: `sha256(json([1, "schedule vs drawing", "fail", "|30 − 25| = 5 m. Tolerance 0.10 m.", [sched_block_id, gad_block_id]]))`.
   - Spawns `Observation` (`state='machine_proposed'`, `current=True`, `version=1`). Officer records `confirmed` (`version` becomes `2`).
4. **Revision 2 Replacement (`revised-gad.csv`, `supersedes=gad_id`):**
   - `commit_upload()` deactivates `gad_id` and activates `revised_gad_id` (`B-07,design,30,12.5`).
   - `revision()` retains all unchanged schedule/BOQ/alignment facts, re-extracts only `revised-gad.csv`, and evaluates `|30 − 30| = 0 m. Tolerance 0.10 m.` → `outcome = 'pass'`.
   - Prior `Observation` updates to `current=False, revalidation='pass', revalidated_revision=2`. `passing_recheck()` returns `can_resolve=True`, allowing the officer to submit `action='resolved'` (`version=2`).

#### Proof B — BOQ Product Extension & Rate-Analysis Join (`E-02` & `RW-502`)
- **BOQ Extension (`E-02`):** `quantity = Decimal('130')`, `rate = Decimal('4500')`, `declared = Decimal('570000')`, `tolerance = Decimal('0.01')`. `expected = 130 × 4500 = 585000`; `delta = |585000 - 570000| = 15000 > 0.01` → `fail`.
- **Display-Rounding ULP Bound (`B03` / `B04`):** Suppose a printed rate component lists `Quantity = 2.00`, `Basic rate (Rs) = 3.00`, `Amount (Rs) = 6.00`. Each value has `Decimal.as_tuple().exponent == -2`, so $\delta_q = \delta_r = \delta_a = \frac{10^{-2}}{2} = 0.005$. Therefore:
  $$\text{tol}_{B03} = |3.00|(0.005) + |2.00|(0.005) + (0.005)(0.005) + 0.005 = 0.015 + 0.010 + 0.000025 + 0.005 = 0.030025\text{ INR}$$
  Any rounding discrepancy $\le 0.030025$ INR passes cleanly, while a genuine error like `8.00` ($\delta = 2.00$) fails deterministically.
- **Cross-Page Rate Analysis Join (`RW-502` in `NH-999`):** Master page `955` (`boq`) extracts `item_id='RW-502'`, `pay_unit='cum'`, `rate='8659'`, `description='...'` (no `specification` column). Master page `1147` (`rate_analysis`) extracts `item_id='RW-502'`, `pay_unit='cum'`, `analysis_rate='9020'`. `embedded_cost_checks()` normalizes whitespace/case on `description` and `pay_unit`, matches `RW-502` uniquely (`len(comparable) == 1`), computes `8659 - 9020 = -361 INR/cum` (`abs(-361) > 0.01` → `fail`), and appends the advisory: `'Matched on printed description and unit. Verify specification against the BOQ before appraisal.'`

#### Proof C — Crossing Commercial Draft Simulation (`U-04`)
- Baseline `Crossing takeoff.csv` links `U-04`, `item_id='12.3'`, $(L, W, D) = (20, 6, 1)\text{ m}$ → $V_0 = 120\text{ m}^3$.
- Baseline `Crossing BOQ.csv` links `item_id='12.3'`, `unit='m3'`, `currency='INR'`, `rate='8000'`.
- Officer previews widened dimensions $(L', W', D') = (23, 6, 1)\text{ m}$ via `POST /crossings/{case_id}/preview`:
  - $V' = \text{Decimal}('23') \times \text{Decimal}('6') \times \text{Decimal}('1') = \text{Decimal}('138')\text{ m}^3$.
  - $\Delta V = 138 - 120 = +18\text{ m}^3$.
  - $\Delta\text{Cost} = 18 \times 8000 = +144000\text{ INR}$.

### 5.3 Engineering Rule Catalogue Coverage (`docs/engineering-rule-catalogue.csv`)

MARG defines 41 canonical highway audit rule families across 6 engineering domains (`B`, `G`, `S`, `X`, `C`, `A`). Rather than pretending every domain is fully automated, MARG cleanly distinguishes **live deterministic execution** from **governed human/draft scaffolding**:

| Family | Rule IDs | Domain Focus | Current Live Implementation Status |
| --- | --- | --- | --- |
| **Cost & BOQ (`B`)** | `B01`–`B10` (`10` rules) | Line extensions, BOQ vs rate analysis, component extensions, direct-cost subtotals, overheads, roll-ups, duplicate/unpriced scope | **`B01`–`B04` live deterministic** (`validation.py` + `cost_register.py`); `B05`–`B10` catalogued for chapter-tree & scope-matrix expansion. |
| **Geometry (`G`)** | `G01`–`G07` (`7` rules) | Horizontal curve radius, superelevation cap/formula, transition length, terrain grade, sight distance, TS/SC/CS/ST sequence | Curve schedule/plan fields (`radius_m`, `transition_m`, `superelevation_pct`, `pi_station`..`st_station`) extracted natively; `minimum` technical thresholds gated at `HTTP 409` pending applicability model. |
| **Structures (`S`)** | `S01`–`S04` (`4` rules) | Vertical clearance, deck/carriageway width, span arrangement, hydraulic freeboard | `span_m`, `clear_span_m`, `overall_length_m`, `width_m` cross-reconciled via `compare` rules (`SPAN`, `WIDTH`); `minimum` code lookups gated. |
| **Consistency (`X`)** | `X01`–`X10` (`10` rules) | Asset presence, chainage agreement, drawing vs schedule dimensions, curve schedule vs plan (`X04`), crossing commitments (`X10`) | **`X03`/`SPAN`/`WIDTH`, `X04` (curves), `X10` (`crossings.py` register)** live deterministic; `X01`–`X02` surfaced via `insufficient_evidence` / asset registers. |
| **Completeness (`C`)** | `C01`–`C06` (`6` rules) | Deliverable manifest checklist (`COVERAGE`), survey coverage, referenced drawings, required fields & units | **`C01` (`COVERAGE` manifest checks) & `C06` (`normalize()` unit/schema enforcement)** live; `C02`–`C05` flagged via region review & crossing questions. |
| **Documentation (`A`)** | `A01`–`A04` (`4` rules) | Revision/issue metadata, broken cross-references, draft placeholders, missing endorsements | **`A01` printed revision matching** enforced inside `X04` (`curve_plan_checks`) and `B02` (`document_revision` join); `A02`–`A04` flagged for officer inspection. |

### 5.4 Epistemic Failure-Mode & Edge-Case Recovery Matrix

| Input / Workflow Edge Case | Exact Trigger Condition | MARG System Response | Prevents What Failure? |
| --- | --- | --- | --- |
| **Ambiguous single comma** | Numeric string `"3,50"` (`',' in text` and `text.count(',') == 1 and '.' not in text`) | `normalize()` returns `(None, None)` → fact marked `status='unresolved', usable=False`. | Misreading European decimal comma `3.50` as `350` or vice versa. |
| **Excel formula cell** | OOXML `<f>` tag present (`block.get('formula') is not None`) | `source_facts()` skips identity minting if on `asset_id`/`chainage_system`; marks fact `usable=False, status='unresolved'`. | Trusting stale/uncalculated Excel cache values without verification. |
| **Unspecified chainage system** | Schedule and drawing share `B-07`, but `chainage_system` is missing (`'unspecified'`) | `evaluate()` returns `outcome='insufficient_evidence'` with explicit identity verification message. | False merges between *existing* and *design* corridor stationing. |
| **Duplicate conflicting values** | Schedule has both `30 m` and `29 m` for `B-07` (`len(left) != 1`) | `numeric_check(..., unique=False)` emits `insufficient_evidence` retaining all 3 inputs. | Arbitrary "first-row-wins" masking of internal schedule contradictions. |
| **Rotated or raster CAD sheet** | `page.rotation != 0` or `/XObject` image overlay on drawing | `dimensions.page_content()` skips vector pairing; `extract_pdf()` emits `rotated layout` / `embedded image` (`review_required=True`). | Hallucinating geometry from rotated coordinate axes or raster scans. |
| **Stale officer decision / crossing edit** | Client sends `version=1` after another actor incremented `version` to `2` | `decision()` / `crossings.edit()` raises `HTTP 409` (`'The observation has changed...'`). | Lost-update race conditions overwriting concurrent committee decisions. |
| **Premature `resolved` click** | Officer submits `action='resolved'` when `passing_recheck()` is `None` | `decision()` raises `HTTP 409` (`'Resolution requires a passing check in the current revision.'`). | Closing audit observations on paper without revised proof in the DPR. |

---

## 6. Verification Matrices & Quantitative Benchmarks

MARG's engineering claims are substantiated across four independent verification suites executed against the repository codebase and live shared infrastructure:

![NH999 Pipeline Throughput and Memory Footprint](../assets/charts/02_nh999_pipeline_throughput.png)

### 6.1 Master Verification Summary

| Verification Suite | Scope & Workload | Measured Result | Verified Invariants |
| --- | --- | --- | --- |
| **Backend Automated Suite (`pytest`)** | `backend/tests/test_workflow.py` (`39`) + `test_providers.py` (`8`) | **47 / 47 passed** in `45.80 s` | `Decimal` Indian `2,2,3`, abstention, `B01`–`B04`, `X04`, `RW-502`, `dimensions.py`, `crossings.py`, `safe_zip`, `csv_safe`, 121-page batch checkpointing, Ollama/Gemini resilience. |
| **Live Shared Supabase Integration** | `test_shared_live.py` + `check_services.py` | **ALL PASSED** | Supabase Auth `401` guard, 2-user RLS isolation (`404`/`[]`), `audit_append_only` trigger, `marg-private` bucket, `PostGIS 3.3.7` geofence (`0.0 m`), `pgvector 0.8.2` + Ollama 768-d hybrid search, `marg_events` Realtime, leased `worker.py` + expired lease reclaim. |
| **1,614-Page `NH-999` Master DPR** | `test/Synthetic_DPR_NH999_Master.pdf` (`4,183,151` B) | Full: `173.446 s` (`0.107 s/p`), `80.94 MiB` peak; Native (`OCR=0`): `95.2 s` (`0.059 s/p`), Validate: `0.987 s` | `68` batches × `24` pages, `27,874` blocks/facts, `3,305` records, `90` assets, `2,897` checks, `16` observations, `RW-502` `-361 INR/cum`, `41` schedule vs `41` plan curves (`118` pass, `5` diff). |
| **1,608-Page `NH-48E` 7-Vol Ground Truth** | `Sample_DPR_NH48E_Master.pdf` (`4,234,107` B, `seed=20261206`) | `1,608` pages across Vols I–VII (`0` sparse pages `<120` chars) | `103` seeded defects (`19` Critical, `69` Major, `11` Minor, `4` Advisory; `0` unmatched locations) indexed in `expected_nh48e_summary.json`. |
| **Parsing Precision & Recall (`evaluate_parsing.py`)** | `fixtures/officer-review/labels.json` (`MARG_ENABLE_OCR=0/1`) | Native: `100%` precision & recall (`6/6` `sample_gad.pdf`, `2/2` `schedule.pdf`, `1/1` `drawing.pdf`, `1/1` `corrected-drawing.pdf`); Mixed (`2p`): `2.902 s`, `1/2` auto, `3` review; Scan (`1p`): `21.212 s`, `0/1` auto, `3` review | **Zero silent misses (`0` unflagged pages)** across all native, mixed, and image-only fixtures; `5/5` automatic native spans (`IoU >= 0.5` on `5/7` regions) in acceptance test (`99.8 MiB` RSS). |
| **Headless Chromium E2E & Build** | Desktop `1440×900` + Mobile `390×844` + `npm run build` | `874 ms` Turbopack build, `3.5 s` TypeScript, `34` chunks (`4.53 MiB`), `0` console/network errors | All 18 routes verified, Rev 1 -> Rev 2 replacement, `U-04` simulator (`₹144,000`), `B-07` bbox PDF dialog, `390×844` mobile header gap `25.34 px`, `0` npm audit prod vulnerabilities. |

---

## 7. Comparative Trade-Off Analysis

| Architectural Dimension | Manual / Spreadsheet Appraisal | Naive RAG / Vision-LLM DPR Wrapper | Enterprise BIM / GIS Suite (e.g., Bentley/Autodesk) | MARG Proof-Carrying Governance |
| --- | --- | --- | --- | --- |
| **Numerical Precision & Rounding** | Manual calculator checks; IEEE-754 Excel drift; fragile Indian comma parsing. | Tokenized LLM math frequently miscalculates multi-row products and rates. | High precision inside native CAD/BIM models, disconnected from PDF/XLSX BOQs. | **Exact `Decimal` arithmetic** with display-rounding ULP bounds (`B03`/`B04`) & Indian `2,2,3` parsing. |
| **Handling Missing or Ambiguous Evidence** | Reviewers skip unmarked gaps under time pressure. | Hallucinates plausible-sounding compliance summaries. | Requires homogeneous proprietary model import; rejects messy PDFs. | **Epistemic abstention (`insufficient_evidence`)** + explicit `review_required` region queue. |
| **Traceability & Legal Auditability** | Unstructured comments in Word/Excel; no immutable history. | Non-reproducible prompt outputs without cell-level bounding boxes. | Proprietary change logs; weak cross-referencing to consultation PDFs. | **SHA-256 revision fingerprints**, dual locators + PDF bbox PNGs, `audit_append_only` DB trigger. |
| **Cost & Infrastructure Footprint** | High engineering-hour cost; slow turnaround. | High recurring per-page GPU/LLM API cost on 1,600-page DPRs. | Expensive per-seat enterprise licensing & heavy desktop workstations. | **CPU-first deterministic core** (`0.059–0.107 s/page`), zero paid LLM dependency for core checks, free-tier cloud compatible. |
| **Chainage & Crossing Governance** | Ad-hoc tracking across meeting minutes and Excel tabs. | No geometric or coordinate-frame awareness. | Strong geometry, weak commercial BOQ & consultation slot workflow. | **Reference-system isolation (`design` vs `unspecified`)** + 10-slot Crossing Appraisal + `Decimal` draft simulator. |

---

## 8. Known Boundaries & Innovation Roadmap

Engineering boundary analysis (`14_HACKATHON_EVALUATION.md`) documents four concrete technical boundaries and defines the roadmap for Phase-2 expansion:

1. **Full CAD & Vector Rotation Generalization (S04):** `dimensions.py` currently parses unrotated vector PDFs with horizontal dimension strings and vertical witness lines, while `.dxf` extraction indexes native text/entities as `review_required`. Roadmap: extend `page_content()` to rotated/angled dimension lines via projection onto unit direction vectors $\hat{u} = (\cos\theta, \sin\theta)$, support DXF `DIMENSION` entity geometry parsing, and integrate ODA/LibreCAD headless conversion for proprietary `.dwg`/`.dgn` files.
2. **Governed `minimum` Technical Rule Compiler (S08):** Currently, `approve_rule()` (`api.py:776–777`) intentionally blocks `operator == 'minimum'` rules with `HTTP 409` (`'Technical rules require an approved applicability model and independent fixture verification'`) to prevent naive single-threshold engineering errors (e.g., applying a 100 km/h curve radius minimum to a 60 km/h hilly section). Roadmap: implement conditional applicability predicates (`terrain_class`, `design_speed_kmph`, `carriageway_type`) backed by signed independent fixture suites before unlocking `minimum` activation.
3. **Pre-Loaded Official IRC / MoRTH Clause Corpus (S07):** While hybrid `pgvector` + PostgreSQL FTS clause indexing is verified live, MARG does not bundle copyrighted IRC/MoRTH texts (e.g., IRC:SP:84, IRC:SP:73, IRC:73, MoRTH 5th Revision) without licensing. Roadmap: provide a signed, versioned clause-pack ingestion CLI for authorized NHAI division deployments.
4. **Automated Table Structure Recovery on Pure Image Scans (S02):** Image-only PDFs currently route 100% of candidate text lines to the officer verification queue (`0%` automatic span recall, `0` silent misses). Roadmap: bind OCR word-level TSV bounding clusters (`_tesseract_tsv`) to verified column-band geometry with strict confidence thresholds and mandatory human sign-off before promoting extracted numbers into checks.


---

## 9. Appendix: Complete Worked Proof Artifacts & Service Innovation Matrix

### 9.1 Verified JSON Proof Snapshot (`fixtures/sample-review-r1.json` — Bridge `B-07`)

The following excerpt demonstrates the exact proof-carrying payload emitted by `validation.evaluate()` and persisted in `workspaces.state` when `Structure Schedule.csv` (`30 m`) conflicts with `GAD Bridge Register.pdf` (`25 m`) for `design:B-07`:

```json
{
  "id": "obs_b07_span_r1",
  "state": "machine_proposed",
  "current": true,
  "version": 1,
  "severity_override": null,
  "check": {
    "rule": "SPAN",
    "rule_version": 1,
    "category": "schedule vs drawing",
    "outcome": "fail",
    "severity": "Major",
    "tolerance": "0.10",
    "asset": "design:B-07",
    "trace": "|30 − 25| = 5 m. Tolerance 0.10 m.",
    "inputs": [
      {
        "source_name": "Structure Schedule.csv",
        "role": "schedule",
        "locator": "CSV · R2C5",
        "raw": "30",
        "value": "30",
        "unit": "m",
        "usable": true
      },
      {
        "source_name": "GAD Bridge Register.pdf",
        "role": "drawing",
        "locator": "Page 1",
        "raw": "25 m",
        "value": "25",
        "unit": "m",
        "bbox": [0.18, 0.42, 0.27, 0.46],
        "usable": true
      }
    ]
  }
}
```

### 9.2 Worked `Decimal` Commercial Delta Proof (`crossings.py` — Underpass `U-04`)

When an NHAI officer inspects Underpass `U-04` (`Ch. 18+910`) inside `/crossings`:
1. **Baseline Quantities (`quantities()`):** Matches `07_crossing_takeoff.csv` (`item_id = "12.3"`, `length_m = 20`, `width_m = 6`, `depth_m = 1` -> `volume = 120 m3`) against `08_crossing_boq.csv` (`item_id = "12.3"`, `unit = "m3"`, `currency = "INR"`, `rate = 8000`) -> `baseline_cost = Rs. 9,60,000`.
2. **Draft What-If Preview (`POST .../crossings/{u04_id}/preview`):** Officer enters draft dimensions `["20", "6", "1.2"]` (simulating a `0.2 m` box slab thickening). `draft_impact()` computes:
   - `volume = Decimal('20') * Decimal('6') * Decimal('1.2') = Decimal('144.0')`
   - `delta = Decimal('144.0') - Decimal('120') = Decimal('24.0')` (`+24 m3`)
   - `amount = Decimal('24.0') * Decimal('8000') = Decimal('192000.0')` (`+Rs. 1,92,000 INR`)
   Because `preview` never writes to `workspaces.state`, officers can evaluate multiple design revisions safely before formal drawing sign-off.

### 9.3 Innovation Coverage Across Services `S01`–`S14`

| Service ID & Domain | Core Innovation Delivered in MARG | Primary Code Verification |
|---|---|---|
| `S01` Intake & Registry | SHA-256 content addressing, `64 KiB` streaming `safe_zip` bomb guard, `supersedes` replacement trees | `extraction.py`, `api.py` |
| `S02` Layout & OCR | `pypdf` CTM bbox capture, `32×32` Poppler ink-residual clustering, isolated `OCR candidate` gating | `pdf_layout.py`, `extraction.py` |
| `S03` Table & BOQ | `defusedxml` formula quarantine (`<f>` -> `usable=False`), Indian `2,2,3` currency regex, `B01`–`B04` rate joins | `workbook.py`, `cost_register.py` |
| `S04` Drawing Intelligence | Raw PDF vector path (`m`/`l`/`S`) witness-line dimension extraction + inline SVG zoom proofs | `dimensions.py`, `crossings.tsx` |
| `S05` Normalization & Identity | Exact `Decimal` SI multipliers, `(chainage_system, asset_id)` isolation, ambiguity abstention | `validation.py` |
| `S06` Evidence Graph & GIS | MapLibre + deck.gl corridor, Cytoscape lineage graph, Three.js 3D twin, PostGIS `ST_Distance` geofencing | `corridor3d.tsx`, `map.tsx`, `graph.tsx` |
| `S07` Clause Knowledge | Hybrid PostgreSQL `tsvector` GIN + `pgvector(768)` cosine search; Ollama & Gemini strict isolation | `repository.py`, `providers.py` |
| `S08` Rule Compiler | Declarative `Rule` DSL (`compare`, `product`, `minimum`) with `HTTP 409` applicability safety gate | `api.py` |
| `S09`–`S11` Validation & Lineage | Tri-state `evaluate()`, SHA-256 `check_results` deduplication, `0.173 s` incremental rechecks | `validation.py` |
| `S12`–`S14` Review, Field & Ops | Optimistic `version` lock, `can_resolve` gate, `audit_append_only` trigger, IndexedDB PWA, DuckDB analytics | `api.py`, `field.tsx`, `offline.ts` |
