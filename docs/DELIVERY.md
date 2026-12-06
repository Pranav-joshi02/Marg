# MARG prototype delivery

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Concept note

Highway DPR reviewers need to verify repeated claims across long schedules, drawings, reports and quantity sheets. MARG gives reviewers a repeatable workflow for reconciling source claims, then attaches each discrepancy to source evidence, asset identity and a calculation trace. An officer records the review decision, and a field engineer can submit a location-tagged photo against an assignment for further review.

The prototype uses a React portal and mobile web workflow over one FastAPI backend. Shared deployments use Supabase PostgreSQL, Auth, private Storage and Realtime. MapLibre and deck.gl display imported coordinates. ECharts plots source claims, Cytoscape displays evidence relationships, and Three.js renders an illustrative width schematic. GSAP reveals the overview route, and Motion handles the proof drawer with reduced-motion support. DuckDB summarizes revision results when installed. Source originals stay separate from evidence records, and optional cloud help uses only generic prompts.

The demo uses a synthetic corridor with source-coded differences in span, width and BOQ arithmetic. An officer can verify the evidence, audit a revised submission and inspect field evidence. The evaluation goal is reproducible discrepancy detection on representative, authorized DPRs with measured extraction accuracy, abstention and reviewer agreement.

## Service coverage

| Service | Implemented prototype workflow | Remaining work from the specification |
| --- | --- | --- |
| S01 Intake and registry | Content hashes, source inventory, private originals, bounded nested ZIP, source roles and replacement lineage | Resumable multipart, quotas, malware service and full attachment discovery |
| S02 Layout and OCR | Native text PDF and OOXML paragraph extraction, selective Tesseract OCR fallback (with `LimitReachedError` routing, priority budget, `autocontrast(cutoff=0.2)`, and `tessedit_do_invert=0`), partial diagnostics | Rotated native CAD coordinate normalization, multi-parser agreement, and domain corpus benchmarks |
| S03 Table and BOQ | CSV/TSV, XLSX/XLSM sheets, cell locators, hidden sheets, formulas, merged-range inventory and Decimal line arithmetic | Multi-row and repeated header inference, PDF table extraction, subtotals and unit/currency reconciliation |
| S04 Drawing intelligence | Native DXF text indexing, labelled text claims from PDFs and structured GAD register comparison | Dimension associations, calibrated vector/raster overlays, title block inference and CAD conversions |
| S05 Normalization and identity | Unit and chainage normalization, asset ID and reference-system matching, generic fields and provenance | Synonym mapping editor, entity candidate queue, chainage equations and corrections |
| S06 Evidence graph and GIS | GeoJSON corridor, MapLibre/deck.gl assets, chainage register, proof relationships and PostGIS field targets | GIS imports beyond GeoJSON, calibrated alignment projections, geometry QA and graph-scale indexing |
| S07 Clause knowledge | Registered title/edition/locator/excerpt, PostgreSQL full-text search, optional Ollama/pgvector search, generic Gemini help | Authorized standards corpus, editions and amendments, effective dates and hybrid rank fusion |
| S08 Rule compiler | Typed comparison/product drafts, explicit approval and technical rule gating | Expert fixture suites, applicability and exception modelling, rule supersession and independent approval |
| S09 Validation | Schedule–GAD/report checks, BOQ line arithmetic, manifest coverage, abstention, PostgreSQL/SQLite state and DuckDB result counts | Full nine-family catalogue, approved technical checks, interval checks and semantic review |
| S10 Observations | Reproducible traces, raw and normalized values, source links, proposals and separate officer severity overrides | Formal severity policy, calibrated confidence and unsupported-candidate review |
| S11 Revision impact | Revision snapshots, retained proofs, source replacements, changed-check fingerprint and manual closure | Incremental dependency recomputation, extraction cache across revisions and fact/page diff |
| S12 Review and reporting | Role scope, project creation, officer decisions, transactional audit records, JSON and CSV exports | Full review lifecycle, organizational access workflows, appraisal PDF and retention policy |
| S13 Mobile field | Installable shell, task assignments, GPS consent, camera/file capture, IndexedDB outbox, retry deduplication, officer photo review | Real device acceptance, background sync, thumbnails, resumable uploads and recapture history |
| S14 Operations | Health, analytical outcome counts, shared ingestion jobs with bounded retries, GitHub CI and Render configuration | Representative benchmark, workload budgets, alerting, recovery and live cloud verification |

The prototype uses transactional project snapshots in PostgreSQL/SQLite, with separate shared SQL tables for audit, jobs, Realtime events, memberships, geo targets and clause search. The relational schemas proposed in the 14 specifications are still an expansion path. Unrecognized or unsupported inputs remain visible in inventory.

## Evaluation record

| Scenario | Synthetic input and expected result |
| --- | --- |
| T05 and T07 | Schedule 30 m and GAD 25 m for B-07 produce a 5 m observation with two source locators and a versioned internal rule. |
| T06 | B-14 has no comparable GAD claim and returns insufficient evidence. Technical minimum stays gated when draft activation is attempted. |
| T08 and T12 | Replacing GAD with 30 m causes a passing recheck, preserves the prior trace and requires officer closure. Stale decision versions fail. |
| T01–T03 | Unsafe ZIP paths are quarantined, unsupported files remain registered, source cells retain their locations, and generic fields remain searchable. |
| T10 | Repeating a capture ID with the same payload returns the original record. A changed payload conflicts. The uncertainty band produces within, outside, uncertain or unverified. |
| T13 | The filtered review export includes the revision, selected observations, preserved histories and applicable result rows. |

The bundled evaluation is synthetic. No empirical accuracy, full document compatibility, mobile browser walkthrough, load benchmark, official compliance or cloud deployment has been established by these tests.
