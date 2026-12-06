# Evaluator Testing Guide & Sample Verification Kit

> **Target Audience:** NHAI Innovation Hackathon 8.0 Technical Jury, Domain Experts, and Independent QA Evaluators  
> **Live Hosted Portal:** [https://marg.24070579.workers.dev/](https://marg.24070579.workers.dev/)  
> **Automated Smoke Script:** [`run_evaluator_smoke_test.py`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py) | **Expected Key:** [`expected_outputs.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/expected_outputs.json)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. Purpose & Four-Tier Verification Architecture

Technical reviewers evaluating AI-enabled Detailed Project Report (DPR) platforms require more than slide-deck claims or curated screenshots. **MARG (Multi-source Audit & Road Governance)** ships a self-contained, reproducible verification kit enabling NHAI evaluators to test every architectural invariant—extraction, `Decimal` normalization, cross-document comparison, explicit abstention on missing evidence, observation adjudication, revision revalidation, 3D/GIS visualization, and large-volume (1,600+ page) scalability—through four independent verification tracks:

| Verification Track | Execution Time | Prerequisites | What It Proves |
|---|---|---|---|
| **Track A: Turnkey Offline Smoke Test** | ~10 seconds | Python 3.11+ & `backend/requirements.txt` (`MARG_MODE=local`) | Executes full API lifecycle against [`sample_data/`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data): rule activation, `B-07` `5 m` span discrepancy, `E-02` `₹15,000` BOQ failure, `B-14` abstention (`insufficient_evidence`), Revision 2 revalidation (`can_resolve=True`), DuckDB analytics, and exports. |
| **Track B: Live Hosted Portal Walkthrough** | ~5 minutes | Modern browser + Internet (`marg.24070579.workers.dev`) | Demonstrates 121-frame corridor diorama, 1-click Demo Officer login (`Western Bypass Corridor`), Poppler PDF bounding-box proof drawer, Revision 2 upload, `U-04` vector CAD commercial simulator (`+₹1,92,000`), 3D Corridor Twin, and `390×844` mobile Field PWA. |
| **Track C: 1,608-Page NH-48E Master DPR Audit** | 5–15 minutes | `sample_data_large/` PDFs & Excel key | Enables evaluators to spot-check or ingest a full 7-volume, 1,608-page synthetic NHAI DPR ([`Sample_DPR_NH48E_Master.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Sample_DPR_NH48E_Master.pdf)) containing `103` seeded defects verified against [`Ground_Truth_Answer_Key_NH48E.xlsx`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Ground_Truth_Answer_Key_NH48E.xlsx) and [`expected_nh48e_summary.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/expected_nh48e_summary.json). |
| **Track D: Full Regression & Parsing Suite** | 1–4 minutes | `pytest`, `evaluate_parsing.py`, `benchmark_nh999_ocr.py` | Verifies all `47/47` backend tests, labelled PDF precision/recall (`IoU >= 0.5`), native vs. OCR performance on `Synthetic_DPR_NH999_Master.pdf` (`1,614` pages), and live Supabase/Ollama/Gemini/Poppler health (`check_services.py`). |

![MARG Observation Lifecycle & Proof Verification](../assets/diagrams/arch_12_observation_lifecycle.png)

### 1.1 System & Dual-Runtime Context for Evaluators

Evaluators can inspect MARG in two identical functional modes backed by the same FastAPI and React codebases:
- **Local Mode (`MARG_MODE=local`):** Persists transactional state in SQLite (`.marg/workspace.sqlite3`) and original files in `.marg/objects/` with fixed reviewer identity `'local-reviewer'`. Ideal for air-gapped or rapid offline smoke testing.
- **Shared Production-Like Mode (`MARG_MODE=shared`):** Persists state in Supabase PostgreSQL (`marg` schema + RLS-protected `public.marg_members` / `public.marg_events`), PostGIS `3.3.7` (`marg.marg_locations`), pgvector `0.8.2` (`marg.marg_clause_index`), private Storage (`marg-private`), leased background ingestion (`marg.worker`), and Supabase Auth.

| MARG System Overview | Dual-Runtime Architecture (Local vs. Shared) |
| :---: | :---: |
| ![System Overview](../assets/diagrams/arch_01_system_overview.png) | ![Feasibility Dual Runtime](../assets/diagrams/arch_04_feasibility_dual_runtime.png) |

---

## 2. Included Sample Verification Dataset (`sample_data/` & `expected_outputs.json`)

The [`sample_data/`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data) folder provides nine deterministic engineering files modeled on NHAI Package `NH 48` structures, BOQ estimates, crossing consultations, and GeoJSON alignments, accompanied by [`expected_outputs.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/expected_outputs.json).

### 2.1 File-by-File Inventory

| File | Upload Role | Exact Test Data & Embedded Engineering Cases |
|---|---|---|
| [`01_structure_schedule.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/01_structure_schedule.csv) | `schedule` | Master structure register (`design` chainage system): `B-07` (Bridge, Ch. `12+400`, `span_m=30`, `width_m=12.5`, GPS `18.612, 73.792`), `B-08` (Bridge, Ch. `18+200`, `24 m`, `10.5 m`), `C-12` (Culvert, Ch. `25+550`, `8 m`, `8.0 m`), `B-14` (Bridge, Ch. `33+700`, `36 m`, `13.0 m`). |
| [`02_gad_bridge_register.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/02_gad_bridge_register.csv) | `drawing` | Revision 1 GAD register (`design` system): `B-07` shows `span_m=25` (`GAD-007-R1` → **`5 m` span discrepancy**), `B-08` matches (`24 m`, `10.5 m` → **Pass**), `C-12` shows `width_m=7.6` (`GAD-012-R1` → **`0.4 m` width discrepancy**), and **`B-14` is intentionally omitted** (verifies **`insufficient_evidence` abstention**). |
| [`03_revised_gad_register.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/03_revised_gad_register.csv) | `drawing` | Revision 2 consultant replacement (`GAD-007-R2`): corrects `B-07` `span_m` from `25` to `30` while leaving `C-12` at `7.6`. Verifies `supersedes` replacement, preserved Revision 1 trace/history, `can_resolve=True` on `B-07`, and continued failure on `C-12`. |
| [`04_boq_with_discrepancy.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/04_boq_with_discrepancy.csv) | `boq` | Four priced BOQ lines (`INR`): `E-01` (`1270 × 250 = 317500` → **Pass**), `E-02` (`130 × 4500 = 585000` vs declared `570000` → **`15,000 INR` Fail**), `E-03` (`700 × 420 = 294000` → **Pass**), and `E-04` (`"1,25,000" × 10 = "12,50,000"` → **Pass**, proving Indian `2,2,3` lakhs/crores digit-grouping normalization). |
| [`05_crossing_consultation.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/05_crossing_consultation.csv) | `report` | Three consultation records: `U-04` (Approved for inclusion at Ch. `18+910`), `U-09` (Approved), `U-11` (Accepted subject to survey alignment sign-off → `Conditional`). |
| [`06_crossing_schedule.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/06_crossing_schedule.csv) | `schedule` | Links `U-04` (`Underpass`, `18+910`, `design`) to the crossing dossier `schedule` evidence slot. |
| [`07_crossing_takeoff.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/07_crossing_takeoff.csv) | `other` | Rectangular concrete take-off for `U-04`, item `12.3`: `20 × 6 × 1 = 120 m³`. |
| [`08_crossing_boq.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/08_crossing_boq.csv) | `boq` | BOQ unit rate for item `12.3`: `m3`, `INR`, `rate=8000` (baseline `120 × 8000 = ₹9,60,000`). |
| [`09_alignment.geojson`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/09_alignment.geojson) | `alignment` | 13-point GeoJSON `LineString` spanning `[73.838, 18.566]` to `[73.653, 18.737]` for MapLibre/deck.gl and 3D Corridor Twin projection. |

### 2.2 Ground-Truth Expected Outputs (`expected_outputs.json`)

Every evaluator run against `sample_data/` must reproduce the exact deterministic traces codified in [`expected_outputs.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/expected_outputs.json):

| Category | Asset / Item | Rule | Expected Outcome & Exact Deterministic Trace |
|---|---|---|---|
| **Discrepancy** | `design:B-07` | `SPAN` (`tol 0.10`) | `fail` — `\|30 − 25\| = 5 m. Tolerance 0.10 m.` (`Major`) |
| **Discrepancy** | `design:C-12` | `WIDTH` (`tol 0.10`) | `fail` — `\|8 − 7.6\| = 0.4 m. Tolerance 0.10 m.` (`Major`) |
| **Discrepancy** | `unspecified:E-02` | `BOQ` (`tol 0.01`) | `fail` — `130 × 4500 = 585000. Declared 570000. Absolute difference 15000, tolerance 0.01.` (`Major`) |
| **Pass** | `design:B-08` | `SPAN` (`tol 0.10`) | `pass` — `\|24 − 24\| = 0 m. Tolerance 0.10 m.` |
| **Pass** | `unspecified:E-01` | `BOQ` (`tol 0.01`) | `pass` — `1270 × 250 = 317500. Declared 317500. Absolute difference 0, tolerance 0.01.` |
| **Pass (Indian Grouping)** | `unspecified:E-04` | `BOQ` (`tol 0.01`) | `pass` — `125000 × 10 = 1250000. Declared 1250000. Absolute difference 0, tolerance 0.01.` |
| **Abstention** | `design:B-14` | `SPAN` (`tol 0.10`) | `insufficient_evidence` — Omitted from `02_gad_bridge_register.csv`; zero false pass |
| **Revision 2 Recheck** | `design:B-07` | `SPAN` (`tol 0.10`) | `pass` after replacing `02_gad_bridge_register.csv` with `03_revised_gad_register.csv`; `current=False, revalidation='pass', can_resolve=True` |
| **Crossing Preview** | `U-04` (`12.3`) | `quantities()` | Baseline `120 m³` (`₹9,60,000`) -> Draft `20 × 6 × 1.2` = `144 m³` (`₹11,52,000`), **`cost_delta = +₹1,92,000`** |

---

## 3. Track A: Turnkey 10-Second Offline Smoke Test (`run_evaluator_smoke_test.py`)

### 3.1 Execution Command

From the repository root (`d:\MARG.io`), execute:

```powershell
python docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py
```

The script requires no running server, no Docker daemon, and no external API keys. It uses FastAPI's in-process `TestClient` against an isolated `tempfile.TemporaryDirectory()` (`MARG_MODE=local`, `MARG_SEED_DEMO=0`).

### 3.2 Seven-Stage Code Dissection

1. **Stage 1 — Environment Isolation & Health Probe (`L18-L32`):** Sets `MARG_MODE="local"`, `MARG_DATA_DIR=tmpdir`, and `MARG_SEED_DEMO="0"` before importing `marg.api`. Calls `GET /health` and asserts `HTTP 200` (`SELECT 1 FROM workspaces LIMIT 1`).
2. **Stage 2 — Project Creation (`L33-L45`):** Calls `POST /api/v1/projects` with `manifest: ["schedule", "drawing", "boq", "alignment", "report"]`, creating `Revision 0` and capturing the generated `pid`.
3. **Stage 3 — Explicit Rule Activation (`L46-L66`):** Activates the default draft `BOQ` (`product`) rule via `POST /rules/{id}/approve`, then drafts and activates explicit `SPAN` (`span_m`, `compare`, `0.10`) and `WIDTH` (`width_m`, `compare`, `0.10`) comparison rules—demonstrating MARG's zero-hidden-rules governance model.
4. **Stage 4 — Revision 1 Multi-Source Upload (`L67-L84`):** Uploads `01_structure_schedule.csv`, `02_gad_bridge_register.csv`, `04_boq_with_discrepancy.csv`, and `09_alignment.geojson` via `POST /uploads`, saving `gad_source_id` for Revision 2 replacement.
5. **Stage 5 — Observation Proof, Officer Confirmation & `B-14` Abstention (`L85-L102`):**
   - Queries `GET /observations` and opens `GET /observations/{b07_id}`, asserting `"|30"` and `"5 m"` appear in `check.trace`.
   - Submits `POST /observations/{b07_id}/decisions` (`action="confirmed"`, `version=b07_detail["version"]`) and asserts `HTTP 200`.
   - Reads `GET /projects/{pid}` and asserts `B-14` (`schedule vs drawing`) has `outcome == "insufficient_evidence"`.
6. **Stage 6 — Revision 2 Supersession & `can_resolve` Gate (`L103-L113`):** Uploads `03_revised_gad_register.csv` with `supersedes=gad_source_id`. Queries `GET /observations/{b07_id}` and asserts:
   `b07_after["current"] is False and b07_after["revalidation"] == "pass" and b07_after["can_resolve"] is True`.
7. **Stage 7 — Exports & DuckDB Analytics (`L114-L130`):** Fetches `GET /exports/review`, `GET /exports/facts`, and `GET /analytics`, printing a structured JSON verification report.

### 3.3 Expected Console Output

```json
{
  "status": "PASS",
  "revision_1_observations": 3,
  "b07_r1_trace": "|30 \u2212 25| = 5 m. Tolerance 0.10 m.",
  "b14_outcome": "insufficient_evidence",
  "e02_boq_fail_present": true,
  "b07_r2_revalidation": "pass",
  "b07_r2_can_resolve": true,
  "analytics": {
    "revision": 7,
    "engine": "duckdb",
    "counts": {
      "insufficient_evidence": 3,
      "pass": 11,
      "fail": 2
    },
    "total": 16
  }
}
```

*(Note: Total `checks` equals `16` because `1` `COVERAGE` report check remains `insufficient_evidence` alongside `B-14` `span_m` and `width_m` `insufficient_evidence` checks; `B-07` span flips from `fail` to `pass` in the final revision leaving `C-12` width and `E-02` BOQ as the `2` active `fail` checks, while `analytics.engine` reports `"duckdb"` when DuckDB is installed or `"python"` otherwise.)*

---

## 4. Track B: Live Hosted Portal Walkthrough (5 Minutes)

Evaluators can verify the complete production-style deployment—including Supabase Auth, PostgreSQL/PostGIS/pgvector persistence, private storage, and interactive 2D/3D visualizations—directly at **[https://marg.24070579.workers.dev/](https://marg.24070579.workers.dev/)**.

### Step 1: Landing Diorama & One-Click Demo Officer Sign-In
1. Open `https://marg.24070579.workers.dev/` and scroll smoothly down the landing page to observe the **121-frame WebP corridor construction diorama** (`frame_0001.webp`–`frame_0121.webp`) and architectural telemetry overlay.
2. Click **Go to console** in the top navigation bar (or navigate to `/projects`).
3. On the authentication card, click **Continue as Demo Officer (Synthetic Data)** (`POST /api/v1/auth/demo-session`). MARG signs into an isolated demo officer session and automatically provisions **Western Bypass Corridor (`NH 48 · PKG-07`)** via `seed_demo()`.

### Step 2: Overview KPI Dashboard (`/overview`)
1. Open **Western Bypass Corridor** (`NH 48 · PKG-07`).
2. Inspect the Executive Overview cards: active revision counter (`Revision 01`), extracted fact count, active `BOQ` coverage bar (`received`, `evaluated`, `passed`, `failed`), MapLibre/deck.gl or linear route alignment canvas, and quick links into open observations.

![Overview KPI Dashboard](../assets/screenshots/02-overview-dashboard.png)

### Step 3: Observations Proof Drawer, Poppler Highlight & Lifecycle (`/observations`)
1. Navigate to **Observations** in the left governance sidebar.
2. Observe the `3` active Revision 1 findings (`B-07` span discrepancy, `C-12` width discrepancy, `E-02` BOQ arithmetic error).
3. Click **Schedule span reconciliation** (`B-07`) to open the modal proof drawer (`<dialog className="proof-dialog">`):
   - Verify the deterministic trace: `|30 − 25| = 5 m. Tolerance 0.10 m.`
   - Inspect the two side-by-side input cards: `Structure Schedule.csv` (`CSV · R2C5`, `raw: "30"`, `30 m`) and `GAD Bridge Register.pdf` (`Page 1`, `raw: "25 m"`, `25 m`).
   - Click **Show source page** under `GAD Bridge Register.pdf` to trigger `GET /sources/{sid}/evidence/{bid}/preview`. Confirm Poppler renders Page 1 on demand with `#e55517` locator highlight.
4. Under **Record a decision**:
   - Confirm that **`Resolved` is absent** from the Action dropdown (`can_resolve == false` while `B-07` is failing).
   - Select **Confirmed**, enter a rationale (e.g., `"Verified 5 m span discrepancy on Sheet 1 during NHAI jury walkthrough."`), optionally test **Severity override** (`Critical`), and click **Save decision**.
   - Confirm the **Decision history** timeline updates immediately while `check['severity']` remains `Major`.

| Observation Lifecycle State Machine | B-07 Proof Drawer & Poppler Highlight |
| :---: | :---: |
| ![Observation Lifecycle](../assets/diagrams/arch_12_observation_lifecycle.png) | ![B-07 Proof Dialog](../assets/screenshots/03-b07-proof-dialog-pdf.png) |

### Step 4: Revision 1 → Revision 2 Replacement & Resolution (`/documents` → `/revisions`)
1. Navigate to **Documents** (`/documents`).
2. In the upload form:
   - Under **Replace active source**, select `GAD Bridge Register.pdf`.
   - Select [`03_revised_gad_register.csv`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data/03_revised_gad_register.csv) from `sample_data/`.
   - Click **Upload and validate** and observe the multi-phase `DprParsingLoader` progress overlay.
3. Navigate to **Revisions** (`/revisions`), select **Revision 2**, and verify that `SPAN:design:B-07:schedule vs drawing` appears as the changed check (`|30 − 30| = 0 m`, `Pass`).
4. Return to **Observations**, verify `B-07` now shows **`Historical · Pass`**, open its proof drawer, and confirm **`Resolved` is now enabled** (`can_resolve=True`) while the Revision 1 `5 m` trace and officer confirmation remain preserved.

### Step 5: Crossing Appraisal, Vector CAD SVG & Commercial Preview (`/crossings`)
1. Navigate to **Crossing appraisal** (`/crossings`).
2. Select **`U-04`** (Village road underpass at Ch. `18+910`).
3. Verify the linked evidence slots: Consultation decision (`Approved for inclusion`), Schedule (`18+910`), Drawing (`Crossing GAD.pdf` vector dimension `25 m` rendered as an interactive SVG with witness lines), Take-off (`20 × 6 × 1 = 120 m³`), and BOQ (`₹8,000/m³`).
4. Under **Commercial impact preview**, enter draft dimensions `Length = 20`, `Width = 6`, `Depth = 1.2` and click **Preview impact**.
5. Verify MARG computes `144 m³`, `₹11,52,000`, and **`+₹1,92,000` delta** without mutating the baseline `Revision 2` project state.

### Step 6: BOQ Cost Audit (`/cost`), 3D Corridor Twin (`/model`) & Field PWA (`/field`)
1. **Cost & BOQ (`/cost`):** Verify `E-02` displays `130 × 4500 = 585000. Declared 570000. Absolute difference 15000` alongside `boq_coverage` telemetry.
2. **3D Corridor Model (`/model`):** Switch camera presets (`ISO`, `TOP`, `LEFT`, `FRONT`), click `B-07` on the 3D alignment to verify actual extracted properties (`30 m` span, `12.5 m` width—never fabricated defaults) and toggle **Measure** to compute corridor distance/area.
3. **Field Evidence (`/field`):** Inspect the pre-seeded geofenced task for `B-07` (`18.61200, 73.79200`, `100 m` radius, `30 m` max GPS accuracy). Resize the browser viewport to `390×844` (or open on mobile) to inspect the responsive Field PWA layout, IndexedDB Sync Outbox (`12 photos / 48 MiB`), and officer photo review controls.

| U-04 Crossing Appraisal & Vector SVG | Cost & BOQ Arithmetic Audit |
| :---: | :---: |
| ![U-04 Crossing Appraisal](../assets/screenshots/04-crossings-u04.png) | ![Cost BOQ Audit](../assets/screenshots/06-cost-boq-audit.png) |

| 3D Corridor Digital Twin (`/model`) | Desktop Field Operations (`/field`) | Mobile Field PWA (`390×844`) |
| :---: | :---: | :---: |
| ![3D Corridor Twin](../assets/screenshots/05-3d-corridor-b07.png) | ![Field Desktop](../assets/screenshots/15-field-desktop.png) | ![Field Mobile](../assets/screenshots/08-field-mobile.png) |

### Step 7: Scan Directly on a Mobile Phone (Workspace-Aware QR Routes)

Evaluators wishing to test live smartphone camera capture (`capture="environment"`), GPS acquisition (`locate()`), or PWA home-screen installation without typing URLs can scan either ISO/IEC 18004 ECC-M verified QR code below. Both open your active account's workspaces dynamically; once inside any workspace (`/projects/:id/field`), click **Phone capture QR** to display a live workspace- and task-specific QR code (`/projects/<id>/field?task=<tid>`). Full protocol documentation, `IndexedDB` outbox internals, and PostGIS geofencing proofs are detailed in [`07_mobile_field_capture_guide/MOBILE_FIELD_CAPTURE_GUIDE.md`](file:///d:/MARG.io/docs/hackathon-dossier/07_mobile_field_capture_guide/MOBILE_FIELD_CAPTURE_GUIDE.md).

| Mobile Field Workspaces (`/field`) | Corridor Workspace Portfolio (`/projects`) |
| :---: | :---: |
| ![Mobile Field Workspaces QR](../assets/diagrams/qr_field_workspaces.png) | ![Corridor Workspace Portfolio QR](../assets/diagrams/qr_projects_portfolio.png) |

---

## 5. Track C: 1,608-Page Seven-Volume NH-48E Benchmark (`sample_data_large/`)

To allow evaluators to audit MARG against a realistic, full-length multi-volume highway DPR without relying on proprietary third-party client files, the dossier includes a complete **1,608-page synthetic NH-48E DPR** (`Khed – Shirur Section, Km 120+000 to Km 168+500`, deterministic `seed = 20261206`) in [`sample_data_large/`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large).

### 5.1 Complete Seven-Volume Corpus Inventory

| Volume / Artifact | Pages | Engineering Scope & Embedded Content | Direct Repository Link |
|---|---|---|---|
| **Master Merged DPR** | **1,608** | Continuous compiled submission (`0` sparse pages `< 120` body chars) | [`Sample_DPR_NH48E_Master.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Sample_DPR_NH48E_Master.pdf) |
| **Vol I — Main Report** | 70 | Executive summary, project alignment, traffic & design standards, certification blocks | [`Vol_I_Main_Report.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Vol_I_Main_Report.pdf) |
| **Vol II — Design Report** | 200 | Horizontal curves (`HC-*`), vertical VIPs (`VIP-*`), pavement & structure design sheets | [`Vol_II_Design_Report.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Vol_II_Design_Report.pdf) |
| **Vol III — Technical Schedules** | 166 | Schedule A/B/C/D structure lists, major/minor bridges, VUP/LVUP/PUP, culverts | [`Vol_III_Technical_Schedules.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Vol_III_Technical_Schedules.pdf) |
| **Vol IV — Survey & Investigation** | 508 | Topographic, geotechnical borehole logs, hydrology, and traffic survey appendices | [`Vol_IV_Survey_Investigation_Reports.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Vol_IV_Survey_Investigation_Reports.pdf) |
| **Vol V — BOQ & Cost Estimate** | 237 | Abstract of cost, priced BOQ bills (`RW-*`, `ST-*`), detailed rate analyses | [`Vol_V_BOQ_and_Cost_Estimate.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Vol_V_BOQ_and_Cost_Estimate.pdf) |
| **Vol VI — Engineering Drawings** | 319 | Plan & profile sheets, GADs, cross-sections, curve & structure callouts | [`Vol_VI_Engineering_Drawings.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Vol_VI_Engineering_Drawings.pdf) |
| **Vol VII — Env, Social & Utility** | 108 | Forest/tree felling, utility shifting, LA schedules, clearance registers | [`Vol_VII_Env_Social_Utility.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Vol_VII_Env_Social_Utility.pdf) |
| **Ground-Truth Answer Key** | Excel | Complete 103-defect register with requirements, actions & page locators | [`Ground_Truth_Answer_Key_NH48E.xlsx`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Ground_Truth_Answer_Key_NH48E.xlsx) |
| **Machine-Readable Summary** | JSON | Programmatic defect index (`expected_nh48e_summary.json`) | [`expected_nh48e_summary.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/expected_nh48e_summary.json) |
| **Reproducible Generator** | Python | Deterministic 7-volume build pipeline (`seed=20261206`) | [`generator/run_all.py`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/generator/run_all.py) |

### 5.2 Ground-Truth Defect Distribution (`103` Seeded Defects)

| Defect Category | Count | Severity Breakdown | Example Defect Types |
|---|---|---|---|
| **Technical validation (design vs code)** | 19 | Critical / Major | Sub-minimum curve radii (`HC-03`, `HC-16`, `HC-30`), excessive grades (`VIP-006`, `VIP-036`, `VIP-067`), low `K` vertical curves (`VIP-005`), insufficient VUP/LVUP vertical clearance (`VUP-03`, `VUP-06`, `LVUP-02`), narrow bridge width (`MNB-08`) |
| **Cross-document consistency** | 39 | Critical / Major / Minor | Structure chainage mismatches between Schedule B and drawings (`MJB-03`, `MNB-02`, `MNB-09`), curve annotation mismatches |
| **Completeness** | 13 | Critical / Major | Missing geotechnical borehole logs (`MNB-06`, `ROB-02`), omitted GADs in Vol VI (`MNB-10`) |
| **BOQ / cost estimate** | 27 | Major / Minor | Duplicate BOQ line items (`RW-302`, `ST-704`, `ST-703`), BOQ extension & rate-analysis mismatches |
| **Advisory / documentation** | 5 | Advisory | Unsigned certification page (`Vol I p. 2`), superseded code editions (`IRC:37-2012`, `IRC:SP:84-2009`) |
| **Total** | **103** | **19 Critical · 69 Major · 11 Minor · 4 Advisory** | **0 unmatched locations across all 1,608 pages** |

### 5.3 Evaluator Spot-Check Matrix (Exact Page Anchors)

Evaluators opening [`Sample_DPR_NH48E_Master.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Sample_DPR_NH48E_Master.pdf) or individual volume PDFs can immediately inspect these ground-truth defects from [`expected_nh48e_summary.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/expected_nh48e_summary.json):

| Defect ID | Severity | Category | Title & Technical Finding | Volume & Local Page | Master PDF Page (`1,608p`) |
|---|---|---|---|---|---|
| `D001` | `Critical` | Technical validation | `HC-03`: `R = 300 m` (< `360 m` min at `100 km/h`, req. `e = 8.3% > 7.0%`) | Vol II `p. 4, 7`; Vol VI `p. 19` | `p. 74, 77, 1200` |
| `D002` | `Critical` | Technical validation | `HC-16`: `R = 190 m` (< `230 m` min at `80 km/h`, req. `e = 8.4% > 7.0%`) | Vol II `p. 4, 20`; Vol VI `p. 34` | `p. 74, 90, 1215` |
| `D004` | `Critical` | Technical validation | `VIP-006`: Gradient `+3.80%` exceeds `3.3%` Plain terrain limit | Vol II `p. 47`; Vol VI `p. 18` | `p. 117, 1199` |
| `D020` | `Critical` | Cross-document | `MJB-03`: Chainage differs between Technical Schedule and design/drawings | Vol III | `p. 275, 320, 361` |
| `D060` | `Critical` | Completeness | `ROB-02`: Geotechnical borehole log omitted from Investigation Volume | Vol IV | `p. 629` |
| `D061` | `Major` | Completeness | `MNB-10`: General Arrangement Drawing omitted from Vol VI | Vol III | `p. 275, 310, 355` |
| `D073` | `Major` | BOQ / cost | Duplicate BOQ item `RW-302 (Road)` billed twice | Vol V | `p. 952` |
| `D074` | `Major` | BOQ / cost | Duplicate BOQ item `ST-704 (VUP-02)` | Vol V | `p. 970` |
| `D072` | `Advisory` | Advisory | Approval / certification page left unsigned | Vol I `p. 2` | `p. 2` |
| `D100` | `Advisory` | Advisory | Superseded code edition cited (`IRC:37-2012`) | Vol I `p. 11` | `p. 11` |

### 5.4 Reproducing or Rebuilding the NH-48E Corpus (`generator/run_all.py`)

To verify that `Sample_DPR_NH48E_Master.pdf` and `Ground_Truth_Answer_Key_NH48E.xlsx` are 100% deterministic and free of manual post-editing, run [`generator/run_all.py`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/generator/run_all.py):

```powershell
python docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/generator/run_all.py
```

The orchestrator executes `model.py` -> `audit.py` -> `defects.py` -> `v12.py` (Vols I–II) -> `v34.py` (Vols III–IV) -> `v567.py` (Vols V–VII) -> `merge.py` (compiles `Sample_DPR_NH48E_Master.pdf`) -> `build_key.py` (outputs `Ground_Truth_Answer_Key_NH48E.xlsx` and `expected_nh48e_summary.json`).

---

## 6. Track D: Full Regression, Parsing Precision/Recall & NH999 Benchmarks

### 6.1 Full Backend Regression Suite (`pytest` — 47 / 47 Passed)

```powershell
$env:PYTHONPATH = 'backend'
python -m pytest -v backend/tests
```

**Verified Baseline Output:**
- **47 passed, 0 failed** in `45.80 s` (`39` workflow, security, PDF layout, OOXML, crossing, field geofencing, and batch checkpointing tests in `backend/tests/test_workflow.py` + `8` Ollama/Gemini resilience tests in `backend/tests/test_providers.py`, with `13` third-party Docling/SWIG deprecation warnings).
- To inspect live timing and RSS memory for the officer PDF review acceptance scenario:
  ```powershell
  cd backend
  python -m pytest -q -s -k officer_pdf_review_acceptance
  ```
  Verified measurements: initial 2-PDF upload (`0.509 s`, `3` pages, `3` numeric evals), Revision 2 corrected drawing (`0.173 s`, `1` page, `1/5` checks changed), `99.8 MiB` sampled process RSS.

### 6.2 Labelled PDF Extraction & Bounding-Box Evaluation (`evaluate_parsing.py`)

```powershell
cd backend
# Native layout mode (default)
$env:MARG_ENABLE_OCR = '0'
python -m marg.evaluate_parsing ../fixtures/officer-review/labels.json

# With Docling + RapidOCR / Tesseract OCR enabled
$env:MARG_ENABLE_OCR = '1'
python -m marg.evaluate_parsing ../fixtures/officer-review/labels.json
```

![PDF Parsing Precision and Recall Benchmarks](../assets/charts/03_parsing_precision_recall.png)

| Fixture PDF | Pages & Mode | Elapsed Time | Fact Precision / Recall | Region Match (`IoU >= 0.5`) | Unflagged Misses |
|---|---|---|---|---|---|
| `backend/marg/sample_gad.pdf` | 1p (Native) | `0.141 s` | `6/6` (100% / 100%) | — | `0` |
| `fixtures/officer-review/schedule.pdf` | 1p (Native) | `0.251 s` | `2/2` (100% / 100%) | `2/2` | `0` |
| `fixtures/officer-review/drawing.pdf` | 1p (Native) | `0.120 s` | `1/1` (100% / 100%) | `1/1` | `0` |
| `fixtures/officer-review/corrected-drawing.pdf` | 1p (Native) | `0.135 s` | `1/1` (100% / 100%) | `1/1` | `0` |
| `fixtures/officer-review/mixed-report.pdf` | 2p (`OCR=1`) | `2.902 s` (`1.451 s/p`) | `1/2` auto (native page); `3` review items | `1/2` | **`0`** |
| `fixtures/officer-review/scanned-drawing.pdf` | 1p (`OCR=1`) | `21.212 s` (includes weight load) | `0/1` auto (abstained); `3` review items | Flagged for review | **`0`** |

**Key Takeaway for Evaluators:** Across all fixtures, MARG exhibits **100% precision on automatic assignments (`0` wrong-asset assignments)** and **`0` unflagged misses**—any scanned content that cannot be reliably structured automatically is surfaced in the officer review queue rather than silently dropped.

### 6.3 1,614-Page NH999 Throughput & OCR Comparison (`benchmark_nh999_ocr.py`)

To verify native PDF parsing speed and memory bounds on a 1,614-page DPR (`test/Synthetic_DPR_NH999_Master.pdf`, `4,183,151` bytes), run:

```powershell
cd backend
python ../test/benchmark_nh999_ocr.py
```

Verified full-master benchmark results (`docs/audit/11_PERFORMANCE_BENCHMARKS.md`):
- **Full Extract (with Poppler `pdftoppm` visual residual scanning):** `173.446 s` (`0.107 s/page`), `68` batches × `24` pages, **`80.94 MiB`** Python `tracemalloc` peak heap, `27,874` blocks/facts, `3,305` records, `90` assets, `2,897` checks validated in **`0.987 s`**, `16` observations.
- **Native Structure Extract (`MARG_ENABLE_OCR=0`, no Poppler):** `95.2 s` (`0.059 s/page`), `1,691` structured records, `RW-502` rate mismatch (`8,659` vs `9,020` = `-361 INR/cum` across pages `955` & `1147`), and `X04` curve verification (`41` schedule curves vs `41` plan curves = `123` checks: `118` pass, `5` diff).

### 6.4 Shared Infrastructure & Service Diagnostics (`check_services.py`)

When running in `MARG_MODE=shared` against Supabase, Ollama, Gemini, and Poppler:

```powershell
cd backend
python -m marg.check_services
```

Expected read-only verification output (no secrets printed):
- `PostgreSQL: OK (tables and Realtime publication)`
- `Auth: OK (settings reachable)`
- `Storage: OK (private bucket)`
- `Ollama: OK (model installed)` (or `DISABLED` if unset)
- `Gemini: OK (model metadata accessible)` (or `DISABLED` if `MARG_ENABLE_GEMINI != 1`)
- `Poppler: OK`
- `OCR: OK (...)` (or `DISABLED` if `MARG_ENABLE_OCR != 1`)

---

## 7. Local Multi-Service Launch & Security Verification Checklist

### 7.1 Running Backend, Worker & Frontend Locally

Evaluators who wish to run the full stack locally on Windows/Linux/macOS can use either Docker Compose ([`compose.yaml`](file:///d:/MARG.io/compose.yaml)) or direct local terminals:

```powershell
# Terminal 1: FastAPI Backend (local SQLite mode)
cd backend
$env:MARG_MODE = 'local'
uvicorn marg.api:app --host 127.0.0.1 --port 8000

# Terminal 2: Next.js / Vite-style Dev Server or Static Export Preview
cd frontend
npm run dev
# Or production build check (Next.js 16.5.0 Turbopack):
npm run build
```

*(Note: Production frontend build verified in `874 ms`, TypeScript check in `3.5 s`, static export in `174 ms`, `34` chunks totaling `4,750,716` bytes, `0` npm production audit vulnerabilities.)*

### 7.2 Adversarial & Negative Verification Matrix

| Security / Integrity Test | How Evaluator Can Trigger It | Expected Verified Result |
|---|---|---|
| **Premature Observation Resolution** | Attempt `POST /observations/{oid}/decisions` with `action="resolved"` on `B-07` in Revision 1 | `HTTP 409`: `"Resolution requires a passing check in the current revision."` |
| **Concurrent Stale Decision** | Submit two `POST /decisions` requests using `version=1` | First succeeds (`200`, `version -> 2`); second fails `HTTP 409` |
| **CSV Formula Injection** | Upload CSV cell `=CMD("calc")` and export `/exports/facts` | Cell exported safely as `"'=CMD(\"calc\")"` via `csv_safe()` |
| **ZIP Bomb / Path Traversal** | Upload ZIP with `../../etc/passwd` or oversized inflated stream | Quarantined (`safe_zip()` streaming 64 KiB cap enforces `24 MiB` `MAX_BYTES`) |
| **Unsafe SVG Banner XSS** | Upload custom project banner containing `<script>` or `onload=` | Rejected `HTTP 422`: `"Unsafe or invalid SVG banner."`; valid banners served with `CSP: default-src 'none'` |
| **Cross-Tenant Isolation (Shared Mode)** | Query User A's project ID using User B's JWT | API returns `HTTP 404`; direct PostgREST query returns `[]` (RLS) |
| **Append-Only Audit Immutability** | Attempt SQL `UPDATE` or `DELETE` on `marg.audit` | PostgreSQL trigger raises `'Audit events are append-only'` |
| **Technical Rule Safety Gate** | Attempt `POST /rules/{id}/approve` on a `minimum` rule | Rejected `HTTP 409` requiring independent applicability fixture |

### 7.3 Evaluator Rubric Traceability Matrix

| Hackathon Rubric Criterion | Weight | Primary Evaluator Verification Track & Evidence |
|---|---|---|
| **1. Innovation Level** | 30 Marks | Track A (`B-07` proof trace, `B-14` abstention), Track B (`U-04` vector CAD SVG & commercial preview, 3D Corridor, 121-frame diorama) |
| **2. Feasibility** | 30 Marks | Track A (`MARG_MODE=local`), Track B (`MARG_MODE=shared` live Supabase + Field PWA), Track D (`47/47` pytest, `check_services.py`) |
| **3. Scalability & Sustainability** | 20 Marks | Track C (`1,608p` NH-48E corpus), Track D (`1,614p` NH999 `80.94 MiB` heap / `0.987 s` check validation, `0.173 s` Revision 2 recheck) |
| **4. Presentation & Documentation** | 20 Marks | Complete 21-document technical dossier (`pdf_reports/`, `>= 20` pages each, incl. Mobile & QR Capture Guide), 15 workspace modules, JSON/CSV exports, `18` audit reports |


---

## 8. Complete API Verification Cookbook (`curl` & `TestClient` Payloads)

Evaluators who wish to script custom verification probes against either a local FastAPI instance (`http://127.0.0.1:8000`) or a shared deployment can execute the exact API contracts verified in `backend/tests/test_workflow.py` and `docs/audit/05_API_TEST_REPORT.md`.

### 8.1 Authentication & Demo Session Acquisition (`shared` vs. `local`)

In `MARG_MODE=local`, no `Authorization` header is required (`actor()` returns `'local-reviewer'`). In `MARG_MODE=shared`, obtain a short-lived demo JWT via `POST /api/v1/auth/demo-session`:

```bash
# Shared mode: acquire demo JWT (when MARG_ENABLE_DEMO_LOGIN=1)
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/demo-session | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# Verify health and list auto-seeded projects
curl -s http://127.0.0.1:8000/health
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/api/v1/projects
```

### 8.2 Crossing Commercial Simulator Payloads (`POST /crossings/{case_id}/preview`)

MARG's crossing preview endpoint (`backend/marg/api.py#L1073-L1112`) supports **two mutually exclusive simulation modes** protected by optimistic `revision` and `version` checks (`HTTP 409` if stale):

1. **Inline Dimension Simulation (`dimensions` tuple `[length_m, width_m, depth_m]`):**
   ```json
   {
     "revision": 1,
     "version": 2,
     "dimensions": ["20", "6", "1.2"]
   }
   ```
   **Verified Response (`200 OK`, matching `expected_outputs.json`):**
   ```json
   {
     "item": "12.3",
     "rate": "8000",
     "baseline_volume": "120",
     "baseline_cost": "960000",
     "draft_volume": "144.0",
     "draft_cost": "1152000.0",
     "cost_delta": "192000.0",
     "dimensions": ["20", "6", "1.2"]
   }
   ```
2. **Draft Take-Off CSV Simulation (`takeoff_csv` up to 256,000 bytes):**
   Requires unique headers containing `item_id`, `length_m`, `width_m`, `depth_m`, and either `crossing` or `asset_id`, with exactly one row matching the crossing and BOQ item (`12.3`). Returns the exact same commercial delta plus `line` and `digest` (SHA-256 of the uploaded draft CSV).

### 8.3 Field Task Assignment & Geofenced Evidence Payloads

| Operation | Endpoint & Method | Verified Request Fields | Server Validation & Outcome |
|---|---|---|---|
| **Assign Field Task** | `POST /api/v1/projects/{id}/field-tasks` | `title`, `asset`, `assignee`, `observation` (or `crossing`), `latitude`, `longitude`, `radius` (`5..5000`), `accuracy` (`1..1000`), `notes` | Verifies `assignee` is `EDITOR \| {'field'}`; resolves `[lon, lat]` from asset if omitted; writes `marg.marg_locations` PostGIS `geography(Point, 4326)` |
| **Submit Capture** | `POST /api/v1/projects/{id}/field-tasks/{tid}/evidence` | Multipart: `file` (`JPEG`/`PNG`/`WebP` <= 24 MiB), `capture_id` (UUID), `consent=true`, `captured` (tz-aware ISO), `located`, `latitude`, `longitude`, `accuracy`, `notes` | Verifies `PIL.Image.verify()`, rejects future timestamps (`> 300 s`), computes SHA-256 `request_signature` for idempotent retry (`201`) vs conflict (`409`), computes PostGIS `ST_Distance` |
| **Review Photo** | `POST /api/v1/projects/{id}/field-evidence/{pid}/review` | `{"action": "verified" \| "rejected", "reason": "..."}` | `EDITOR` only; updates task state to `verified` or `rejected` (`409` if already reviewed) |

---

## 9. NH-48E 1,608-Page Corpus Architecture & Programmatic Spot-Check

Evaluators auditing Track C (`sample_data_large/`) can verify both the internal architecture of the 7-volume corpus and programmatically inspect its exact page anchors before ingesting individual volumes into MARG.

### 9.1 Generator Pipeline Architecture (`sample_data_large/generator/`)

| Script Module | Role in Reproducible Corpus Build (`seed = 20261206`) |
|---|---|
| `model.py` | Generates the parametric 48.5 km NH-48E highway alignment (`Km 120+000` to `Km 168+500`), terrain segments (`Plain`, `Rolling`, `Hilly`), horizontal curves (`HC-*`), vertical curves (`VIP-*`), bridges/culverts/VUPs (`MJB-*`, `MNB-*`, `ROB-*`, `VUP-*`, `LVUP-*`, `CV-*`), and priced BOQ quantities -> `model.pkl`. |
| `audit.py` | Runs an independent parametric geometry and design-standard audit across `model.pkl` to verify every seeded curve radius, gradient, K-value, clearance, and width discrepancy. |
| `defects.py` | Registers all `103` intentional defects (`D001`–`D103`) across 5 categories and records exact regex locators across Volumes I–VII. |
| `v12.py`, `v34.py`, `v567.py` | Renders the 7 dense engineering PDF volumes (`Vol_I` `70p`, `Vol_II` `200p`, `Vol_III` `166p`, `Vol_IV` `508p`, `Vol_V` `237p`, `Vol_VI` `319p`, `Vol_VII` `108p`) ensuring zero sparse pages (`< 120` body chars = `0`). |
| `merge.py` | Merges Volumes I–VII into `Sample_DPR_NH48E_Master.pdf` (`1,608` pages) and resolves every defect regex to both `pages_local` and `pages_abs`. |
| `build_key.py` | Compiles `Ground_Truth_Answer_Key_NH48E.xlsx` and `expected_nh48e_summary.json`, asserting `0` unmatched locations. |

### 9.2 Quick Evaluator Spot-Check Script (Python + `pypdf`)

Evaluators can verify the page count, zero-sparse-page invariant, and presence of a specific seeded defect (such as `D001` on page `74` and `D073` on page `952`) in under 2 seconds:

```powershell
python -c "
import json
from pypdf import PdfReader
r = PdfReader('docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Sample_DPR_NH48E_Master.pdf')
s = json.load(open('docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/expected_nh48e_summary.json'))
print('Total pages:', len(r.pages), 'Expected:', s['total_pages'], 'Seeded defects:', s['total_seeded_defects'])
print('Page 74 excerpt:', r.pages[73].extract_text()[:240].replace('\n', ' '))
print('Page 952 excerpt:', r.pages[951].extract_text()[:240].replace('\n', ' '))
"
```

---

## 10. Mobile Field PWA, Offline Sync & Geofence Uncertainty Verification

To evaluate MARG's field-to-office governance loop (`frontend/src/field.tsx`, `frontend/src/lib/offline.ts`, and `api.py#L828-L921`), evaluators can execute the following browser verification steps in Chrome/Edge DevTools (`390×844` mobile device emulation):

1. **Task Inspection & Geofence Parameters:** Open `/field` on **Western Bypass Corridor** (`NH 48 · PKG-07`). The pre-seeded task **Inspect bridge approach** targets asset `design:B-07` at `[18.61200, 73.79200]` with `radius = 100 m` and `accuracy = 30 m`.
2. **Offline Capture Queueing:**
   - In Chrome DevTools **Network** tab, toggle throttling to **Offline**. Verify the workspace badge switches to **`Offline`**.
   - Select or capture a test `.png` / `.jpg` image (`<= 24 MiB`), check the mandatory privacy/location consent box, and click **Save to outbox**.
   - Verify the item appears under **Sync outbox** (persisted in browser `IndexedDB`, bounded at `12` photos / `48 MiB` per user).
3. **Automatic Reconnect Replay & Idempotency:**
   - Restore network connectivity to **No throttling**. Verify `FieldWorkspace`'s `online` event listener automatically triggers `sync()`, uploads the queued photo with a deterministic `capture_id` UUID, removes it from IndexedDB upon `201` acknowledgement, and updates **Submitted photos**.
4. **Geofence Classification Formula (`location_status`):**
   Evaluators can verify all four server-side classification outcomes given target distance $d$ (metres), GPS uncertainty $\sigma$ (`accuracy`), geofence radius $R$ (`100 m`), and max allowed uncertainty $\sigma_{\max}$ (`30 m`):
   - **`within`:** $d + \sigma \le R$ (entire uncertainty circle lies inside the geofence).
   - **`outside`:** $d - \sigma > R$ (entire uncertainty circle lies outside the geofence).
   - **`uncertain`:** $|d - R| < \sigma$ (uncertainty circle straddles the geofence perimeter).
   - **`unverified`:** Coordinates missing, $\sigma > \sigma_{\max}$, or $|\text{captured} - \text{located}| > 60\text{ s}$.
5. **Desktop Officer Photo Verification:** Click the submitted photo card as an `owner`/`officer`, select **Verify photo** (or **Request recapture**), enter a review reason (`>= 3` chars), and click **Save review**.

---

## 11. Troubleshooting & Environment Diagnostic Matrix

| Symptom / Observation | Root Cause | Exact Fix / Verification Command |
|---|---|---|
| `ModuleNotFoundError: No module named 'marg'` | Running `pytest` or scripts without `backend` on `PYTHONPATH` | Set `$env:PYTHONPATH = 'backend'` (PowerShell) or `export PYTHONPATH=backend` (bash) |
| `evidence_preview` returns `HTTP 503` | Poppler `pdftoppm` executable not found on host `PATH` | Install Poppler (`poppler-utils`) and confirm `pdftoppm -v` exits `0` |
| `MARG_ENABLE_OCR=1` flags `OCR unavailable` | `tesseract` binary not installed on `PATH` | Install Tesseract OCR or run native layout mode (`MARG_ENABLE_OCR=0`) |
| `analytics` returns `"engine": "python"` instead of `"duckdb"` | Optional `duckdb` package not installed in active venv | `pip install duckdb` (or accept equivalent deterministic Python fallback) |
| Shared mode returns `HTTP 401` on browser reload | Stale Supabase session token | Click **Sign out** or **Continue as Demo Officer (Synthetic Data)** (`AUTH-01` fix) |
| `check_services.py` reports `Ollama: FAIL` | Local Ollama daemon not running on `OLLAMA_URL` | Start Ollama (`ollama serve`) or unset `OLLAMA_EMBED_MODEL` to use PostgreSQL GIN FTS fallback |


---

## 12. Appendix: NH-48E 1,608-Page Defect Matrix & Turnkey Evaluator Verification

### 12.1 Complete NH-48E (`Sample_DPR_NH48E_Master.pdf`) 7-Volume Architecture & Defect Distribution

The rebuilt large-corpus benchmark (`docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/`, `seed = 20261206`) models a complete seven-volume NHAI DPR for the **Four-Laning with Paved Shoulders of Khed – Shirur Section of NH-48E (Km 120+000 to Km 168+500, 48.500 km)** with **zero sparse or one-liner pages** (`0` pages `< 120` body characters across all `1,608` pages) and **`103` deterministically seeded, regex-verified defects (`unmatched = 0`)**:

| Volume & File | Pages | Min / Avg Body Chars | Principal Engineering Contents | Representative Seeded Defects Located |
|---|---|---|---|---|
| **Vol I:** `Vol_I_Main_Report.pdf` | `70` | `237` / `1,111` | Executive summary, salient features, traffic projections (`2026–2049`), pavement & geometric summaries, drainage/safety/EIA/cost/EIRR chapters, 49 km inventory sheets | `D042` (Minor bridge count `15` vs `14`), `D044` (LA area `+6.57 ha`), `D048` (Km `131+000` terrain mismatch), `D099` (Superseded `IRC:37-2012`), `D103` (`NH-48E` vs Vol IV `NH-48F`) |
| **Vol II:** `Vol_II_Design_Report.pdf` | `200` | `198` / `790` | IRC design standards, 42 horizontal curve design sheets, 97 VIP vertical curve design sheets, TCS elements, IRC:37 pavement traffic/crust tables, 120 culvert designs, 41 structure design sheets | `HC-03`/`HC-16`/`HC-30` (radius below minimum), `VIP-005`/`VIP-032` (low `K`), `VIP-006`/`VIP-036`/`VIP-067` (steep gradient), `P3` under-computed MSA, `VUP-03`/`VUP-06`/`LVUP-02` low clearance, `CV-088` omitted |
| **Vol III:** `Vol_III_Technical_Schedules.pdf` | `166` | `288` / `576` | Schedules A–E (site & 53-village LA, structure/culvert/junction/TCS/pavement schedules, 49 km-wise technical schedules, 41 structure data sheets, 120 culvert data sheets, facilities, standards, maintenance) | `MJB-03`/`MNB-02`/`ROB-01` chainage drift, `MJB-01`/`MNB-05` span mismatch, `MNB-07`/`MJB-02` width mismatch, culvert count `118` vs `120`, project end `168+850` vs `168+500`, `P2` DBM `-20 mm` & start `135+500`, `DS` rolling `100 km/h` |
| **Vol IV:** `Vol_IV_Survey_Investigation_Reports.pdf` | `508` | `200` / `943` | 7-day hourly classified traffic counts (`TC-01`–`TC-06`), O-D & axle load surveys, TBM/traverse/`971` cross-sections (`50 m`), `96` subgrade soil lab sheets, `108` borehole logs, hydrology sheets, `40` material sources, IRI/BBD pavement condition, `120` culvert site sheets | `MJB-04`/`MNB-12` borehole depth `6 m` shallower than founding depth, `MJB-02`/`MNB-10` HFL `-0.85 m` mismatch, `MNB-06`/`ROB-02` missing borehole logs, `MNB-04` missing hydrology sheet, `TC-04` Day 7 missing, `BA-17` blank results |
| **Vol V:** `Vol_V_BOQ_and_Cost_Estimate.pdf` | `237` | `283` / `1,262` | Abstract of cost, `1,159` BOQ lines across `CH-1`–`CH-12`, structure BOQ cross-check, 49 km roadwork take-off sheets, culvert/structure measurement sheets, BBS summaries, `49` rate analyses, 53-village LA cost | `LVUP-02`/`PUP-03` missing from BOQ, duplicate items (`RW-302`, `ST-704`, `ST-703`), unit mismatches (`RW-303`, `ST-713`), rate mismatches (`RW-401`, `ST-705`, `RW-502`), take-off mismatches (`RW-202`, `RW-402`, `RW-503`), 8 BOQ arithmetic errors, 3 chapter subtotal errors, utility shifting `'To be furnished'` |
| **Vol VI:** `Vol_VI_Engineering_Drawings.pdf` | `319` | `399` / `885` | 6-page drawing index, key plan, 8 TCS vector drawings, 49 Plan & Profile sheets, 98 cross-section sheets, GADs + pier/bearing details, culvert/junction/drainage/furniture/pavement/retaining wall vector schematics, 52 village land plans | `MNB-10` GAD missing from index, `V-37` land plan missing, `HC-12`/`HC-22`/`HC-33` plan radius `+50 m` mismatch, `VIP-020`/`VIP-052` FRL `+0.45 m` mismatch, `MNB-04`/`MJB-02`/`MNB-13` GAD span mismatch |
| **Vol VII:** `Vol_VII_Env_Social_Utility.pdf` | `108` | `296` / `1,910` | EIA summary, statutory clearance table, 24-station baseline & 12-month post-construction monitoring, `900` tree inventory, `53` village socio-economic profiles, `1,022` LA plots, `720` utility shifting items, `110` R&R structures, `36` public consultations, `48` RSA observations | Forest clearance `'TBD'`, utility shifting cost (`Vol VII` total omitted from `Vol V` abstract) |

### 12.2 Ground-Truth Defect Breakdown (`expected_nh48e_summary.json` & `Ground_Truth_Answer_Key_NH48E.xlsx`)

| Category / Severity Breakdown | Critical | Major | Minor | Advisory | Category Total |
|---|---|---|---|---|---|
| **Cross-document consistency** | `4` | `31` | `4` | `0` | **`39`** |
| **BOQ / cost estimate** | `5` | `20` | `2` | `0` | **`27`** |
| **Technical validation (design vs code)** | `8` | `10` | `1` | `0` | **`19`** |
| **Completeness** | `2` | `8` | `3` | `0` | **`13`** |
| **Advisory / documentation** | `0` | `0` | `1` | `4` | **`5`** |
| **Total Seeded Defects** | **`19`** | **`69`** | **`11`** | **`4`** | **`103`** |

### 12.3 Rebuilding the NH-48E 1,608-Page Corpus Deterministically

Evaluators can regenerate all 7 volumes, the merged `Sample_DPR_NH48E_Master.pdf`, `expected_nh48e_summary.json`, and `Ground_Truth_Answer_Key_NH48E.xlsx` cleanly on any workstation with Python, ReportLab, `pypdf`, `openpyxl`, and Poppler `pdftotext`:

```powershell
python docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/generator/run_all.py
```

The runner executes `model.py` -> `audit.py` -> `defects.py` -> `v12.py` -> `v34.py` -> `v567.py` -> `merge.py` -> `build_key.py` in sequence and asserts `unmatched == 0` across every defect locator regex.
