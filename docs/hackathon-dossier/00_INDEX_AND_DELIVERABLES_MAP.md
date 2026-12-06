# MARG — NHAI Innovation Hackathon 8.0 Master Dossier Index & Deliverables Map

> **Project:** **MARG** (*Multi-source Audit & Road Governance*)  
> **Track:** NHAI Innovation Hackathon 8.0 — Automated AI-Enabled Review & Validation of National Highway Detailed Project Reports (DPRs)  
> **Live Presentation Deployment:** [https://marg.24070579.workers.dev/](https://marg.24070579.workers.dev/)  
> **Master Compilation:** [`MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/pdf_reports/MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

![MARG System Architecture Overview](assets/diagrams/arch_01_system_overview.png)

---

## 1. Executive Concept Note & Architectural Thesis

National Highway Detailed Project Reports (DPRs) span thousands of pages across executive reports, horizontal and vertical alignment design sheets, structure schedules, General Arrangement Drawings (GADs), CAD files, Bills of Quantities (BOQs), detailed unit-rate analyses, geotechnical logs, and corridor GIS alignments. Reviewing these submissions manually across consultant revisions leads to variable observation quality, arithmetic and unit discrepancies discovered late in appraisal, and cross-volume contradictions that escape sample-based checking.

Conventional generative AI tools—generic Large Language Model (LLM) chatbots and Retrieval-Augmented Generation (RAG) summarizers—are fundamentally ill-suited for statutory highway engineering appraisal. Probabilistic text generation introduces binary floating-point and arithmetic hallucination, frequently treats missing drawings or omitted schedule entries as clean passes rather than explicit unknowns, and emits narrative assertions lacking physical cell coordinates, PDF bounding boxes, or non-repudiable revision lineage.

**MARG (Multi-source Audit & Road Governance)** introduces a **deterministic, proof-carrying corridor audit workspace**. Instead of summarizing documents into opaque chat prose, MARG parses multi-format DPR artifacts into normalized SI `Decimal` facts, isolates asset identities by `(chainage_system, asset_id)`, evaluates reproducible engineering and commercial consistency rules, explicitly abstains (`Insufficient Evidence`) whenever counterpart evidence is missing or unverified, and links every finding to exact source locators, on-demand Poppler PDF previews, 2D/3D corridor twins, and a geofenced mobile Field PWA—while keeping human NHAI officers firmly in command of final adjudication.

### 1.1 Core Engineering Guarantees

1. **Proof-Carrying Findings (`validation.py`):** Every failing check (`outcome == "fail"`) generates a structured observation in `state: "machine_proposed"` embedding exact `inputs[]` (`source`, `source_name`, `locator`, `raw`, `value`, `unit`, `bbox`), a deterministic calculation `trace` (e.g., `|30 − 25| = 5 m. Tolerance 0.10 m.`), governing `rule` / `rule_version`, and SHA-256 `fingerprint`.
2. **Zero Silent Drops & Explicit Abstention:** Missing counterpart drawings (`B-14`), unevaluated Excel `<f>` formulas, ambiguous single-comma numbers (`"3,50"`), unspecified chainage reference systems (`"unspecified"`), and raster-only scans trigger `outcome: "insufficient_evidence"` or `review_required: True` rather than speculative passes.
3. **Human-in-the-Loop Governance & Immutable Audit:** Officers adjudicate findings through a seven-state lifecycle protected by optimistic `version` locking, a server-enforced `can_resolve` passing-recheck gate (`HTTP 409`), separate non-destructive `severity_override` fields, and an append-only PostgreSQL `marg.audit` trigger (`audit_append_only`).
4. **CPU-First Economics & Zero Paid LLM Lock-In:** Core extraction, `Decimal` validation, vector CAD dimension detection (`dimensions.py`), Poppler previews, and DuckDB analytics run 100% locally on CPU (`1,614`-page NH999 extracted in `173.446 s`, `80.94 MiB` peak heap; `2,897` checks validated in `0.987 s`). Optional Ollama 768-d embeddings and Gemini generic formatting help degrade gracefully without breaking core audits.

![MARG Dual-Runtime Architecture](assets/diagrams/arch_04_feasibility_dual_runtime.png)

---

## 2. Official NHAI Hackathon 8.0 Deliverables Compliance Atlas

The table below maps every mandatory deliverable specified in the NHAI Innovation Hackathon 8.0 Public Notice directly to its verified repository artifacts and live deployment endpoints:

| Official Deliverable | Primary Repository Artifacts | Compiled / Hosted Artifact | Verification Anchor |
|---|---|---|---|
| **1. Concept Note** | This Master Index + [`docs/DELIVERY.md`](file:///d:/MARG.io/docs/DELIVERY.md) + Criteria `01`–`04` Reports | [`00_INDEX_AND_DELIVERABLES_MAP.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/pdf_reports/00_INDEX_AND_DELIVERABLES_MAP.pdf) | Maps NHAI scope `(i)`–`(v)` & characteristics 1–4 |
| **2. Working Prototype / PoC** | [`backend/marg/`](file:///d:/MARG.io/backend/marg) + [`frontend/src/`](file:///d:/MARG.io/frontend/src) + [`compose.yaml`](file:///d:/MARG.io/compose.yaml) | [https://marg.24070579.workers.dev/](https://marg.24070579.workers.dev/) | Live 1-click Demo Officer portal + local SQLite/Docker |
| **3. Sample Discrepancy Outputs w/ Evidence** | [`06_evaluator_testing_kit/sample_data/`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data) + [`expected_outputs.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/expected_outputs.json) + [`fixtures/sample-review-r1.json`](file:///d:/MARG.io/fixtures/sample-review-r1.json) + [`sample_data_large/`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large) | [`Sample_DPR_NH48E_Master.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Sample_DPR_NH48E_Master.pdf) (`1,608p`, `103` defects) + [`Ground_Truth_Answer_Key_NH48E.xlsx`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/Ground_Truth_Answer_Key_NH48E.xlsx) | [`run_evaluator_smoke_test.py`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py) (`PASS`) |
| **4. Technical Documentation (Markdown & PDF)** | 21 Dossier Markdowns (`00`–`07`, incl. Mobile & QR Field Guide) + [`MARG_PRD.md`](file:///d:/MARG.io/MARG_PRD.md) + [`MARG_Complete_Service_Specifications.md`](file:///d:/MARG.io/MARG_Complete_Service_Specifications.md) + [`docs/audit/`](file:///d:/MARG.io/docs/audit) (`18` reports) | [`MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf`](file:///d:/MARG.io/docs/hackathon-dossier/pdf_reports/MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf) (`21` individual PDFs in `pdf_reports/`) | Built reproducibly via [`build_dossier_pdfs.py`](file:///d:/MARG.io/docs/hackathon-dossier/tools/build_dossier_pdfs.py) |
| **5. Source Code** | [`backend/marg/`](file:///d:/MARG.io/backend/marg) (`17` modules) + [`backend/tests/`](file:///d:/MARG.io/backend/tests) (`47` tests) + [`frontend/src/`](file:///d:/MARG.io/frontend/src) (`22` TSX/TS files) + [`supabase/migrations/`](file:///d:/MARG.io/supabase/migrations) | Git repository (`d:/MARG.io`) | `pytest` `47/47` passed; `next build` `0` errors |

---

## 3. Evaluation Criteria Dossier Map (`01`–`04`)

Each of the four NHAI Hackathon 8.0 criteria is documented by a pair of complementary engineering volumes—a **Project Report** (design rationale, architectural trade-offs, quantitative outcomes, and boundary analysis) and **Functioning Documentation** (exact module APIs, algorithms, schemas, and data flows)—compiled to A4 PDFs under [`docs/hackathon-dossier/pdf_reports/`](file:///d:/MARG.io/docs/hackathon-dossier/pdf_reports).

| Criterion & Weight | Project Report | Functioning Documentation | Core Verified Capabilities & Open Engineering Scope |
|---|---|---|---|
| **1. Innovation Level** (`30` Marks) | [`01_innovation_level/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/01_innovation_level/PROJECT_REPORT.md) | [`01_innovation_level/FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/01_innovation_level/FUNCTIONING_DOCUMENTATION.md) | **Verified Capabilities:** Proof-carrying traces, `Decimal` isolation, explicit `insufficient_evidence` abstention, `(chainage_system, asset_id)` isolation, vector SVG GAD witness-line dimension extraction (`dimensions.py`), crossing commercial delta preview (`crossings.py`), SHA-256 revision fingerprinting, 3D Corridor Twin, 121-frame diorama. **Open Scope:** CAD limited to horizontal vector PDFs + DXF text (no DWG/DGN); `minimum` technical rules gated (`409`); ready for authorized IRC/MoRTH corpus ingestion. |
| **2. Feasibility** (`30` Marks) | [`02_feasibility/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/02_feasibility/PROJECT_REPORT.md) | [`02_feasibility/FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/02_feasibility/FUNCTIONING_DOCUMENTATION.md) | **Verified Capabilities:** Dual SQLite/Supabase runtime, live Auth + RLS + Storage + PostGIS + pgvector + Realtime + leased worker verified (`test_shared_live.py`), `47/47` pytest passing, `1,614`-page NH999 benchmark, full desktop (`1440×900`) & mobile (`390×844`) Chromium audit, 7 security/UX fixes resolved. **Open Scope:** Scan-only table auto-recall is `0%` (routed to officer queue); physical handset HTTPS camera/GPS test & independent historical NHAI DPR calibration pending. |
| **3. Scalability & Sustainability** (`20` Marks) | [`03_scalability_and_sustainability/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/03_scalability_and_sustainability/PROJECT_REPORT.md) | [`03_scalability_and_sustainability/FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/03_scalability_and_sustainability/FUNCTIONING_DOCUMENTATION.md) | **Verified Capabilities:** `24`-page checkpointed batching (`68` batches, `80.94 MiB` heap peak on `1,614` pages), `0.173 s` Revision 2 recheck (`check_results` reuse), leased `worker.py` with `SKIP LOCKED` & 45-min lease renewal, CPU-first zero-LLM dependency, DuckDB analytics. **Open Scope:** Full project JSON snapshot writes in `marg.workspaces.state` (mitigated via `page_batches.py`); per-request `/auth/v1/user` verification; Ollama requires reachable local/private node. |
| **4. Presentation & Documentation** (`20` Marks) | [`04_presentation_and_documentation/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/04_presentation_and_documentation/PROJECT_REPORT.md) | [`04_presentation_and_documentation/FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/04_presentation_and_documentation/FUNCTIONING_DOCUMENTATION.md) | **Verified Capabilities:** 15-module React/Next.js 16.5 governance console, 121-frame WebP diorama with `reduced-motion` support, mobile `390×844` clean header (`25.34 px` gap), MapLibre/deck.gl + Cytoscape + ECharts + Three.js, PRD + `14` service specs + `18` audit reports + 21-doc PDF dossier (`>= 20` pages each). **Open Scope:** Optional physical handset capture video & live public HTTPS Playwright walkthrough recording. |

![Innovation Proof Pipeline](assets/diagrams/arch_02_innovation_proof_pipeline.png)

---

## 4. NHAI Problem Statement Functionality Atlas (`i`–`v`)

The NHAI Hackathon 8.0 Public Notice defines **five core DPR appraisal functionalities (`i`–`v`)**. Each is mapped below to its dedicated dossier reports, primary implementation modules, and verified engineering test coverage:

| Problem Statement Area | Project Report & Functioning Docs | Primary Implementation Modules | Verified Engineering Capabilities |
|---|---|---|---|
| **(i) Automated Information Extraction** | [`i_automated_information_extraction/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/i_automated_information_extraction/PROJECT_REPORT.md) / [`FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/i_automated_information_extraction/FUNCTIONING_DOCUMENTATION.md) | `extraction.py` (`564L`), `pdf_layout.py` (`134L`), `dimensions.py` (`69L`), `workbook.py` (`46L`), `cost_register.py` (`84L`), `curve_register.py` (`49L`), `page_batches.py` (`94L`) | Magic-byte MIME sniffing, `safe_zip()` streaming bomb guard, native PDF visitor boxes, continuation headers, `32×32` Poppler residual boxing, selective `2200 px` mixed-page OCR (`_tesseract_tsv`), OOXML `<f>` formula & hidden-sheet flagging, vector witness-line dimensions, DXF text indexing, `24`-page gzipped batching |
| **(ii) Technical Validation** | [`ii_technical_validation/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/ii_technical_validation/PROJECT_REPORT.md) / [`FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/ii_technical_validation/FUNCTIONING_DOCUMENTATION.md) | `curve_register.py` (`49L`), `validation.py` (`521L`), `api.py` (`clauses`, `rules`), `providers.py` (`62L`), `visual/section.tsx` | Horizontal curve schedule & plan parser (`HC-*`), restricted rule DSL (`compare`, `product`, gated `minimum`), hybrid `pgvector` (`vector(768)`) + PostgreSQL `tsvector` GIN clause retrieval, Gemini formatting hints with 429 retry & 300s cache, Three.js cross-section schematic |
| **(iii) Technical Schedule Validation** | [`iii_technical_schedule_validation/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/iii_technical_schedule_validation/PROJECT_REPORT.md) / [`FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/iii_technical_schedule_validation/FUNCTIONING_DOCUMENTATION.md) | `validation.py` (`facts_and_assets`, `evaluate`, `curve_plan_checks`), `crossings.py` (`205L`), `visual/corridor3d.tsx`, `crossings.tsx` | `(chainage_system, asset_id)` identity graph, schedule-vs-drawing (`SPAN`, `WIDTH`) and schedule-vs-report checks, `B-14` missing-drawing abstention, `X04` curve plan-vs-schedule reconciliation, `U-04` crossing appraisal dossiers with `EvidenceIndex` & commercial preview, 3D Corridor Digital Twin |
| **(iv) Completeness & Consistency Checks** | [`iv_completeness_and_consistency_checks/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/iv_completeness_and_consistency_checks/PROJECT_REPORT.md) / [`FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/iv_completeness_and_consistency_checks/FUNCTIONING_DOCUMENTATION.md) | `validation.py` (`COVERAGE`, `boq_coverage`, `embedded_cost_checks`, `revision`), `cost_register.py` (`84L`) | Manifest role coverage (`COVERAGE`), `B01` BOQ arithmetic (`E-02` `15,000 INR`), Indian `2,2,3` digit grouping (`1,25,000`), `B02` BOQ-vs-rate-analysis (`RW-502` `-361 INR/cum`), `B03`/`B04` component extensions & direct-cost subtotals with exponent-derived display-rounding tolerances, `source_lineages()` replacement tracking |
| **(v) Automated Review Observations** | [`v_automated_review_observations/PROJECT_REPORT.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/v_automated_review_observations/PROJECT_REPORT.md) / [`FUNCTIONING_DOCUMENTATION.md`](file:///d:/MARG.io/docs/hackathon-dossier/05_dpr_functionalities/v_automated_review_observations/FUNCTIONING_DOCUMENTATION.md) | `validation.py` (`revision`, `revision_checks`), `api.py` (`observations`, `decisions`, `preview`, `exports`), `review.tsx`, `field.tsx` | Evidence-bound `machine_proposed` observation emission, 7-state officer adjudication, optimistic `version` locking, `can_resolve` passing-recheck `409` gate, separate `severity_override`, on-demand Poppler PNG (`scale=1400`) with `#e55517` bbox, `audit_append_only` DB trigger, `csv_safe()` exports & filtered JSON packs |

### 4.1 Engineering Rule Catalogue Coverage (`docs/engineering-rule-catalogue.csv`)

[`docs/engineering-rule-catalogue.csv`](file:///d:/MARG.io/docs/engineering-rule-catalogue.csv) defines **41 engineering rule families** across six highway appraisal domains. MARG's architecture implements deterministic core operators for the verified families below while documenting the remaining domain-corpus rules as explicit Phase-2 extensions:

| Rule Family | Prefix & Count | Catalogue Rules | Prototype Implementation Status |
|---|---|---|---|
| **Cost & BOQ** | `B01`–`B10` (10) | Line amount, BOQ vs rate analysis, component extension, direct cost, overhead/profit, chapter subtotal, roll-up, measurement vs billed, duplicate line, unpriced scope | **`B01`–`B04` implemented & benchmarked** (`validation.py`, `cost_register.py`, `RW-502` & `E-02`); `B05`–`B10` specified in `S03`/`S09`; `B08`–`B09` seeded in NH-48E corpus |
| **Geometry** | `G01`–`G07` (7) | Horizontal curve radius, superelevation limit, req vs provided superelevation, transition length, grade by terrain, vertical K/SSD, curve station sequence | `curve_register.py` extracts all 12 curve fields (`TS`, `SC`, `CS`, `ST`, `R`, `Ls`, `e`, `Lc`); `minimum` rules intentionally `409`-gated until official IRC corpus (`S07`/`S08`); all 7 seeded in NH-48E |
| **Structures** | `S01`–`S04` (4) | Vertical clearance, deck/carriageway width, span arrangement reconciliation, hydraulic opening/freeboard | `SPAN` (`S03`) & `WIDTH` (`S02`) active and verified across schedules, GADs, and reports; `S01`/`S04` seeded in NH-48E (`VUP-03`, `MNB-08`) |
| **Cross-Document Consistency** | `X01`–`X10` (10) | Asset presence, chainage agreement, drawing vs schedule dimensions, curve schedule vs plan (`X04`), structure type, major quantities, totals, limits, repeated surveys, committed crossings (`X10`) | **`X01` (abstention), `X03` (`SPAN`/`WIDTH`), `X04` (curve schedule vs plan, 123 checks on NH999), and `X10` (`crossings.py` U-04/U-09/U-11)** implemented & verified |
| **Completeness** | `C01`–`C06` (6) | Deliverables/schedules (`COVERAGE`), survey/borehole coverage, referenced attachments, asset docs, env/utility/land evidence, required fields/units | **`C01` (`COVERAGE`) & `C06` (`numeric_check` / `normalize` schema)** implemented; `C02`–`C05` seeded in NH-48E (`D059`–`D061`) |
| **Documentation & Advisory** | `A01`–`A04` (4) | Revision/issue metadata, broken cross-references, draft placeholders, missing/conflicting endorsements | `printed_revision` & `document_revision` metadata tracked in `cost_register.py` & `curve_register.py`; `A01`–`A04` seeded in NH-48E (`D072`, `D100`, `D101`) |

---

## 5. Complete Service Specification Traceability (`S01`–`S14`)

MARG's codebase realizes all **14 services (`S01`–`S14`)** defined in [`MARG_Complete_Service_Specifications.md`](file:///d:/MARG.io/MARG_Complete_Service_Specifications.md) and [`docs/DELIVERY.md`](file:///d:/MARG.io/docs/DELIVERY.md):

| Service | Specification Title | Backend Modules | Database / Storage | Frontend Modules |
|---|---|---|---|---|
| **S01** | Intake & Registry | `api.py` (`upload`, `commit_upload`), `extraction.py` (`identify`, `safe_zip`, `infer_role`), `worker.py` | `marg.workspaces`, `marg.ingestion_jobs`, `marg-private` bucket (`24 MiB`) | `Documents` (`review.tsx`), `DprParsingLoader` |
| **S02** | Layout & OCR | `extraction.py` (`extract_pdf`, `ocr`, `_tesseract_tsv`), `pdf_layout.py`, `page_batches.py` | `checkpoints/` cache, `{pid}/extraction/*.gz` | `Evidence`, `RegionDetails` (`review.tsx`) |
| **S03** | Table & BOQ | `extraction.py`, `workbook.py`, `cost_register.py`, `validation.py` (`boq_coverage`, `embedded_cost_checks`) | `workspaces.state` JSON snapshot | `Cost` (`modules.tsx`), `Facts` (`review.tsx`) |
| **S04** | Drawing Intelligence | `dimensions.py`, `extraction.py` (`.dxf`), `crossings.py` | `workspaces.state`, `pdftoppm` on-demand previews | `Crossings` (`crossings.tsx`), `Evidence` (`review.tsx`) |
| **S05** | Normalization & Identity | `validation.py` (`ALIAS`, `normalize`, `source_facts`, `facts_and_assets`), `crossings.py` | `workspaces.state` | `Facts`, `Crossings`, `Geometry` |
| **S06** | Evidence Graph & GIS | `extraction.py` (`geo_features`), `validation.py`, `repository.py` (`distance`) | `workspaces.state`, PostGIS `marg.marg_locations` | `Overview`, `Corridor`, `Model3D`, `visual/*` |
| **S07** | Clause Knowledge | `api.py` (`add_clause`, `clauses`, `help_text`), `providers.py`, `repository.py` (`index_clause`, `clauses`) | `marg.marg_clause_index` (`fts` GIN + `vector(768)`) | `Rules` (`modules.tsx`) |
| **S08** | Rule Compiler | `api.py` (`Rule`, `create_rule`, `approve_rule`), `validation.py` (`DEMO_RULES`) | `workspaces.state` | `Rules` (`modules.tsx`) |
| **S09** | Validation Engine | `validation.py` (`evaluate`, `numeric_check`, `curve_plan_checks`), `cost_register.py`, `curve_register.py` | `workspaces.state`, DuckDB in `/analytics` | `Geometry`, `Cost`, `Overview` |
| **S10** | Observations & Proof | `validation.py`, `api.py` (`observation_page`, `observation_detail`, `passing_recheck`, `evidence_preview`) | `workspaces.state` (`observations`, `check_results`) | `Observations`, `ProofPage` (`review.tsx`) |
| **S11** | Revision Impact | `validation.py` (`revision`, `revision_checks`, `source_lineages`, `boq_key`, `migrate_observation_keys`), `crossings.py` | `workspaces.state` (`revisions`, `check_results`) | `Revisions` (`modules.tsx`), `Crossings` |
| **S12** | Review & Reporting | `api.py` (`actor`, `authorize`, `decision`, `export`, `csv_safe`, `events`), `repository.py` | `workspaces`, `marg.audit` (`audit_append_only`), `public.marg_members`, `public.marg_events` | `ProjectList`, `ProjectShell`, `Reports`, `Admin` |
| **S13** | Mobile Field Capture | `api.py` (`assign`, `location_status`, `capture`, `photo_image`, `photo_review`), `repository.py` | `marg.marg_locations` (PostGIS), `marg-private`, `public.marg_events` | `FieldWorkspace` (`field.tsx`), `offline.ts`, `sw.js` |
| **S14** | Operations & Evaluation | `check_services.py`, `evaluate_parsing.py`, `worker.py`, `api.py` (`health`, `analytics`, `ingestion_job`) | `marg.ingestion_jobs` (`FOR UPDATE SKIP LOCKED`) | `Admin` (`modules.tsx`) |

### 5.1 Database & Frontend Architecture Blueprints

| Database ERD, RLS & Append-Only Audit Security | Frontend Next.js 16.5 SPA & 3D Corridor Twin |
| :---: | :---: |
| ![Database ERD & Security](assets/diagrams/arch_06_database_erd_security.png) | ![Frontend SPA & 3D Twin](assets/diagrams/arch_07_frontend_spa_3d_twin.png) |

---

## 6. Complete Repository & Codebase Inventory Atlas

### 6.1 Backend Python Modules (`backend/marg/` — 17 Modules)

| File | Lines | Primary Responsibility |
|---|---|---|
| [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py) | 1,112 | FastAPI REST gateway (`/api/v1/*`), JWT auth, RBAC, upload staging, Poppler preview, decision concurrency, crossing appraisal, field geofencing, DuckDB analytics, CSV/JSON exports |
| [`backend/marg/extraction.py`](file:///d:/MARG.io/backend/marg/extraction.py) | 564 | Universal file identification, `safe_zip()` bomb defense, CSV/TSV/XLSX/DOCX/PPTX/JSON/GeoJSON/KML/DXF/PDF/image extraction, selective OCR crop routing |
| [`backend/marg/validation.py`](file:///d:/MARG.io/backend/marg/validation.py) | 521 | `ALIAS`, SI & Indian grouping `normalize()`, `facts_and_assets()`, `evaluate()`, `embedded_cost_checks()` (`B01`–`B04`), `curve_plan_checks()` (`X04`), `revision()` & SHA-256 fingerprinting |
| [`backend/marg/repository.py`](file:///d:/MARG.io/backend/marg/repository.py) | 205 | Dual PostgreSQL/SQLite persistence, `change()` row-locking transaction manager, `audit` inserts, PostGIS `ST_Distance`, hybrid pgvector/FTS clause search, `ingestion_jobs` leasing, storage I/O |
| [`backend/marg/crossings.py`](file:///d:/MARG.io/backend/marg/crossings.py) | 205 | `EvidenceIndex`, crossing dossier state (`requested`/`conditional`/`approved`/`rejected`), `suggestions()` fuzzy matching, rectangular concrete `quantities()` & `draft_impact()` |
| [`backend/marg/pdf_layout.py`](file:///d:/MARG.io/backend/marg/pdf_layout.py) | 134 | Bounded `pdftoppm` `previews()`, `inspect_layout()` visitor text/XObject bounding boxes, `residuals()` `32×32` ink occupancy clustering, `table_rows()` continuation matching |
| [`backend/marg/check_services.py`](file:///d:/MARG.io/backend/marg/check_services.py) | 97 | Concurrent diagnostic probe across PostgreSQL/Realtime, Auth, Storage, Ollama, Gemini, Poppler, and Tesseract |
| [`backend/marg/page_batches.py`](file:///d:/MARG.io/backend/marg/page_batches.py) | 94 | 24-page checkpointed extraction caching, overflow bisection, gzipped object offloading, UUIDv5 block re-keying |
| [`backend/marg/cost_register.py`](file:///d:/MARG.io/backend/marg/cost_register.py) | 84 | Native PDF priced BOQ, rate analysis, and rate component table parser with `MONEY` regex and document revision binding |
| [`backend/marg/evaluate_parsing.py`](file:///d:/MARG.io/backend/marg/evaluate_parsing.py) | 72 | Precision, recall, wrong-asset, and `IoU >= 0.5` region evaluation harness against labelled ground truth |
| [`backend/marg/dimensions.py`](file:///d:/MARG.io/backend/marg/dimensions.py) | 69 | Vector PDF stroke parser (`m`, `l`, `S`) identifying horizontal dimension strings bounded by perpendicular witness lines |
| [`backend/marg/worker.py`](file:///d:/MARG.io/backend/marg/worker.py) | 63 | Standalone shared-mode worker polling `claim_ingestion()` with 60s lease-renewal heartbeat thread (`45 min` lease) |
| [`backend/marg/providers.py`](file:///d:/MARG.io/backend/marg/providers.py) | 62 | Ollama 768-dim embedding client & Gemini generic hint client (exponential 429/503 retries, envelope validation, 300s cache) |
| [`backend/marg/demo.py`](file:///d:/MARG.io/backend/marg/demo.py) | 53 | Synthetic **Western Bypass Corridor (`NH 48 · PKG-07`)** fixture seeder (`B-07`, `B-08`, `C-12`, `B-14`, `E-01`–`E-03`, `U-04`/`U-09`/`U-11`) |
| [`backend/marg/curve_register.py`](file:///d:/MARG.io/backend/marg/curve_register.py) | 49 | Horizontal curve schedule (`12` columns) and plan annotation (`PLAN` regex) parser with printed revision binding |
| [`backend/marg/workbook.py`](file:///d:/MARG.io/backend/marg/workbook.py) | 46 | `defusedxml` OOXML parser extracting visible/hidden sheets, shared strings, cached values, and raw `<f>` formulas without macro execution |
| [`backend/marg/config.py`](file:///d:/MARG.io/backend/marg/config.py) | 20 | Environment configuration (`MARG_MODE`, `MARG_DATA_DIR`, `MARG_ORIGINS` normalization, `MAX_BYTES = 24 MiB`) |

### 6.2 Frontend SPA, Visualizers & PWA Modules (`frontend/src/` — 22 Modules)

| Category | Files | Key Capabilities |
|---|---|---|
| **Shell & Routing** | `app.tsx`, `types.ts`, `landing.tsx`, `about-working.tsx`, `marketing-chrome.tsx` | React Router 7 workspace across 15 routes, Supabase Auth + 1-click demo login, `MotionConfig reducedMotion="user"`, 121-frame WebP landing diorama (`frame_0001.webp`–`frame_0121.webp`) |
| **Core Appraisal Views** | `overview.tsx`, `review.tsx`, `modules.tsx`, `crossings.tsx` | Executive KPI dashboard (`Overview`, `RouteCanvas`), `Documents` (`DprParsingLoader`), `Facts`, `Evidence` (`RegionDetails`), `Observations` (`ProofPage`), `Corridor`, `Model3D`, `Geometry`, `Cost`, `Revisions`, `Rules`, `Reports`, `Admin`, `Crossings` |
| **Interactive Visualizers** | `visual/corridor3d.tsx`, `visual/corridor3d-data.ts`, `visual/map.tsx`, `visual/chart.tsx`, `visual/graph.tsx`, `visual/section.tsx` | Three.js `0.181` 3D Corridor Twin (`ISO`/`TOP`/`LEFT`/`FRONT`, fly-through, distance/area measurement), MapLibre `5.15` + deck.gl `9.2`, ECharts `5`, Cytoscape `3.33` evidence graph, Three.js section width schematic |
| **Field PWA & Utilities** | `field.tsx`, `lib/offline.ts`, `lib/api.ts`, `lib/utils.ts`, `components/dpr-parsing-loader.tsx`, `components/project-banner.tsx`, `components/ui/button.tsx` | `IndexedDB` capture outbox (`12` photos / `48 MiB`), `navigator.geolocation`, automatic online replay, service worker (`public/sw.js`), banner artwork presets |

### 6.3 Database Migration, Fixtures, Benchmarks & Audit Reports

- **PostgreSQL / Supabase Migration ([`supabase/migrations/202612020001_marg.sql`](file:///d:/MARG.io/supabase/migrations/202612020001_marg.sql)):** Extensions `postgis 3.3.7` & `vector 0.8.2`; 7 RLS-protected tables (`marg.workspaces`, `marg.audit` with `audit_append_only` trigger, `marg.ingestion_jobs`, `public.marg_members`, `public.marg_events` Realtime, `marg.marg_locations` GiST, `marg.marg_clause_index` GIN + `vector(768)`); private Storage bucket `marg-private` (`25,165,824` bytes / `24 MiB`).
- **Verification Fixtures & Stress Tests:** [`fixtures/sample-review-r1.json`](file:///d:/MARG.io/fixtures/sample-review-r1.json), [`fixtures/officer-review/`](file:///d:/MARG.io/fixtures/officer-review) (`labels.json` + 5 PDFs), [`test/Synthetic_DPR_NH999_Master.pdf`](file:///d:/MARG.io/test/Synthetic_DPR_NH999_Master.pdf) (`1,614` pages), [`test/benchmark_nh999_ocr.py`](file:///d:/MARG.io/test/benchmark_nh999_ocr.py), and [`docs/audit/`](file:///d:/MARG.io/docs/audit) (`00_EXECUTIVE_SUMMARY.md` through `17_OFFICER_ACCEPTANCE_UPDATE.md`, plus `.jsonl` and `regression.log`).

---

## 7. Quantitative Benchmark & Testing Evidence Compendium

All numerical claims across the MARG dossier derive exclusively from executed tests and logged benchmarks recorded in [`docs/audit/`](file:///d:/MARG.io/docs/audit):

| Benchmark / Suite | Scope & Conditions | Measured Verified Metrics |
|---|---|---|
| **`pytest` Backend Suite** | `backend/tests/test_workflow.py` (`39`) + `test_providers.py` (`8`) | **47 / 47 passed** in `45.80 s` (`13` Docling/SWIG deprecation warnings) |
| **Live Shared Infrastructure** | `test_shared_live.py` & `check_services.py` (`MARG_MODE=shared`) | **ALL PASSED**: `PostGIS 3.3.7`, `pgvector 0.8.2`, `rowsecurity = true` on all 7 tables, `audit_append_only`, `marg-private`, Realtime, leased worker, Ollama, Gemini, Poppler, `Docling 2.156.0` + `RapidOCR 3.10.0`, `DuckDB 1.4.3` |
| **1,614-Page NH999 (Full)** | `Synthetic_DPR_NH999_Master.pdf` (`4,183,151 B`) w/ `pdftoppm` residuals | Extract **`173.446 s`** (`0.107 s/page`), `68` batches × `24` pages, **`80.94 MiB`** `tracemalloc` peak heap, `27,874` blocks, `3,305` records, `90` assets, `2,897` checks validated in **`0.987 s`**, `16` observations |
| **1,614-Page NH999 (Native)** | `MARG_ENABLE_OCR=0`, no Poppler | **`95.2 s`** (`0.059 s/page`), `1,691` structured records, `RW-502` (`8,659` vs `9,020` = `-361 INR/cum`), `X04` (`41` curves, `123` checks: `118` pass, `5` diff) |
| **1,608-Page NH-48E Corpus** | `Sample_DPR_NH48E_Master.pdf` (`seed=20261206`, 7 volumes) | **`1,608` pages**, `0` sparse pages (`< 120` chars), **`103` seeded defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory) |
| **PDF Parsing (`evaluate_parsing.py`)** | `fixtures/officer-review/labels.json` & `sample_gad.pdf` | `sample_gad.pdf` `6/6` (`0.141 s`); `schedule.pdf` `2/2` (`0.251 s`); `drawing.pdf` `1/1` (`0.120 s`); `corrected-drawing.pdf` `1/1` (`0.135 s`); `mixed-report.pdf` `1/2` auto + `3` review (`2.902 s`); `scanned-drawing.pdf` `0/1` auto + `3` review (`21.212 s`); **`0` unflagged misses** |
| **Officer PDF Acceptance** | `test_officer_pdf_review_acceptance` | Initial 2 uploads `0.509 s` (`3` pages); corrected drawing **`0.173 s`** (`1/5` checks changed); `99.8 MiB` RSS; `5/5` native span matches; `5/7` regions `IoU >= 0.5` |
| **Frontend Production Build** | Next.js `16.5.0` Turbopack (`npm run build`) | Compiled in **`874 ms`**, TypeScript **`3.5 s`**, static export **`174 ms`**, `34` chunks (`4,750,716` B), `0` npm audit prod vulnerabilities, mobile `390×844` header gap `25.34 px` |

| NH999 1,614-Page Throughput & Memory | Parsing Precision, Recall & Coverage | Discrepancy & Cost Impact Summary |
| :---: | :---: | :---: |
| ![NH999 Pipeline Throughput](assets/charts/02_nh999_pipeline_throughput.png) | ![Parsing Precision & Recall](assets/charts/03_parsing_precision_recall.png) | ![Discrepancy and Cost Impact](assets/charts/04_discrepancy_and_cost_impact.png) |

---

## 8. Evaluator Quick-Start & Verification Roadmap

Evaluators can verify MARG end-to-end using the dedicated verification kit in [`docs/hackathon-dossier/06_evaluator_testing_kit/`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit):

```powershell
# 1. Turnkey 10-second offline verification against sample_data/
python docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py

# 2. Full 47-test automated backend regression suite
$env:PYTHONPATH = 'backend'; python -m pytest -v backend/tests

# 3. Labelled PDF parsing precision/recall evaluation
cd backend; python -m marg.evaluate_parsing ../fixtures/officer-review/labels.json
```

For full step-by-step instructions—including the 5-minute live walkthrough of `https://marg.24070579.workers.dev/`, the 1,608-page 7-volume NH-48E spot-check matrix (`Sample_DPR_NH48E_Master.pdf`, `Ground_Truth_Answer_Key_NH48E.xlsx`, `generator/run_all.py`), and `benchmark_nh999_ocr.py`—consult **[`06_evaluator_testing_kit/EVALUATOR_TESTING_GUIDE.md`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/EVALUATOR_TESTING_GUIDE.md)**.

---

## 9. Complete Live System Visual Gallery (`01`–`11`)

The following verified screenshots from live Chromium desktop (`1440×900`) and mobile (`390×844`) sessions document every core view of MARG's governance console:

| 01 · 121-Frame Highway Diorama (`/`) | 02 · Overview KPI Dashboard (`/overview`) |
| :---: | :---: |
| ![01 Landing Diorama](assets/screenshots/01-landing-diorama-scroll.png) | ![02 Overview Dashboard](assets/screenshots/02-overview-dashboard.png) |

| 03 · B-07 Proof Drawer & Poppler Highlight (`/observations`) | 04 · U-04 Crossing Vector Detail & Preview (`/crossings`) |
| :---: | :---: |
| ![03 B-07 Proof Dialog](assets/screenshots/03-b07-proof-dialog-pdf.png) | ![04 U-04 Crossings](assets/screenshots/04-crossings-u04.png) |

| 05 · 3D Corridor Digital Twin (`/model`) | 06 · Cost & BOQ Arithmetic Audit (`/cost`) |
| :---: | :---: |
| ![05 3D Corridor Twin](assets/screenshots/05-3d-corridor-b07.png) | ![06 Cost BOQ Audit](assets/screenshots/06-cost-boq-audit.png) |

| 07 · Geometry Alignment Scatter (`/geometry`) | 08 · Mobile Field Capture PWA (`390×844`) |
| :---: | :---: |
| ![07 Geometry Scatter](assets/screenshots/07-geometry-scatter.png) | ![08 Mobile Field PWA](assets/screenshots/08-field-mobile.png) |

| 09 · Corridor GIS Map & Evidence Graph (`/corridor`) | 10 · Revision Lineage History (`/revisions`) |
| :---: | :---: |
| ![09 Corridor Map & Graph](assets/screenshots/09-corridor-map-graph.png) | ![10 Revisions Lineage](assets/screenshots/10-revisions-lineage.png) |

| 11 · Source Evidence Inspector & Regions (`/evidence`) | |
| :---: | :---: |
| ![11 Evidence Inspector](assets/screenshots/11-evidence-inspector.png) | |


---

## 10. Complete REST API Surface & Role-Based Security Map (`backend/marg/api.py`)

Every backend capability exposed to the React SPA, Field PWA, and automated test harnesses traverses `/api/v1/*` in [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py) with uniform `X-Request-ID`, `Cache-Control: private, no-store`, and `X-Content-Type-Options: nosniff` headers:

| Domain | Method & Route | Allowed Roles | Verified HTTP Codes | Functional Role |
|---|---|---|---|---|
| **System & Auth** | `GET /health`, `GET /openapi.json`, `POST /api/v1/auth/demo-session` | Public (`demo-session` gated by `MARG_ENABLE_DEMO_LOGIN`) | `200`, `400`, `403`, `503` | Database connectivity probe, OpenAPI schema, isolated Demo Officer JWT issuance |
| **Projects & Banners** | `GET /api/v1/projects`, `POST /api/v1/projects`, `GET /api/v1/projects/{id}`, `POST\|GET /api/v1/projects/{id}/banner` | `Actor` (`READ` / `EDITOR` on banner write) | `200`, `201`, `401`, `404`, `413`, `415`, `422` | Auto-seeds `Western Bypass Corridor`, project portfolio, summary/field projections, XSS-sanitized SVG/PNG/JPEG banners (`CSP: default-src 'none'`) |
| **Membership** | `POST /api/v1/projects/{id}/members` | `owner` | `200`, `403`, `409` | Assigns `officer`, `uploader`, `expert`, `field`, `committee`, or `auditor`; syncs `public.marg_members` |
| **Sources & Jobs** | `POST /api/v1/projects/{id}/uploads`, `GET /api/v1/projects/{id}/jobs/{jid}`, `GET /api/v1/projects/{id}/sources/{sid}/original`, `GET /batches/{first}` | `EDITOR \| {'uploader'}` (upload); `READ` (download) | `200`, `201`, `202`, `403`, `404`, `409`, `413`, `422` | Sync extraction (`local`) or async `ingestion_jobs` queue (`shared`), `supersedes` replacement, gzipped 24-page batch download |
| **Evidence & Previews** | `GET /api/v1/projects/{id}/facts`, `GET /sources/{sid}/evidence`, `GET /evidence/{bid}/preview`, `POST /evidence/{bid}/review` | `READ` (inspect/preview); `EDITOR` (review) | `200`, `404`, `409`, `422`, `503` | Paginated facts explorer, unresolved regions, Poppler `scale=1400` PNG with `#e55517` bbox, officer transcription -> `revision()` |
| **Validation & Revisions** | `POST /api/v1/projects/{id}/validation-runs`, `GET /api/v1/projects/{id}/revisions/{num}` | `EDITOR` (run); `READ` (view) | `200`, `404` | Deterministic re-evaluation with `result_set` reuse and historical check reconstruction |
| **Observations & Decisions** | `GET /api/v1/projects/{id}/observations`, `GET /observations/{oid}`, `POST /observations/{oid}/decisions` | `READ` (view); `EDITOR` (decide) | `200`, `403`, `404`, `409`, `422` | Filtered observation queue, `can_resolve` flag, optimistic `version` lock, `passing_recheck` `409` gate |
| **Standards & Rules** | `POST\|GET /api/v1/projects/{id}/clauses`, `POST /rules`, `POST /rules/{rid}/approve`, `GET /api/v1/help/{topic}` | `owner \| expert` (write); `READ` (query) | `200`, `201`, `409`, `422`, `503` | Hybrid `pgvector` + GIN FTS clause search, draft rule DSL, `409` gate on `minimum` rules, cached Gemini formatting help |
| **Crossings (X10)** | `GET /crossings`, `GET /crossing-candidates`, `POST /crossings`, `POST /crossings/{cid}/review`, `POST /crossings/{cid}/preview` | `READ` (view/preview); `EDITOR` (edit) | `200`, `201`, `403`, `409`, `422` | Consultation-to-BOQ appraisal dossiers, vector GAD dimension binding, non-publishing commercial impact simulator |
| **Field & Geofencing** | `POST /field-tasks`, `POST /field-tasks/{tid}/evidence`, `GET /field-evidence/{pid}/image`, `POST /field-evidence/{pid}/review` | `EDITOR` (assign/review); assignee (capture) | `200`, `201`, `403`, `409`, `413`, `415`, `422` | PostGIS `ST_Distance` geofencing, `capture_id` idempotency, private `marg-private` photo storage, officer verification |
| **Audit & Exports** | `GET /api/v1/projects/{id}/events`, `GET /api/v1/projects/{id}/analytics`, `GET /api/v1/projects/{id}/exports/{kind}` | `EDITOR \| auditor` (`events`); `READ` (`analytics`/`exports`) | `200`, `403` | Append-only `marg.audit` history (`LIMIT 250`), DuckDB outcome counts, `review-r{N}.json` & `csv_safe()` `facts-r{N}.csv` |

---

## 11. Engineering Audit Compendium & Bug Remediation Register (`docs/audit/`)

To ensure full transparency for NHAI technical evaluators, all internal verification logs, performance measurements, security checks, and resolved defects are preserved under [`docs/audit/`](file:///d:/MARG.io/docs/audit):

### 11.1 Audit Report Directory (`18` Reports + Raw Logs)

| Audit Artifact | Scope & Key Verified Findings |
|---|---|
| [`00_EXECUTIVE_SUMMARY.md`](file:///d:/MARG.io/docs/audit/00_EXECUTIVE_SUMMARY.md) | Overall **CONDITIONAL GO** verdict (Staging / Local Jury Demo Ready; physical handset & public HTTPS smoke noted); summarizes `47/47` pytest & `1,614p` NH999 benchmark |
| [`01_ARCHITECTURE_AUDIT.md`](file:///d:/MARG.io/docs/audit/01_ARCHITECTURE_AUDIT.md) | Maps `S01`–`S14` across Python, PostgreSQL, AI providers, and Next.js SPA; notes snapshot JSON trade-off and synchronous `/auth/v1/user` latency |
| [`02_SERVICE_HEALTH_REPORT.md`](file:///d:/MARG.io/docs/audit/02_SERVICE_HEALTH_REPORT.md) & [`03_REQUIREMENT_TRACEABILITY.md`](file:///d:/MARG.io/docs/audit/03_REQUIREMENT_TRACEABILITY.md) | Live health results for Supabase, Ollama, Gemini, Poppler, Docling/RapidOCR, DuckDB, and full requirement traceability to `MARG_PRD.md` |
| [`04_DATABASE_AUDIT.md`](file:///d:/MARG.io/docs/audit/04_DATABASE_AUDIT.md) & [`10_SECURITY_AUDIT.md`](file:///d:/MARG.io/docs/audit/10_SECURITY_AUDIT.md) | Confirms `rowsecurity = true` on all 7 tables, `anon` 0 grants, `audit_append_only` trigger, `marg-private` bucket, `safe_zip()`, `csv_safe()`, `0` npm audit prod vulnerabilities |
| [`05_API_TEST_REPORT.md`](file:///d:/MARG.io/docs/audit/05_API_TEST_REPORT.md) & [`06_AI_INTEGRATION_AUDIT.md`](file:///d:/MARG.io/docs/audit/06_AI_INTEGRATION_AUDIT.md) | Documents all verified HTTP status codes across 35+ routes and Ollama/Gemini malformed-payload & `429` retry verification |
| [`07_FRONTEND_UI_AUDIT.md`](file:///d:/MARG.io/docs/audit/07_FRONTEND_UI_AUDIT.md), [`08_ANIMATION_AUDIT.md`](file:///d:/MARG.io/docs/audit/08_ANIMATION_AUDIT.md) & [`09_MOBILE_PWA_AUDIT.md`](file:///d:/MARG.io/docs/audit/09_MOBILE_PWA_AUDIT.md) | Browser E2E verification across 15 workspace modules, 121-frame WebP scroll sequence (`44` frames loaded on desktop sweep), and `390×844` mobile PWA |
| [`11_PERFORMANCE_BENCHMARKS.md`](file:///d:/MARG.io/docs/audit/11_PERFORMANCE_BENCHMARKS.md) & [`17_OFFICER_ACCEPTANCE_UPDATE.md`](file:///d:/MARG.io/docs/audit/17_OFFICER_ACCEPTANCE_UPDATE.md) | `1,614p` NH999 timings, `evaluate_parsing.py` (`officer-review-native.jsonl`, `officer-review-ocr.jsonl`, `parsing-results.jsonl`), and Turbopack `874 ms` build |
| [`12_BUG_AND_FIX_REGISTER.md`](file:///d:/MARG.io/docs/audit/12_BUG_AND_FIX_REGISTER.md) & [`15_REGRESSION_TEST_REPORT.md`](file:///d:/MARG.io/docs/audit/15_REGRESSION_TEST_REPORT.md) | Tracks 12 resolved/verified audit items (`AI-01`, `SEC-01`, `VAL-01`, `AI-02`, `UI-01`, `DATA-01`, `SEED-01`, `AUTH-01`, `GIS-01`, `UX-01`, `ENV-01`, `QA-01`) and `47/47` regression pass |
| [`13_DEPLOYMENT_READINESS.md`](file:///d:/MARG.io/docs/audit/13_DEPLOYMENT_READINESS.md), [`14_HACKATHON_EVALUATION.md`](file:///d:/MARG.io/docs/audit/14_HACKATHON_EVALUATION.md) & [`16_FINAL_GO_NO_GO_REPORT.md`](file:///d:/MARG.io/docs/audit/16_FINAL_GO_NO_GO_REPORT.md) | Render + Cloudflare Workers Static Assets deployment config, capability & readiness summary, and qualification sign-off |

### 11.2 Critical Defect Remediation Summary (`12_BUG_AND_FIX_REGISTER.md`)

| Issue ID | Severity | Root Cause Fixed | Verification Proof |
|---|---|---|---|
| `SEC-01` | `P1` | `safe_zip()` trusted ZIP header `item.file_size` before reading | Replaced with 64 KiB streaming read tracking `remaining` against `24 MiB` `MAX_BYTES` (`pytest` pass) |
| `VAL-01` | `P1` | Indian `2,2,3` lakhs/crores comma grouping (`1,25,000`) failed normalization | Added unambiguous Indian grouping regex while preserving `"3,50"` ambiguity guard (`pytest` pass) |
| `AI-02` | `P1` | `format_hint` lacked 429/503 retries & envelope checks; `clauses()` skipped FTS fallback | Added 3-attempt exponential backoff, 300s cache, and hybrid `pgvector` + FTS fallback (`8/8` `test_providers.py` pass) |
| `UI-01` | `P1` | Mobile `390×844` nav pill overlapped `"MARG"` brand mark by `22.38 px` | Compacted mobile brand/pill offsets -> verified `25.34 px` clean gap in Chromium |
| `DATA-01` | `P1` | 3D Corridor used fallback dimensions, rendered non-spatial BOQ pins, and re-rendered 30fps idle | Displays `Not recorded` when absent, filters BOQ from 3D alignment, diffs screen coords (`0` idle re-renders) |
| `AUTH-01` & `SEED-01` | `P1`/`P2` | Stale JWTs trapped users; new shared users started with empty portfolio | Added auto `signOut()` on `401`, `POST /auth/demo-session`, per-user `uuid5` `seed_demo()`, and PostGIS task sync |

---

## 12. Dossier Asset Catalogue & PDF Compilation Pipeline

All 21 Markdown documents in `docs/hackathon-dossier/` (including [`07_mobile_field_capture_guide/MOBILE_FIELD_CAPTURE_GUIDE.md`](file:///d:/MARG.io/docs/hackathon-dossier/07_mobile_field_capture_guide/MOBILE_FIELD_CAPTURE_GUIDE.md)) are compiled into publication-grade A4 PDFs (and merged with hierarchical PDF bookmarks into `MARG_NHAI_Hackathon_8_0_Complete_Dossier.pdf`) using [`docs/hackathon-dossier/tools/build_dossier_pdfs.py`](file:///d:/MARG.io/docs/hackathon-dossier/tools/build_dossier_pdfs.py), referencing **33 verified visual assets** under `assets/`:

- **Architecture Diagrams & QR Cards (`assets/diagrams/` — 15 PNGs):** `arch_01_system_overview.png` through `arch_13_mobile_field_pwa_qr.png` (generated via [`tools/generate_diagrams.py`](file:///d:/MARG.io/docs/hackathon-dossier/tools/generate_diagrams.py)), plus ISO/IEC 18004 ECC-M verified QR PNGs `qr_field_workspaces.png` (`/field`) and `qr_projects_portfolio.png` (`/projects`) via [`tools/generate_qr.py`](file:///d:/MARG.io/docs/hackathon-dossier/tools/generate_qr.py) (alongside in-app workspace-specific QR generation in [`frontend/src/lib/qr.ts`](file:///d:/MARG.io/frontend/src/lib/qr.ts)).
- **Benchmark Charts (`assets/charts/` — 3 PNGs):** `02_nh999_pipeline_throughput.png`, `03_parsing_precision_recall.png`, `04_discrepancy_and_cost_impact.png`.
- **Live Browser & Mobile Screenshots (`assets/screenshots/` — 15 PNGs):** `01-landing-diorama-scroll.png` through `15-field-desktop.png`.
- **PDF Quality Gate:** `build_dossier_pdfs.py` enforces a strict minimum page threshold (`>= 20` A4 pages per document unless `--allow-short` is passed) so every criterion and functionality report delivers full engineering depth.


---

## 13. Complete Backend & Frontend Module Architecture Atlas

To assist NHAI technical evaluators inspecting the source code directly, the following tables map every production Python and TypeScript module in the repository to its exact role, primary exported symbols, and architectural layer.

### 13.1 Backend Package (`backend/marg/` — 18 Modules)

| Module Path | LOC / Size | Primary Symbols & Entrypoints | Architectural Responsibility |
|---|---|---|---|
| [`backend/marg/__init__.py`](file:///d:/MARG.io/backend/marg/__init__.py) | `39 B` | Package docstring | Marks `marg` Python package root. |
| [`backend/marg/config.py`](file:///d:/MARG.io/backend/marg/config.py) | `850 B` | `ROOT`, `MODE`, `DATABASE`, `SUPABASE`, `ANON_KEY`, `SERVICE_KEY`, `BUCKET`, `ORIGINS`, `MAX_BYTES` | Loads `.env` and validates `local` vs `shared` runtime invariants (`24 MiB` `MAX_BYTES`). |
| [`backend/marg/repository.py`](file:///d:/MARG.io/backend/marg/repository.py) | `10,936 B` | `Repository`, `put_blob`, `get_blob`, `now`, `uid` | Dual SQLite/PostgreSQL transactional persistence (`BEGIN IMMEDIATE` / `FOR UPDATE`), PostGIS distance, hybrid `pgvector`+FTS clause query, and leased job queue. |
| [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py) | `56,808 B` | `app`, `actor`, `authorize`, `commit_upload`, `passing_recheck`, `location_status`, `csv_safe`, 35+ routes | FastAPI REST v1 surface, RBAC enforcement, security headers, optimistic concurrency, Poppler previews, DuckDB analytics, and exports. |
| [`backend/marg/worker.py`](file:///d:/MARG.io/backend/marg/worker.py) | `2,047 B` | `process`, `main` | Standalone shared-mode background worker claiming `marg.ingestion_jobs` with `FOR UPDATE SKIP LOCKED` and 60s lease heartbeats. |
| [`backend/marg/extraction.py`](file:///d:/MARG.io/backend/marg/extraction.py) | `33,063 B` | `identify`, `safe_zip`, `geo_features`, `extract_pdf`, `extract`, `ocr`, `OcrUnavailable` | Magic-byte dispatch across PDF, XLSX/XLSM, CSV/TSV, DOCX/PPTX, DXF, GeoJSON/KML/GPX, images, and bounded nested ZIPs. |
| [`backend/marg/pdf_layout.py`](file:///d:/MARG.io/backend/marg/pdf_layout.py) | `5,534 B` | `previews`, `inspect_layout`, `residuals`, `table_rows` | `pypdf` CTM text/XObject bbox capture, continued-table header tracking, and Poppler 32×32 ink-residual clustering. |
| [`backend/marg/page_batches.py`](file:///d:/MARG.io/backend/marg/page_batches.py) | `5,000 B` | `extract_batches` | 24-page checkpointed PDF batching, recursive bisection on `40,000`-block overflow, content-addressed `.json.gz` caching, and `uuid5` re-keying. |
| [`backend/marg/dimensions.py`](file:///d:/MARG.io/backend/marg/dimensions.py) | `2,944 B` | `page_content` | Raw PDF vector path (`m`/`l`/`S`) witness-line & horizontal span geometric pairing (`25 m`) + SVG context capture. |
| [`backend/marg/cost_register.py`](file:///d:/MARG.io/backend/marg/cost_register.py) | `4,576 B` | `LABELS`, `MONEY`, `cost_records` | Parses native PDF BOQ tables, rate-analysis headers, and 5-column rate components with Western and Indian `2,2,3` currency validation. |
| [`backend/marg/curve_register.py`](file:///d:/MARG.io/backend/marg/curve_register.py) | `2,534 B` | `COLUMNS`, `PLAN`, `curve_records` | Extracts 12-column horizontal curve schedules (`R`, `Ls`, `e`, `PI`, `TS/SC/CS/ST`) and drawing plan annotations with `Rev` stamps. |
| [`backend/marg/workbook.py`](file:///d:/MARG.io/backend/marg/workbook.py) | `2,220 B` | `read_workbook`, `sheet_rows` | `defusedxml` OOXML workbook traversal ignoring external rels while preserving `<v>` cached values and `<f>` formula expressions. |
| [`backend/marg/validation.py`](file:///d:/MARG.io/backend/marg/validation.py) | `30,597 B` | `normalize`, `source_facts`, `facts_and_assets`, `evaluate`, `embedded_cost_checks`, `curve_plan_checks`, `revision` | Exact `Decimal` normalization, chainage-system isolation, tri-state rule evaluation (`COVERAGE`, `B01`–`B04`, `X04`, `SPAN`/`WIDTH`/`BOQ`), and SHA-256 revision deduplication. |
| [`backend/marg/crossings.py`](file:///d:/MARG.io/backend/marg/crossings.py) | `12,555 B` | `SLOTS`, `EvidenceIndex`, `edit`, `quantities`, `describe`, `draft_impact`, `suggestions` | 10-slot crossing evidence dossier, candidate schedule discovery, repeated-passage detection, and non-publishing `L × W × D` commercial delta simulator. |
| [`backend/marg/providers.py`](file:///d:/MARG.io/backend/marg/providers.py) | `2,922 B` | `embed`, `format_hint` | Decoupled Ollama `768`-d embeddings (for standard clauses only) and opt-in Gemini static help (`429`/`503` backoff + `300 s` cache). |
| [`backend/marg/check_services.py`](file:///d:/MARG.io/backend/marg/check_services.py) | `3,418 B` | `database`, `auth`, `storage`, `ollama`, `gemini`, `renderer`, `ocr`, `probe` | Concurrent startup/diagnostics probe certifying live PostgreSQL, Auth, Storage, Poppler, Tesseract, Ollama, and Gemini reachability. |
| [`backend/marg/evaluate_parsing.py`](file:///d:/MARG.io/backend/marg/evaluate_parsing.py) | `3,455 B` | `overlap`, `measure`, `main` | CLI parser scorer computing assignment precision, automatic recall, `IoU >= 0.5` region hits, and unflagged misses against labelled fixtures. |
| [`backend/marg/demo.py`](file:///d:/MARG.io/backend/marg/demo.py) | `3,469 B` | `SOURCES`, `seed_crossings` | Deterministic synthetic `Western Bypass Corridor` (`NH 48 · PKG-07`) demo seeder across 9 sources and 3 crossings (`U-04`, `U-09`, `U-11`). |

### 13.2 Frontend Application (`frontend/src/` — Core & Visual Modules)

| Module Path | Size | Primary Components & Responsibilities |
|---|---|---|
| [`frontend/src/app.tsx`](file:///d:/MARG.io/frontend/src/app.tsx) | `20,397 B` | `App`, `ConsoleRoutes`, `ProjectShell`, `ProjectList`, `Login`; 15-view router, 30s polling + Supabase Realtime `marg_events`, RBAC `field` lock, banner pre-validation. |
| [`frontend/src/overview.tsx`](file:///d:/MARG.io/frontend/src/overview.tsx) | `14,257 B` | `Overview`, `RouteCanvas`; 4 KPI cards, GeoJSON / linear chainage canvas (`GSAP` transitions), coverage checklist, and manual validation trigger. |
| [`frontend/src/review.tsx`](file:///d:/MARG.io/frontend/src/review.tsx) | `30,315 B` | `Documents`, `Facts`, `Evidence`, `RegionDetails`, `Observations`, `ProofPage`; XHR upload + `DprParsingLoader`, `#e55517` Poppler crops, optimistic decision drawer. |
| [`frontend/src/modules.tsx`](file:///d:/MARG.io/frontend/src/modules.tsx) | `23,013 B` | `Corridor`, `Model3D`, `Geometry`, `Cost`, `Rules`, `Revisions`, `Reports`, `Admin`; lazy-loads Three.js, MapLibre, ECharts, and Cytoscape bundles. |
| [`frontend/src/crossings.tsx`](file:///d:/MARG.io/frontend/src/crossings.tsx) | `20,760 B` | `Crossings`, `Drawing`, `Picker`, `ReviewForm`, `Impact`; vector witness-line SVG renderer, 10-slot dossier editor, and `L × W × D` / CSV previewer. |
| [`frontend/src/field.tsx`](file:///d:/MARG.io/frontend/src/field.tsx) | `14,771 B` | `FieldWorkspace`, `ImagePreview`; offline IndexedDB outbox (`24 MiB`/photo, `12` photos/`48 MiB` user cap), high-accuracy GPS capture, and officer photo verification. |
| [`frontend/src/landing.tsx`](file:///d:/MARG.io/frontend/src/landing.tsx) | `28,131 B` | `LandingPage`; 121-frame WebP `<canvas>` scroll diorama (`1 - exp(-13 * dt)` damping, stride `[16, 8, 4, 2, 1]` + `±8` priority window). |
| [`frontend/src/about-working.tsx`](file:///d:/MARG.io/frontend/src/about-working.tsx) | `46,078 B` | `AboutPage`, `WorkingPage`; interactive 6-stage pipeline explorer, Bridge `B-07` SVG traceability diagram, and guarantee cards `G1`–`G5`. |
| [`frontend/src/visual/corridor3d.tsx`](file:///d:/MARG.io/frontend/src/visual/corridor3d.tsx) & [`corridor3d-data.ts`](file:///d:/MARG.io/frontend/src/visual/corridor3d-data.ts) | `49,047 B` | `Corridor3D`, `buildCorridorSceneData`; equirectangular WGS84 projection, `72×56` terrain mesh, `CatmullRomCurve3` ribbons, raycast distance/area tools, zero-idle-render diffing. |
| [`frontend/src/visual/map.tsx`](file:///d:/MARG.io/frontend/src/visual/map.tsx), [`chart.tsx`](file:///d:/MARG.io/frontend/src/visual/chart.tsx), [`graph.tsx`](file:///d:/MARG.io/frontend/src/visual/graph.tsx), [`section.tsx`](file:///d:/MARG.io/frontend/src/visual/section.tsx) | `10,850 B` | `MapView` (MapLibre + deck.gl), `Chart` (ECharts scatter), `EvidenceGraph` (Cytoscape lineage), `SectionScene` (Three.js deck width schematic). |
| [`frontend/src/lib/api.ts`](file:///d:/MARG.io/frontend/src/lib/api.ts) & [`lib/offline.ts`](file:///d:/MARG.io/frontend/src/lib/offline.ts) | `8,807 B` | Bearer JWT transport, localhost `:5173 -> :8000` fallback, `ApiError`, and IndexedDB `marg-field` v2 (`captures` & `tasks` object stores). |

---

## 14. Multi-Volume Benchmark Ledger: `NH-999` (1,614p) & `NH-48E` (1,608p)

Both large-corpus stress benchmarks confirm MARG's operational readiness across full seven-volume NHAI DPR submissions:

| Benchmark Metric | `Synthetic_DPR_NH999_Master.pdf` (Frozen Stress Baseline) | `Sample_DPR_NH48E_Master.pdf` (Rebuilt Evaluator 7-Volume Kit) |
|---|---|---|
| **Corridor & Scope** | `NH-999` (`Devgarh - Sundarpur`, Km `120+000` to `168+500`) | `NH-48E` (`Khed - Shirur`, Km `120+000` to `168+500`, `seed=20261206`) |
| **Total Master Pages** | `1,614` pages (`4,183,151` bytes) | `1,608` pages (`4,234,107` bytes; `0` pages `< 120` body chars) |
| **Volume Breakdown** | `Vol I`–`Vol VII` merged (`24`-page `68` batches) | `I: 70p · II: 200p · III: 166p · IV: 508p · V: 237p · VI: 319p · VII: 108p` |
| **Extraction & Validation** | `173.446 s` (`0.107 s/p` w/ Poppler) · `95.2 s` (`0.059 s/p` native) · `0.987 s` validate | `103` seeded defects (`19` Critical, `69` Major, `11` Minor, `4` Advisory; `0` unmatched) |
| **Peak Heap Memory** | `80.94 MiB` (`tracemalloc` across all `68` batches) | Deterministic regeneration via `sample_data_large/generator/run_all.py` |
| **Cross-Document Checks Verified** | `RW-502` (`-361 INR/cum`, pp. `955` vs `1147`); `41` curves (`123` checks: `118` pass, `5` diff) | Complete Excel & JSON answer keys (`Ground_Truth_Answer_Key_NH48E.xlsx`, `expected_nh48e_summary.json`) |
