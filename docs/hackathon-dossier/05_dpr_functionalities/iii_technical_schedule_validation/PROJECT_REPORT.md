# Functionality (iii): Technical Schedule Validation — Project Report

> **NHAI Problem Statement Area (iii):** *"Cross-checking of technical schedules against DPR reports, design chapters, drawings and other supporting documents to identify inconsistencies in chainages, structure details, dimensions and other relevant parameters."*  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. Executive Summary & Problem Statement Scope

Detailed Project Reports (DPRs) submitted to the National Highways Authority of India (NHAI) for highway corridor packages routinely span **1,200 to 2,000+ pages** across seven or more technical volumes—encompassing Main Reports (Vol. I), Design Reports and Horizontal/Vertical Alignment Schedules (Vol. II), Technical Structure Schedules (Vol. III), Traffic & Geotechnical Investigation Reports (Vol. IV), Bills of Quantities and Rate Analyses (Vol. V), General Arrangement Drawings (GADs) and Plan & Profile Sheets (Vol. VI), and Environmental/Social/Utility/Consultation Annexures (Vol. VII). Across this multi-volume corpus, a single physical asset—such as a Major Bridge (`B-07`), Box Culvert (`C-12`), Horizontal Curve (`HC-01`), or Vehicular Underpass (`U-04`)—is described repeatedly in independent tables, narrative chapters, CAD/PDF drawings, and consultation minutes.

In conventional manual appraisal, reviewing officers must visually cross-reference printed PDFs, Excel workbooks, CSV schedules, and vector drawings under severe time pressure. When a consultant revises a General Arrangement Drawing (for example, shortening a bridge span from `30 m` to `25 m` in `GAD-007-R1`) without updating the Structure Schedule, or approves a village underpass in consultation minutes (`U-09`, `U-11`) without propagating it into the Structure Schedule and BOQ, the inconsistency survives DPR clearance and surfaces during construction as a variation order, safety hazard, or arbitration claim.

**MARG (Multi-source Audit & Road Governance)** eliminates silent schedule drift through a deterministic, proof-carrying validation architecture rather than heuristic LLM summarization. Every numeric or geometric claim extracted from native PDFs, Excel workbooks, CSV/TSV tables, GeoJSON alignments, or officer-verified image/OCR regions is normalized into exact `Decimal` SI units, bound to an immutable source block ID and spatial locator, isolated by chainage reference system (`design` vs. `existing` vs. `unspecified`), and evaluated against explicit engineering rules (`SPAN`, `WIDTH`, `X04`, and extensible `compare`/`minimum` rules). Crucially, when counterpart evidence is absent (`B-14`), chainage identity is unspecified (`X-07`), or duplicate/conflicting records exist (`B-81` with both `30 m` and `29 m`), MARG **explicitly abstains** with `insufficient_evidence` rather than fabricating a false pass.

### 1.1 Key Verified Capabilities & Outcomes

| Capability Area | Mechanism in MARG | Verified Benchmark / Fixture Result |
|---|---|---|
| **Schedule vs. Drawing Span/Width Reconciliation** | Exact `Decimal` comparison (`\|a − b\| > tol`) across `schedule`, `drawing`, and `report` roles with `0.10 m` default tolerance | `B-07`: `30 m` vs `25 m` → **Fail** (`5 m` delta); `B-08`: `24 m` vs `24 m` → **Pass**; `C-12`: `8.0 m` vs `7.6 m` → **Fail** (`0.4 m` delta) |
| **Explicit Abstention on Omissions & Ambiguity** | Strict uniqueness (`len(left) == len(right) == 1`) and non-`unspecified` reference system gating | `B-14`: omitted from GAD → **Insufficient Evidence**; `B-81` (`30 m` + `29 m`): ambiguous → **Insufficient Evidence**; `X-07`: `unspecified` → **Insufficient Evidence** |
| **Horizontal Curve Schedule vs. Plan (`X04`)** | Printed `curve_schedule` table paired with `curve_plan` annotations only when Curve ID, `printed_revision`, and `pi_station` match | **NH999 (1,614 pages)**: `41` schedule curves vs `41` plan curves (`123` parameter comparisons: `118` pass, `5` diff at `0` tolerance) |
| **10-Slot Crossing Schedule Reconciliation** | Tracks `request`, `decision`, `mapping`, `schedule`, `drawing`, `takeoff`, `boq`, `omission`, `exclusion`, `response` across revisions | `U-04`: fully reconciled (`chainage = 18910 m`, `₹9,60,000` baseline); `U-09`: missing schedule/GAD/takeoff/BOQ flagged; `U-11`: conditional survey gate |
| **Incremental Revision Revalidation** | Content-addressed source snapshots, `NORMALIZATION_VERSION = 7` caching, and officer decision retention | Replacing `drawing.pdf` with `corrected-drawing.pdf` re-evaluates only `1/5` checks in `0.173 s` (vs `0.509 s` full run) while preserving historical traces |

![Detected Engineering and Commercial Discrepancies](../../assets/charts/04_discrepancy_and_cost_impact.png)

---

## 2. System Architecture for Technical Schedule Validation

MARG separates **evidence extraction**, **canonical asset assembly**, **deterministic rule evaluation**, and **officer governance** into strictly auditable stages. Unlike generative AI pipelines that collapse document provenance into opaque summaries, every check output in MARG carries an ordered `inputs[]` array pointing directly to the immutable `block['id']`, `source['id']`, `locator`, `raw` string, `value`, `unit`, and PDF bounding box (`bbox`) or CSV/XLSX cell coordinate.

![Technical Schedule & Cross-Document Reconciliation Architecture](../../assets/diagrams/arch_10_schedule_reconciliation.png)

### 2.1 End-to-End Proof-Carrying Validation Pipeline

The architectural pipeline illustrated below links multi-format ingestion (`extraction.py`), spatial and tabular PDF parsing (`pdf_layout.py`, `dimensions.py`, `curve_register.py`), canonical assembly (`validation.py`), and crossing dossier linking (`crossings.py`) to the React/Three.js/MapLibre officer workbench.

![MARG Innovation Proof-Carrying Validation Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

1. **Role-Tagged Source Ingestion (`backend/marg/extraction.py`):**
   Every uploaded artifact is classified by file signature (`identify()`), hashed with SHA-256 (`digest`), stored immutably in object storage (`{project_id}/sources/{digest}`), and tagged with a DPR functional role from `ROLE_NAMES = {'schedule', 'report', 'drawing', 'boq', 'alignment', 'other'}`. ZIP archives undergo recursive extraction (`depth < 2`, `ARCHIVE_LIMIT = 100`, `MAX_BYTES = 24 MiB`) with filename-based role inference (`infer_role()`).
2. **Domain-Specific PDF & Vector Extractors (`pdf_layout.py`, `dimensions.py`, `curve_register.py`):**
   - Tabular schedules in native PDFs are reconstructed by clustering text runs by Y-coordinate (`abs(lines[-1][0][1] - cell[1]) <= 2`) and matching explicit column headers (`table_rows()`), preserving multi-page continuations only when explicit `continued`/`continuation` markers appear.
   - Vector engineering drawings (`source['role'] == 'drawing'`) are inspected via `dimensions.page_content()`, which parses raw PDF path operators (`m`, `l`, `S`, `s`, `B`, `B*`, `b`, `b*`) to locate horizontal dimension lines bounded by two vertical witness lines and paired with a metric label (`\d+(?:\.\d+)?\s*(?:m|mm|cm)`).
   - Horizontal curve tables and plan annotations are parsed by `curve_register.curve_records()` into `section_role='curve_schedule'` and `section_role='curve_plan'` records alongside `printed_revision` title-block metadata.
3. **Canonical Fact & Asset Assembly (`validation.py:facts_and_assets()`):**
   Records are mapped through `FIELDS` and `ALIAS` (31 canonical keys across geometry, structures, chainage, coordinates, and quantities), normalized into exact SI `Decimal` strings (`normalize()`), and grouped by `(chainage_system, asset_id)` to build the corridor's canonical asset registry.
4. **Deterministic Rule Evaluation (`validation.py:evaluate()`):**
   Active rules (`SPAN`, `WIDTH`, `BOQ`, plus officer-approved `compare` rules and built-in `X04`/`B01`–`B04` checks) execute pure `Decimal` arithmetic (`numeric_check()`), generating SHA-256 `fingerprint` hashes and immutable `check_results` entries.
5. **Crossing Dossier & 3D Corridor Synthesis (`crossings.py`, `corridor3d-data.ts`):**
   Consultation requests (`U-04`, `U-09`, `U-11`) are tracked across a 10-slot lifecycle, linked to vector GAD dimensions, schedule stations, and BOQ rates, and projected onto the 3D corridor scene (`Three.js`) and geospatial alignment map (`MapLibre` / `Cytoscape`).

![Vector Dimension Extraction and Crossing Dossier Architecture](../../assets/diagrams/arch_03_vector_dimension_crossings.png)

### 2.2 Supported Source Roles & Evidence Semantics

| Source Role | Typical DPR Artifacts | Primary Extraction Adapters | Role in Schedule Validation |
|---|---|---|---|
| `schedule` | Structure Schedule (Vol. III), Curve Schedule (Vol. II), Crossing Schedule | CSV/TSV, XLSX/XLSM, Native PDF `table_rows()`, `curve_records()` | Authoritative baseline for `asset_id`, `chainage_m`, `span_m`, `width_m`, `asset_type`, `latitude`/`longitude` |
| `drawing` | GAD Bridge Register, Plan & Profile Sheets (Vol. VI), Crossing GADs | Native PDF `table_rows()`, `dimensions.page_content()`, `curve_records()`, Crop/Page OCR | Counterpart claims for `span_m`, `width_m`, vector `dimension` candidates (`clear_span_m` / `overall_length_m`) |
| `report` | Design Report (Vol. II), Main Report (Vol. I), Consultation Minutes | `text_rows()`, `table_rows()`, `curve_records()`, `cost_records()`, Crossing candidate regexes | Counterpart technical claims, `curve_schedule` vs `curve_plan` (`X04`), crossing request passages |
| `alignment` | Corridor Centerline GeoJSON (Vol. II / GIS) | `geo_features()` (`Point`, `LineString`, `MultiLineString`) | Corridor polyline geometry for 3D twin (`corridor3d-data.ts`), map overlay, and asset coordinates |
| `boq` | Bill of Quantities (Vol. V), Crossing BOQ | CSV/TSV, XLSX/XLSM, `cost_records()` | Unit rates (`INR/m3`), quantities, and scope linkage for crossing commercial impact |
| `other` | Crossing Take-off Sheets, Annexures | CSV/TSV, XLSX/XLSM, `text_rows()`, `extract_pdf()` | Rectangular concrete take-offs (`length_m`, `width_m`, `depth_m`) and supporting consultation annexes |

---

## 3. Canonical Asset Assembly & Reference-System Isolation

A foundational failure mode in automated highway auditing is **naive string-key joining**—linking `"B-07"` in a schedule directly to `"B-07"` in a drawing or report without verifying whether both documents refer to the same chainage datum or whether multiple conflicting stations exist for that asset. In Indian highway DPRs, projects frequently transition from **Existing Chainage** (pre-widening milestone posts) to **Design Chainage** (realigned centerline with bypasses and curve improvements), and sometimes contain **Station Equations** where a kilometer post resets.

MARG prevents cross-datum conflation through strict **Reference-System Isolation** implemented in `backend/marg/validation.py` (`source_facts()` and `facts_and_assets()`).

### 3.1 Composite Identity Construction (`system:ASSET_ID`)

When `source_facts(source)` processes a structured record row:
1. It scans all cells in the row for headers mapping via `ALIAS` to `asset_id` (`asset_id`, `structure_id`, `bridge_id`, `item_id`, `item_code`) and `chainage_system` (`chainage_system`, `station_system`).
2. It collects distinct non-empty uppercase `identities` and lowercase `systems`.
3. A canonical composite identity is assigned **only if** all three safety preconditions hold:
   - `len(identities) == 1` (no row contains two conflicting structure IDs);
   - `len(systems) <= 1` (no row mixes `design` and `existing` tags);
   - Neither the `asset_id` cell nor the `chainage_system` cell contains an unverified Excel formula (`not any(b.get('formula') ...)`).
4. The resulting identity string takes the deterministic form:
   $$\text{identity} = \text{system} + \text{":"} + \text{ASSET\_ID}$$
   where `system` defaults to `"unspecified"` when no `chainage_system` column is present (e.g., `design:B-07`, `existing:U-04`, `unspecified:X-07`).

Because `design:B-07` and `existing:B-07` produce **disjoint dictionary keys** in `assets` and `indexed[asset_id, role, key]`, MARG never accidentally compares an existing-chainage structure dimension against a design-chainage drawing without an explicit officer-linked chainage mapping.

### 3.2 Reference-System Abstention Gate (`system == 'unspecified'`)

Even when two documents share the exact same label (e.g., `X-07` in both `Unlocated schedule.csv` and `Unlocated GAD.csv`), neither file may declare whether its stationing is `design` or `existing`. In `evaluate()` (`validation.py` lines 253–255), MARG enforces an explicit abstention rule for cross-document `compare` checks:

```python
if asset['system'] == 'unspecified' and left and right:
    checks.append(make_check(
        rule, asset_id, f'schedule vs {role}', 'insufficient_evidence',
        left + right, 'Verify asset identity: chainage reference system is unspecified.'
    ))
```

This design choice was verified in `test_crossing_comparison_with_unspecified_identity`: uploading `Unlocated schedule.csv` (`X-07, 30`) and `Unlocated GAD.csv` (`X-07, 25`) intentionally yields `outcome == 'insufficient_evidence'` with trace `'Verify asset identity: chainage reference system is unspecified.'` rather than emitting an unverified `5 m` failure. Conversely, single-source internal arithmetic checks (`BOQ` product checks on `unspecified:E-04`) do **not** depend on chainage alignment across documents and therefore evaluate normally to `pass` or `fail`.

### 3.3 Station Agreement & Geospatial Coordinate Validation

Within `facts_and_assets(sources, retained)`:
- **Station Consensus:** Numeric `chainage_m` facts (from `source['role'] == 'schedule'`) and `pi_station` facts (from `fact['role'] == 'curve_schedule'`) are parsed into `Decimal` meters (supporting `12+400` → `12400`, `CH. 121 + 058` → `121058`, `KM 121.058` → `121058.000`, `121 + 058.5` → `121058.5`, while rejecting invalid notations like `CH 121 + 1058` or OCR-corrupted `KM 121O58`). These are collected into a set `stations[identity]`. `asset['chainage']` is populated **only when `len(values) == 1`**—meaning every schedule record for that asset agrees on the exact same station. If a schedule file lists `T-01` with conflicting columns `chainage_m=1200` and `station=1+300` (as tested in `test_ambiguous_operands_and_stations`), `len(values) == 2`, so `asset['chainage']` remains `None` (preventing corrupted placement on the 3D corridor or chainage register).
- **Coordinate Agreement:** For `schedule` and `alignment` sources, `latitude` and `longitude` pairs on each row are checked against WGS84 bounds (`-90 <= y <= 90` and `-180 <= x <= 180`). Both must be uniquely present and usable on the row, and all coordinate-bearing rows for `identity` must agree on a single point (`len(candidates) == 1 and None not in candidates`). If two rows for `design:X` report `(18, 74)` and `(19, 75)` (`test_duplicate_headers_numeric_ambiguity_and_field_target`), `asset['point']` resolves to `None`, preventing field engineers from being dispatched to an ambiguous GPS target.
- **Deterministic Ordering:** Finalized assets are sorted by `(a['chainage'] is None, a['chainage'] or 0, a['label'])`, ensuring station-ordered corridor rendering followed by unlocated assets sorted alphabetically.

---

## 4. Schedule-vs-Drawing & Report Comparison Matrix: Worked Case Studies

MARG's default demonstration and evaluator package (`Western Bypass Corridor`, NH 48, PKG-07, defined in `backend/marg/demo.py` and mirrored in `docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/`) plus the PDF officer-acceptance fixtures (`fixtures/officer-review/`) exercise the complete spectrum of schedule validation outcomes: clear failure, exact pass, width discrepancy, omitted counterpart abstention, and ambiguous multi-operand abstention.

### 4.1 Complete Reconciliation Matrix

| Asset ID (`system:label`) | Chainage & GPS | Schedule Claim & Locator | Drawing / Counterpart Claim & Locator | Active Rule & Tolerance | Mathematical Evaluation | MARG Outcome & Exact Trace |
|---|---|---|---|---|---|---|
| `design:B-07` | `12+400` (`12,400 m`) `[73.792, 18.612]` | `span_m = 30` (`Structure Schedule.csv`, `CSV · R2C5`) | `span_m = 25 m` (`GAD Bridge Register.pdf`, `Page 1`) | `SPAN` (`0.10 m`, `Major`) | $\|30 - 25\| = 5 > 0.10$ | **Fail** — `\|30 − 25\| = 5 m. Tolerance 0.10 m.` |
| `design:B-07` | `12+400` (`12,400 m`) `[73.792, 18.612]` | `width_m = 12.5` (`Structure Schedule.csv`, `CSV · R2C6`) | `width_m = 12.5` (`02_gad_bridge_register.csv`, `CSV · R2C4`) | `WIDTH` (`0.10 m`, `Major`) | $\|12.5 - 12.5\| = 0 \le 0.10$ | **Pass** — `\|12.5 − 12.5\| = 0 m. Tolerance 0.10 m.` |
| `design:B-08` | `18+200` (`18,200 m`) `[73.768, 18.646]` | `span_m = 24`, `width_m = 10.5` (`Structure Schedule.csv`, `R3C5..6`) | `span_m = 24`, `width_m = 10.5` (`GAD Bridge Register.pdf` / `02_gad`) | `SPAN` & `WIDTH` (`0.10 m`, `Major`) | $\|24 - 24\| = 0 \le 0.10$; $\|10.5 - 10.5\| = 0 \le 0.10$ | **Pass** — `\|24 − 24\| = 0 m. Tolerance 0.10 m.` |
| `design:C-12` | `25+550` (`25,550 m`) `[73.729, 18.675]` | `width_m = 8` (`Structure Schedule.csv`, `CSV · R4C6`) | `width_m = 7.6 m` (`GAD Bridge Register.pdf`, `Page 3`) | `WIDTH` (`0.10 m`, `Major`) | $\|8 - 7.6\| = 0.4 > 0.10$ | **Fail** — `\|8 − 7.6\| = 0.4 m. Tolerance 0.10 m.` |
| `design:B-14` | `33+700` (`33,700 m`) `[73.682, 18.718]` | `span_m = 36` (`Structure Schedule.csv`, `R5C5`, `"Drawing awaited"`) | *Omitted from GAD register* (`right = []`) | `SPAN` & `WIDTH` (`0.10 m`, `Major`) | `len(right) == 0 != 1` | **Insufficient Evidence** — `Required comparable values are missing, ambiguous or unverified.` |
| `design:B-81` (PDF fixture) | *Fixture* | `span_m = 30 m` (`schedule.pdf`, `Page 1`) | `span_m = 25 m` (`drawing.pdf`, `Page 1`) | Custom `compare` (`0.10 m`, `Major`) | $\|30 - 25\| = 5 > 0.10$ | **Fail** — `\|30 − 25\| = 5 m. Tolerance 0.10 m.` (Updated to **Pass** when `corrected-drawing.pdf` supplies `30 m`) |
| `design:B-81` (Ambiguity test) | *Fixture* | `30 m` (`schedule.pdf`) + `29 m` (`additional-schedule.csv`) | `30 m` (`corrected-drawing.pdf`) | Custom `compare` (`0.10 m`, `Major`) | `len(left) == 2 != 1` | **Insufficient Evidence** — All 3 inputs (`29`, `30`, `30`) preserved in trace for officer triage |
| `design:B-82` (PDF fixture) | *Fixture* | `span_m = 18 m` (`schedule.pdf`) | *Omitted from `drawing.pdf`* | Custom `compare` (`0.10 m`, `Major`) | `len(right) == 0 != 1` | **Insufficient Evidence** — Zero false pass |

### 4.2 Worked Proof Structure: `design:B-07` Observation Excerpt

Every discrepancy promoted from `checks` (where `outcome == 'fail'`) creates an `observation` object with `state = 'machine_proposed'` and `current = True`. Below is the verified proof record from `fixtures/sample-review-r1.json` showing how `B-07` binds both the CSV cell (`CSV · R2C5`) and PDF page (`Page 1`) with an immutable SHA-256 `fingerprint`:

```json
{
  "id": "fcf789f4-1a78-4287-86d4-7c32c844003c",
  "check": {
    "key": "SPAN:design:B-07:schedule vs drawing",
    "rule": "SPAN",
    "rule_version": 1,
    "title": "Schedule span reconciliation",
    "asset": "design:B-07",
    "category": "schedule vs drawing",
    "outcome": "fail",
    "inputs": [
      {
        "id": "2a51d40c-8962-42f1-b931-cc09e0b95110",
        "key": "span_m",
        "raw": "30",
        "value": "30",
        "unit": "m",
        "formula": null,
        "asset": "design:B-07",
        "row": 0,
        "role": "schedule",
        "source": "c75370d0-39f2-4fb5-a4d5-67511846c187",
        "source_name": "Structure Schedule.csv",
        "locator": "CSV · R2C5",
        "status": "extracted",
        "usable": true
      },
      {
        "id": "49cf7841-35be-476a-94d8-bdbdace15230",
        "key": "span_m",
        "raw": "25 m",
        "value": "25",
        "unit": "m",
        "formula": null,
        "asset": "design:B-07",
        "row": 0,
        "role": "drawing",
        "source": "03701e78-0943-4cd3-bbc4-c3328790489d",
        "source_name": "GAD Bridge Register.pdf",
        "locator": "Page 1",
        "status": "extracted",
        "usable": true
      }
    ],
    "trace": "|30 − 25| = 5 m. Tolerance 0.10 m.",
    "severity": "Major",
    "clause": null,
    "tolerance": "0.10",
    "id": "22100e81-79e1-4a0a-9bc2-7cbb7257c839",
    "revision": 1,
    "fingerprint": "ef1a17210041313ce3af70894ddf599e19530a44e8360175710ccd84b5f07a53",
    "changed": true
  },
  "state": "machine_proposed",
  "current": true,
  "version": 1
}
```

### 4.3 Visual Verification in the Officer Workbench

In the MARG web interface, officers never have to search manually through thousand-page PDFs to verify a discrepancy:
- **Proof Dialog with Highlighted PDF Preview (`03-b07-proof-dialog-pdf.png`):** Clicking an observation opens side-by-side source locators (`Structure Schedule.csv · CSV · R2C5` vs. `GAD Bridge Register.pdf · Page 1`) and fetches `/api/v1/projects/{id}/sources/{source_id}/evidence/{block_id}/preview`, which renders the exact PDF page via `pdftoppm` and draws an orange (`#e55517`) bounding box around the extracted span value.
- **3D Corridor Digital Twin (`05-3d-corridor-b07.png`):** Structures are placed along the GeoJSON alignment centerline in Three.js, scaled by `spanM` and `widthM`, and color-coded by audit tone (`fail` → red, `field` → amber, `partial` → muted, `pass` → green). Selecting `B-07` pins its inspection dialog, active checks, and assigned field verification task (`Inspect bridge approach` at `[73.792, 18.612]`).
- **Geometry Profile Scatter & Corridor Map (`07-geometry-scatter.png`, `09-corridor-map-graph.png`):** Officers can inspect `schedule` vs. `drawing` span/width parity across the entire chainage axis and view the interactive GIS alignment and asset-to-source relationship graph.

| B-07 Proof Comparison Dialog with PDF Bounding Box | 3D Corridor Twin & Asset Pinning (`B-07`) |
| :---: | :---: |
| ![B-07 Proof Dialog](../../assets/screenshots/03-b07-proof-dialog-pdf.png) | ![3D Corridor B-07](../../assets/screenshots/05-3d-corridor-b07.png) |

| Geometry Profile Scatter (`schedule` vs. `drawing`) | Corridor Alignment Map & Asset Graph |
| :---: | :---: |
| ![Geometry Scatter](../../assets/screenshots/07-geometry-scatter.png) | ![Corridor Map and Graph](../../assets/screenshots/09-corridor-map-graph.png) |

---

## 5. Horizontal Curve Schedule vs. Plan Annotation Reconciliation (`X04`)

Beyond structure spans and widths, highway DPRs contain extensive horizontal alignment geometry tables (Vol. II) that must match the printed parameter callouts on Plan & Profile sheets (Vol. VI). A common consultant error occurs when a horizontal curve is re-designed (e.g., increasing radius $R$ from `250 m` to `300 m` or adjusting transition length $L_s$ and superelevation $e$) in the alignment software and Plan & Profile sheet, while the printed Horizontal Curve Schedule in Vol. II retains an earlier revision.

### 5.1 Dual-Source Structural Matching (`curve_register.py` + `curve_plan_checks`)

MARG implements rule **`X04` (Printed curve parameter agreement)** via `curve_register.curve_records()` and `validation.curve_plan_checks()`:
1. **Curve Schedule Table Parsing (`section_role='curve_schedule'`):** Recognizes the 12-column horizontal curve schedule header (`Curve`, `PI Ch`, `Delta (deg)`, `R (m)`, `Ls (m)`, `e (%)`, `TS`, `SC`, `CS`, `ST`, `Lc (m)`, `Dir`), extracting curve IDs matching `[A-Z][A-Z0-9]*-\d+` (e.g., `HC-01`, `HC-20`).
2. **Plan Annotation Regex Extraction (`section_role='curve_plan'`):** Extracts inline engineering annotations of the form:
   `HC-20 R=300 m Ls=30 m e=2.5% PI 1+200`
3. **Title-Block Revision & PI Station Pre-Checks:** Before comparing `radius_m`, `transition_m`, or `superelevation_pct`, `curve_plan_checks()` verifies three mandatory identity and version invariants across the `curve_schedule` and `curve_plan` records within the document:
   - **Curve ID (`asset_id`):** Exactly one schedule ID and one plan ID, usable and equal.
   - **Printed Revision (`generic.printed_revision`):** Extracted from `Doc. No. ... Rev <X>` or `REV: <X>` on the page; both pages must carry a unique, usable, and matching revision string.
   - **PI Station (`pi_station`):** Normalized to meters (e.g., `1+200` → `1200`); both must be usable and equal.

If **any** of these three pre-checks fails (e.g., plan is `REV: B` while schedule is `Rev A`, or plan PI is `1+201` vs schedule `1+200`, or two duplicate plan sheets exist for the same curve as tested in `test_curve_plan_comparison_scope`), MARG refuses to perform a misleading numeric comparison and emits `insufficient_evidence` with an explicit diagnostic trace (`"The schedule and plan printed revision must be verified and agree."`).

### 5.2 Empirical Benchmark Results: NH999 & NH-48E

- **1,614-Page `Synthetic_DPR_NH999_Master.pdf` Benchmark:** During native extraction (`MARG_ENABLE_OCR=0`, 68 batches × 24 pages, `95.2 s`), `X04` automatically identified **41 horizontal curve schedule rows** and **41 matching plan annotations**, executing **123 zero-tolerance parameter comparisons** (`41 × 3` parameters: `radius_m`, `transition_m`, `superelevation_pct`). MARG proved **118 exact matches (`pass`)** and flagged **5 exact parameter discrepancies (`fail`)**.
- **Multi-Page Excerpt Verification (`test_nh999_native_curve_and_rate_excerpt`):** Extracting pages `(74, 955, 1147, 1203)` from `Synthetic_DPR_NH999_Master.pdf` isolates `HC-01` at chainage `121,058 m` (`121+058`) with `radius_m = 2000 m` (`curve_schedule`) and verifies all three `X04` comparisons (`radius_m`, `transition_m`, `superelevation_pct`) pass cleanly against `curve_plan` on page `1203`.
- **1,608-Page `Sample_DPR_NH48E_Master.pdf` Benchmark:** The rebuilt 7-volume NH-48E (Khed–Shirur, Km `120+000` to Km `168+500`, `seed=20261206`) evaluation corpus seeds **103 ground-truth defects** (19 Critical, 69 Major, 11 Minor, 4 Advisory; `0` sparse pages). Within this corpus, **39 defects** specifically target **Cross-document consistency** (`D020`–`D058`) and **19 defects** target **Technical validation (design vs code)** (`D001`–`D019`).

### 5.3 Multi-Volume Schedule Discrepancy Taxonomy in `Sample_DPR_NH48E_Master.pdf`

To demonstrate how technical schedule inconsistencies manifest across real 7-volume NHAI submissions, the NH-48E evaluation corpus organizes cross-document schedule conflicts into six structural classes mapped directly to MARG's Engineering Rule Catalogue (`docs/engineering-rule-catalogue.csv`):

| Defect IDs | Rule Family | Discrepancy Class | Representative NH-48E Ground-Truth Examples (Volume & Absolute Master Pages) | Impact if Uncaught |
|---|---|---|---|---|
| `D020`–`D025`, `D040` | `X02` (Chainage Agreement) | **Structure / Facility Station Drift** | `MJB-03`: Schedule B (`159+315`, Vol III p. 275/320/361) vs. Design/Drawings (`159+225`, Vol II p. 220/256, Vol VI p. 1236/1385) — **90 m shift**; `ROB-01`: `148+440` vs `148+370` (**70 m shift**); `Toll Plaza`: `121+175` vs `120+875` (**300 m shift**) | Right-of-way acquisition mismatch, utility shifting misalignment, invalid borehole siting |
| `D026`–`D029`, `D051`–`D053` | `S03` / `X03` (Span Arrangement) | **Span Count & Total Length Mismatch** | `MJB-01`: Schedule B `9 × 35.0 m = 315.0 m` (Vol III p. 275/335) vs. Design/GAD `8 × 35.0 m = 280.0 m` (Vol II p. 220/225); `MJB-05`: `13 × 40.0 m = 520.0 m` vs. `12 × 40.0 m = 480.0 m`; `MJB-02`: GAD `12 × 30.0 m` vs. Design `11 × 30.0 m` | Major structural under-estimation or over-estimation in BOQ concrete & girder quantities |
| `D030`–`D031`, `D050` | `X03` / `S01` / `S02` (Clearance & Width) | **Carriageway Width & Vertical Clearance Drift** | `MNB-07`: Schedule B `11.0 m` vs. Design `12.00 m`; `MJB-02`: Schedule B `11.5 m` vs. Design `12.00 m`; `VUP-05`: Schedule `6.30 m` vs. Design `6.00 m` clearance | Non-compliant bridge deck geometry requiring costly post-award widening |
| `D032`–`D034`, `D037`–`D039` | `X07` / `X08` / `X09` (Totals, Limits, Speed) | **Inventory Totals, Project Limits & Design Speed** | Summary states `118` culverts vs. `120` listed; Main Report states `15` minor bridges vs. `14` in Schedule/BOQ; Schedule A end `168+850` (`48.850 km`) vs. Main Report `168+500` (`48.500 km`); Schedule D speed `100 km/h` vs. Design `80 km/h` (`135+000`–`152+000`) | Package length dispute, orphaned `500 m` pavement gap (`P2` start `135+500` vs `135+000`), speed-geometry inconsistency |
| `D041`–`D044` | `X09` / `S04` (Geotech & Hydrology) | **Founding Depth vs. Borehole & HFL Mismatch** | `MJB-04`: Pile founding depth `31 m` vs. borehole explored `25 m` (Vol IV p. 718); `MNB-12`: `16 m` pile vs. `10 m` borehole; `MJB-02`: Hydrology HFL `164.98 m` vs. Design `165.83 m` | Unverified bearing capacity in unexplored strata; erroneous hydraulic freeboard calculations |
| `D045`–`D049`, `D054`–`D058` | `X04` / `X05` (Curves, Culverts, Junctions) | **Curve Radius, Profile FRL & Configuration** | `HC-12` (`R=2050 m` plan vs `2000 m` schedule), `HC-22` (`1050` vs `1000`), `HC-33` (`210` vs `160`); `VIP-020` FRL `238.284 m` vs `237.834 m`; `CV-012` `2×3.0×3.0` vs `2×5.0` slab; `JN-14`/`JN-51` Type `T` vs `X` | Geometric non-conformance between design tables and issued construction drawings |

### 5.4 Rule Catalogue Coverage & Governance Separation (`G01`–`G07`, `S01`–`S04`, `X01`–`X10`)

MARG's `docs/engineering-rule-catalogue.csv` defines **41 structured rule families** across Cost (`B01`–`B10`), Geometry (`G01`–`G07`), Structures (`S01`–`S04`), Cross-Document Consistency (`X01`–`X10`), Completeness (`C01`–`C06`), and Documentation (`A01`–`A04`). For technical schedule validation, MARG draws a deliberate governance boundary between **cross-source consistency rules** (`compare`) and **code-minimum compliance rules** (`minimum`):

- **Active Cross-Source Consistency Rules (`compare`, `product`):** Rules `SPAN` (`span_m`, tol `0.10 m`), `WIDTH` (`width_m`, tol `0.10 m`), `X04` (`radius_m`, `transition_m`, `superelevation_pct`, tol `0`), and officer-drafted `compare` rules (`POST /rules` + `POST /rules/{id}/approve`) evaluate immediately against normalized facts because they compare two independently extracted claims of the same physical parameter without needing external terrain or traffic-class lookup tables.
- **Gated Technical Code-Minimum Rules (`minimum`):** When an expert drafts a `minimum` rule (e.g., `span_m >= 35 m` linked to a clause in `clauses`), `create_rule()` stores it in `state='draft'`, and `approve_rule()` (`api.py` lines 776–777) enforces an explicit HTTP `409 Conflict` guard: *"Technical rules require an approved applicability model and independent fixture verification."* This prevents uncalibrated statutory thresholds (for example, applying a `100 km/h` plain-terrain minimum radius to an `80 km/h` rolling-terrain section) from flooding appraisal dashboards with false-positive Critical defects. Instead, clause evidence is indexed via PostgreSQL `tsvector` + 768-dimensional `pgvector` embeddings (`marg_clause_index`) so reviewing engineers can attach authoritative IRC/MoRTH citations directly to verified observations.

---

## 6. 10-Slot Crossing Schedule Reconciliation (`U-04`, `U-09`, `U-11`)

Public consultation meetings, Gram Sabha resolutions, and District Collector reviews frequently approve new cattle underpasses (CUPs), vehicular underpasses (VUPs), or canal crossings late in DPR preparation. A persistent failure in highway governance occurs when a crossing is **approved in Vol. I/VII minutes** (`report`) but **omitted from the Structure Schedule** (Vol. III), **missing a dimensioned GAD** (Vol. VI), or **unpriced in the BOQ** (Vol. V).

MARG models every crossing commitment as an **officer-governed 10-slot dossier** in `backend/marg/crossings.py`:

$$\text{SLOTS} = \{\texttt{request}, \texttt{decision}, \texttt{mapping}, \texttt{schedule}, \texttt{drawing}, \texttt{takeoff}, \texttt{boq}, \texttt{omission}, \texttt{exclusion}, \texttt{response}\}$$

### 6.1 Crossing State & Open-Question Logic

| Crossing Case | Consultation Request & Decision | Linked Evidence Slots | Chainage & System | MARG Open Appraisal Questions (`questions[]`) | Commercial Baseline (`quantities()`) |
|---|---|---|---|---|---|
| **`U-04`** (Village road underpass) | `Approved for inclusion` (Demo review committee) | `request`, `decision`, `schedule` (`Crossing schedule.csv`), `drawing` (`Crossing GAD.pdf`, `25 m` vector dim `[40, 115, 180, 115]`), `takeoff` (`20×6×1`), `boq` (`12.3`, `8000 INR/m3`) | `18+910` (`18,910 m`), `design` | `[]` (**Zero open questions — fully reconciled**) | `volume = 120 m³`, `rate = 8,000 INR/m³`, `cost = ₹9,60,000` |
| **`U-09`** (Canal road crossing) | `Approved for inclusion` (Demo review committee) | `request`, `decision` only | `None` (unlinked) | 4 open questions: missing `schedule`, `drawing`, `takeoff`, `boq` | `None` (commercial draft preview blocked with `422`) |
| **`U-11`** (Access crossing) | `Accepted subject to survey` (`conditional`, condition: *"Survey alignment sign-off"*) | `request`, `decision` only | `None` (unlinked) | 1 open question: *"Supply the signed disposition of the condition: Survey alignment sign-off"* | `None` |
| **`UP-28` / `Old name`** (`Mill Road` test) | Approved committee decision | `request` (`Minutes-report.csv`), `decision` | `None` (not yet linked) | Candidate `UP-28` (`14+115`, `design`) surfaced via `village='Mill'` without auto-linking; duplicate passage in `Annex-report.txt` flagged in `repeats[]` | `None` |

### 6.2 Key Governance Guarantees in Crossing Reconciliation

1. **Human-in-the-Loop Commitment Boundaries (`suggestions()` vs. `register_crossing()`):** Textual mentions in reports matching crossing and action keywords (e.g., `underpass`, `culvert`, `approved`, `proposed`) are surfaced via `/crossing-candidates` for officer triage, **never** automatically converted into binding project commitments.
2. **Candidate Matching Without Blind Auto-Linking (`EvidenceIndex`):** When an `approved` or `conditional` crossing lacks a `schedule` or `omission` link, `describe()` queries `index.schedule_keys` on `(asset_id, village, road_name)` to propose matching schedule rows (e.g., proposing `UP-28` for `Old name` via `village='Mill'`). The officer must explicitly inspect and commit the link.
3. **Explicit `omission` vs. `exclusion` Separation:** If a crossing is approved but absent from the Structure Schedule, linking the `schedule` slot clears `omission`, whereas linking `omission` clears `schedule` and raises an actionable finding (*"Confirmed schedule omission: request a revised structure schedule or a signed scope exclusion."*). Only an explicit signed `exclusion` link waives downstream `schedule`/`drawing`/`takeoff`/`boq` requirements.
4. **Cross-System Chainage Mapping Enforcement:** If the consultation passage specifies `chainage_system='existing'` (e.g., `18+640 existing`) while the linked schedule row is `chainage_system='design'`, MARG automatically injects the question: *"Supply the chainage mapping between existing and design for this crossing."* until the `mapping` slot is linked.
5. **Real-Time Commercial Impact Preview (`draft_impact`):** For reconciled crossings like `U-04` (`20 × 6 × 1 = 120 m³` at `₹8,000/m³ = ₹9,60,000`), officers can preview dimension changes directly or upload a draft take-off CSV. Changing depth from `1.0 m` to `1.2 m` yields `volume = 144 m³`, `delta = +24 m³`, and `amount = +₹1,92,000` (`₹11,52,000` total); changing length from `20 m` to `23 m` yields `volume = 138 m³`, `delta = +18 m³`, and `amount = +₹1,44,000`.

![U-04 Crossing Schedule Dossier & Commercial Preview](../../assets/screenshots/04-crossings-u04.png)

---

## 7. Failure-Mode & Edge-Case Analysis Matrix

To satisfy NHAI appraisal reliability requirements, every potential ambiguity or parser failure mode is mapped to a deterministic degradation state rather than silent failure or heuristic guessing.

| # | Failure Mode / Edge Case | Root Cause in DPR Submissions | MARG Detection Mechanism | System Outcome & Audit Guarantee |
|---|---|---|---|---|
| **FM-01** | **Missing Counterpart Document or Row** | Structure listed in Schedule (`B-14`, `B-82`) is omitted from GAD Register | `len(left) == 1` and `len(right) == 0` in `evaluate()` | `insufficient_evidence` (`Required comparable values are missing, ambiguous or unverified.`); zero false pass |
| **FM-02** | **Unspecified Chainage Reference System** | CSV/PDF omits `chainage_system` column (`X-07`) | `asset['system'] == 'unspecified'` when `left and right` present | `insufficient_evidence` (`Verify asset identity: chainage reference system is unspecified.`) |
| **FM-03** | **Cross-System Chainage Mismatch** | Consultation request cites `existing` (`18+640`) while schedule uses `design` (`18+910`) | `requested_system != system` and `'mapping' not in valid` in `crossings.describe()` | Explicit open question requesting `mapping` slot linkage |
| **FM-04** | **Duplicate / Conflicting Schedule Claims** | Two schedules supply different spans (`30 m` and `29 m` for `B-81`) | `len(left) == 2 != 1` (`unique=False`) in `numeric_check()` | `insufficient_evidence`; all 3 inputs (`29`, `30`, `30`) preserved in check payload |
| **FM-05** | **Conflicting Stations on Same Row** | Row has `chainage_m=1200` and `station=1+300` (`T-01`) | `len(stations[identity]) == 2 != 1` in `facts_and_assets()` | `asset['chainage'] = None`; prevents erroneous station plotting |
| **FM-06** | **Conflicting GPS Coordinates** | Same asset appears at `(18, 74)` and `(19, 75)` (`design:X`) | `len(points[identity]) == 2 != 1` in `facts_and_assets()` | `asset['point'] = None`; field task target remains `None` |
| **FM-07** | **Mixed / Hybrid PDF (Native Header + Raster Table)** | Consultant embeds scanned image of table inside vector PDF | `inspect_layout()` detects `/Image` XObject; `previews()` + `ocr()` reads crop | Source marked `status='partial'`; OCR candidates flagged `review_required=True` until officer maps cells |
| **FM-08** | **Vector Drawing Overflow or XObject Complexity** | Dense CAD-exported PDF page exceeds `3,500` path primitives or uses `/XObject` blocks | `dimensions.page_content()` sets `overflow = True` or returns `[]` | Cleanly abstains on vector dimension extraction; retains native text and flags image/residual regions |
| **FM-09** | **Rotated PDF Drawing Page** | Landscape GAD page rotated via `/Rotate 90` | `page.rotation != 0` check in `extract_pdf()` and `page_content()` | Emits `rotated layout` review region `[0, 0, 1, 1]`; skips fragile coordinate table pairing |
| **FM-10** | **Ambiguous Single-Comma Decimal vs. Thousands** | Value `'3,50'` could be European decimal `3.50` or truncated thousands | `text.count(',') == 1 and '.' not in text` in `normalize()` | Returns `(None, None)`; marks fact `status='unresolved'` |
| **FM-11** | **Unverified Excel Formula Cache** | `.xlsx` cell contains `<f>2*3</f><v>6</v>` where cached `<v>` may be stale | `block.get('formula')` check in `source_facts()` | Sets `usable=False, status='unresolved'`; blocks check until officer verifies |
| **FM-12** | **Curve Revision or PI Station Drift (`X04`)** | Curve Plan is `REV: B` while Curve Schedule is `Rev A` (or `PI 1+201` vs `1+200`) | Pre-comparison invariant check in `curve_plan_checks()` | `insufficient_evidence` with explicit revision/station mismatch trace |
| **FM-13** | **Stale Officer Resolution Attempt** | Officer tries to mark observation `resolved` before replacement drawing fixes discrepancy | `passing_recheck(project, item)` in `api.py:decision()` | Rejects with HTTP `409 Conflict` (`Resolution requires a passing check in the current revision.`) |
| **FM-14** | **Stale Source Replacement Race** | Two officers upload replacement files concurrently against the same `supersedes` ID | `supersedes not in project['active']` inside `FOR UPDATE` / `BEGIN IMMEDIATE` transaction | Rejects stale request with HTTP `409 Conflict` |

---

## 8. Verification, Benchmarks & Operational Governance

All technical schedule validation paths in MARG are verified across automated unit/integration suites, parser precision/recall evaluators, and multi-thousand-page synthetic DPR benchmarks.

### 8.1 Verified Test & Benchmark Summary

1. **Automated Test Suite (`backend/tests`):** **47 / 47 tests passed** in `45.80 s` (`39` workflow tests in `test_workflow.py` covering span/width proofs, `B-07`/`B-08`/`C-12`/`B-14`/`B-81`/`B-82`, `X04` curves, `U-04`/`U-09`/`U-11` crossings, `T-01`/`X-07` ambiguity, Excel formula quarantine, mixed PDF OCR crops, and multi-tenant isolation; plus `8` provider tests in `test_providers.py`).
2. **Parser Precision, Recall & Spatial IoU (`backend/marg/evaluate_parsing.py`):**
   - `sample_gad.pdf` (1 page native): `0.141 s`, **`6/6` facts (100% precision & recall)**.
   - `schedule.pdf` (1 page native): `0.251 s`, **`2/2` facts, `2/2` regions (`IoU >= 0.5`)**.
   - `drawing.pdf` & `corrected-drawing.pdf` (1 page native each): `0.120 s` / `0.135 s`, **`1/1` fact, `1/1` region (`IoU >= 0.5`)**.
   - `mixed-report.pdf` (2 pages, `OCR=1`): `2.902 s` (`1.451 s/page`), `1/2` auto-assigned (native), `3` review items (`0` unflagged misses).
   - `scanned-drawing.pdf` (1 page, `OCR=1`): `21.212 s`, `0/1` auto-assigned (safely abstained), `3` review items (`0` unflagged misses).
3. **Incremental Revision Benchmark (`test_officer_pdf_review_acceptance`):**
   - Initial 2 uploads (`schedule.pdf` + `drawing.pdf`, 3 pages, 3 numeric evaluations): **`0.509 s`**.
   - Superseding upload (`corrected-drawing.pdf`, 1 page): **`0.173 s`**, re-parsing only **1 page** (instead of 3) and running **1 numeric evaluation** (`1/5` checks changed, `99.8 MiB` sampled process RSS).
   - Multi-tenant security check: a second authenticated owner querying the first owner's project, original drawing blob, or observation receives **`404 Not Found`**.
4. **Full-Scale DPR Stress Benchmarks:**
   - **`Synthetic_DPR_NH999_Master.pdf` (1,614 pages, `4,183,151` bytes):** Full extract with Poppler residual scanning completed in **`173.446 s` (`0.107 s/page`)** across **68 batches × 24 pages** with **`80.94 MiB` peak Python `tracemalloc` heap**, producing `27,874` blocks/facts, `3,305` records, `90` assets, and validating **`2,897` checks in `0.987 s`**.
   - **`Sample_DPR_NH48E_Master.pdf` (1,608 pages, 7 volumes, `seed=20261206`):** Zero sparse pages (`<120` body chars = `0`), **103 seeded defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory; `0` unmatched locations) verified against `Ground_Truth_Answer_Key_NH48E.xlsx` and `expected_nh48e_summary.json`.

### 8.2 Governance Lifecycle & Field Verification Closure

MARG enforces a strict separation between machine detection and human sign-off:
- **Machine-Proposed Findings:** Failed checks generate `machine_proposed` observations. Officers record `confirmed`, `rejected`, `needs_verification`, `clarification_requested`, `resolved`, or `reopened` actions with mandatory rationale (`min_length=3`) and optimistic concurrency (`version` lock).
- **Mandatory Recheck Gate for Resolution:** An observation cannot transition to `resolved` until a superseding upload or evidence verification yields a passing check in the active revision (`passing_recheck() != None`), while the historical revision's trace (`|30 − 25| = 5 m`) remains permanently readable in `revisions/{number}` and `audit`.
- **Geofenced Field Verification:** When an officer dispatches a field engineer to inspect `design:B-07` (`[73.792, 18.612]`, `100 m` radius, `30 m` max GPS accuracy), PostGIS `ST_Distance` (or Haversine fallback in local mode) classifies photo submissions as `within`, `uncertain`, `outside`, or `unverified` (`api.py:location_status()`), closing the loop between schedule discrepancies and physical site reality.

### 8.3 End-to-End Revision Recheck Trace (`B-07` & `B-81`)

The following verified transition trace from `test_comparison_proof_revision_and_review` and `test_officer_pdf_review_acceptance` demonstrates how MARG prevents both premature closure and historical trace erasure across DPR revisions:

| Step | API Action & Payload | Project Revision | Check Outcome (`SPAN`) | Observation State & Flags | Audit Invariant Verified |
|---|---|---|---|---|---|
| **1. Initial Ingestion (`r1`)** | `POST /uploads` (`Structure Schedule.csv`, `GAD Bridge Register.pdf`) | `1` | `fail`: `\|30 − 25\| = 5 m. Tolerance 0.10 m.` | `state='machine_proposed'`, `current=True`, `version=1` | Discrepancy pinned to `CSV · R2C5` & `Page 1`; `B-14` (`36 m` vs missing) simultaneously recorded as `insufficient_evidence` |
| **2. Officer Confirmation** | `POST /observations/{id}/decisions` (`action='confirmed'`, `version=1`, `reason='Verified both records.'`) | `1` | `fail` (unchanged) | `state='confirmed'`, `current=True`, `version=2` | Subsequent stale write with `version=1` rejected with HTTP `409 Conflict` |
| **3. Premature Resolution Guard** | `POST /observations/{id}/decisions` (`action='resolved'`, `version=2`) | `1` | `fail` | Rejected (`409`) | `passing_recheck()` returns `None`; officers cannot waive an active discrepancy as `resolved` without updated evidence |
| **4. Superseding Drawing (`r2`)** | `POST /uploads` (`supersedes=drawing_id`, `03_revised_gad_register.csv` or `corrected-drawing.pdf` with `B-07 = 30 m`) | `2` | `pass`: `\|30 − 30\| = 0 m. Tolerance 0.10 m.` | `current=False`, `revalidation='pass'`, `can_resolve=True`, `check.revision=1` | Historical `r1` snapshot (`revisions/1`) still returns the `5 m` failure trace; only the replaced drawing is re-parsed (`0.173 s`) |
| **5. Verified Resolution** | `POST /observations/{id}/decisions` (`action='resolved'`, `version=2`, `reason='Revised drawing reconciles.'`) | `2` | `pass` | `state='resolved'`, `version=3` | Audit log records `check_id` and `checked_revision=2`; `GET /exports/review?state=resolved` exports the complete closed-loop proof |

### 8.4 Hybrid Scan & OCR Region Recovery Workflow (`Mixed.pdf` & `mixed-report.pdf`)

Real NHAI DPRs frequently mix native vector headings with embedded raster tables (`image/png` or scanned `/XObject` blocks inside PDF pages). Rather than silently dropping raster regions or blindly trusting raw OCR strings:
1. `extract_pdf()` flags every embedded image and unassigned visual ink cluster (`residuals()`) with `review_required=True` and sets `source['status'] = 'partial'`.
2. When `MARG_ENABLE_OCR=1`, mixed pages containing one readable heading and a single image crop (`0.01 <= area_ratio <= 0.70`) invoke crop-scoped OCR at `scale=2200` (`test_mixed_page_reader_receives_only_scan_crop`), mapping normalized bounding boxes back into page coordinates (`[.275, .7625, .455, .815]`).
3. Every OCR candidate enters with `review_required=True` and `usable=False`—meaning OCR alone **never** creates an unverified numeric discrepancy or pass.
4. Through `/sources/{id}/evidence/{block_id}/review` (`disposition='mapped'`), an officer inspects the highlighted crop preview (`GET .../preview`) and records verified field values (`{'asset_id': 'B-42', 'chainage_system': 'design', 'span_m': '25'}`). MARG emits `method='officer_verified'` blocks linked via `derived_from=block_id`, marks the region resolved, triggers `revision(project, [source_id])`, and immediately includes `design:B-42` (`25 m`) in cross-source schedule validation.

---

## 9. Deployment Readiness, Operational Governance & Roadmap

MARG's Technical Schedule Validation subsystem is production-ready in dual runtime modes:
- **Local Single-Reviewer Mode (`MARG_MODE=local`):** Zero external cloud dependencies; SQLite `BEGIN IMMEDIATE` serialization, deterministic local blob storage, and instant FastAPI/Next.js execution for offline DPR appraisal desks and evaluator verification.
- **Shared Multi-Tenant Cloud Mode (`MARG_MODE=shared`):** Supabase PostgreSQL with PostGIS `3.3.7` (`geography(Point, 4326)` GiST index), `pgvector 0.8.2` (`vector(768)` clause search), Row-Level Security across all 7 tables (`rowsecurity = true`), append-only audit triggers (`audit_append_only`), Realtime `marg_events` notifications, and leased background ingestion workers (`45-minute` lease with `FOR UPDATE SKIP LOCKED` and automatic expired-lease reclaim).

### 9.1 Summary of Engineering Contributions for NHAI Appraisal

By replacing ad-hoc manual spreadsheet checks and hallucination-prone generative prompts with **reference-system-isolated asset keys**, **exact `Decimal` unit normalization**, **vector witness-line dimension extraction**, **curve title-block/station invariants (`X04`)**, **10-slot crossing commitment dossiers (`U-04`, `U-09`, `U-11`)**, and **explicit abstention on missing or ambiguous evidence**, MARG ensures that NHAI appraisal teams obtain mathematically verifiable, page-anchored, and legally defensible technical schedule audits at scale.

