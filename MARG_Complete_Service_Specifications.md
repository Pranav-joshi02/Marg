# MARG | Complete service specifications

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

- 00 | Shared architecture and integration contract

- S01 | Intake and document registry

- S02 | Layout, OCR and adaptive extraction

- S03 | Table, schedule and BOQ intelligence

- S04 | Engineering drawing and GAD intelligence

- S05 | Canonical facts, normalization and identity resolution

- S06 | Highway Evidence Graph and GIS intelligence

- S07 | Standards and clause knowledge base

- S08 | Rule compiler and expert-controlled registry

- S09 | Engineering validation and cross-document consistency

- S10 | Proof-carrying observations and support verification

- S11 | Revision intelligence and impact propagation

- S12 | Governance review, user access and reporting

- S13 | Mobile field inspection, geolocation and evidence capture

- S14 | Evaluation, performance, operations and deployment

---

# 00 | Shared architecture and integration contract

**MARG — Multi-source Audit and Road Governance**  
Implementation specification v1.1 · 2 December 2026 · Proposed P0/P1 + mobile.  
Basis: MARG_PRD.md v1.0, sections 01–20; NHAI Hackathon 8.0 notice pp. 1–3. This pack expands the PRD into implementable design contracts; it is not a claim of implemented functionality or verified sample compatibility.

## 1. System topology and ownership

```mermaid
flowchart TD
    U[Web portal / mobile PWA] --> API[FastAPI modular application]
    API --> DB[(PostgreSQL + PostGIS)]
    API --> FS[(Private immutable object store)]
    API --> Q[Persisted jobs / outbox]
    Q --> W[Bounded CPU / optional GPU workers]
    W --> S1[S01 intake]
    S1 --> S2[S02 layout OCR]
    S1 --> S3[S03 table BOQ]
    S1 --> S4[S04 drawings]
    S2 --> S5[S05 normalization]
    S3 --> S5
    S4 --> S5
    S5 --> S6[S06 evidence graph GIS]
    S7[S07 clauses] --> S8[S08 rule compiler]
    S6 --> S9[S09 validation]
    S8 --> S9
    S9 --> S10[S10 proof gate]
    S10 --> S12[S12 officer review]
    S11[S11 revision impact] --> Q
    S13[S13 mobile field] --> S6
    S13 --> S12
    S14[S14 evaluation operations] -. monitors .-> W
    DB --> A[Revision-pinned Parquet / DuckDB read model]
    A --> API
```

Use a modular monolith, not fourteen network services. Service names denote bounded contexts, their data ownership and test boundaries. Python packages `marg/services/s01_intake` through `s14_ops` expose typed interfaces; `marg/contracts`, `marg/db`, `marg/security`, `marg/jobs` are shared. Frontend `apps/web/src/features/s01...s14`; mobile `/field` PWA shares typed API client and design tokens. Alembic migrations version the database; Pydantic models version request/event schemas; OpenAPI generates TypeScript types. No browser connects to database. SQLite is only a single-user alternative; shared mobile uses the server. Worker jobs write staging results then atomically publish complete or explicitly partial runs. DuckDB snapshots are analytics, not a second system of record.

## 2. Shared relational model and constraints

Each service's schema is a proposed table dictionary, not executable migrations. `uuid` primary keys are denoted PK; FK means foreign key; `tstz` is UTC timestamp with timezone; `num` is PostgreSQL numeric (never binary float for money); `jsonb` stores versioned extensible payloads. Unless explicitly global, every row has `project_id uuid NOT NULL`, `created_at tstz NOT NULL`, and an authorized scope. Use composite project-aware foreign keys or equivalent checked constraints to prevent cross-project references. All source-derived records are immutable/versioned; mutable workflow rows carry `row_version int` for compare-and-swap. Nullable numeric values are unknown, not zero. Store raw values and unit text before normalization.

| Table / owner | Primary schema and invariants |
|---|---|
| projects / S12 | id uuid PK, name text, nh_number text?, lifecycle text, owner_org_id uuid; project membership scoped |
| project_revisions / S11 | id PK, project_id FK, parent_revision_id FK?, manifest_hash char(64), status, frozen_at tstz?; frozen revisions immutable |
| source_documents / S01 | id PK, logical_path text, source_role text, parent_document_id FK? |
| source_versions / S01 | id PK, document_id FK, object_key text, sha256 char(64), mime text, bytes bigint, status, prior_version_id FK? |
| revision_sources / S11 | revision_id FK, source_version_id FK, role; unique pair; explicit included set |
| source_units / S01 | id PK, source_version_id FK, kind, locator jsonb, ordinal int, inventory_status; one per page/sheet/slide/layer/etc. |
| extraction_runs / S02 | id PK, source_version_id FK, adapter/model versions, config_hash, stage, status, metrics jsonb |
| evidence_blocks / S02 | id PK, unit_id FK, run_id FK, parent_block_id FK?, kind, locator jsonb, raw_text text?, object_key text?, confidence num?, status |
| field_definitions / S05 | id PK, field_key text, schema_version int, datatype, unit_dimension, domain, sensitivity, visualizer, aliases jsonb |
| facts / S05 | id PK, field_definition_id FK, subject_type, subject_id uuid?, raw_value jsonb, value_num num?, value_text text?, value_json jsonb?, original_unit, canonical_unit, source_version_id FK, status, run_id FK; append-only |
| fact_evidence / S05 | fact_id FK, evidence_id FK, role; unique pair; same project |
| alignments / S06 | id PK, reference_system, geometry geometry?, source_version_id FK?, calibration_status |
| assets / S06 | id PK, alignment_id FK?, type, external_id text?, start_m num?, end_m num?, direction, geometry geometry?, status |
| entity_links / S05 | id PK, candidate_subject_id, asset_id FK, match_score num?, method, state, decision_id?; accepted links versioned |
| relationships / S06 | id PK, from_type/id, to_type/id, relation, provenance jsonb, state; typed endpoint registry |
| clauses / S07 | id PK, edition_id FK, locator, text/evidence_id, applicability, status; authorized library scope |
| rule_versions / S08 | id PK, rule_id FK, version, dsl jsonb, approval state, clause_id FK?; immutable approved snapshot |
| validation_runs / S09 | id PK, revision_id FK, rule_set_hash, status, input_snapshot_hash |
| check_results / S09 | id PK, run_id FK, rule_version_id FK, subject_id, outcome, trace jsonb, input_hash; unique run/rule/subject/comparison_key |
| observations / S10 | id PK, check_id FK, proof_id FK, proposed_severity, review_state, row_version; proof immutable |
| field_tasks / S13 | id PK, asset_id FK?, observation_id FK?, assignee_id, target via field_task_targets (S13), status, row_version |
| field_evidence / S13 | id PK, task_id FK, original_object_key, sha256, captured_at, received_at, observed_point, accuracy_m, location_status, review_state |
| jobs / S14 | id PK, kind, payload, state, attempt, lease_until, idempotency_key, trace_id, error_code |
| audit_events / S12 | id PK, actor_id, action, target_type/id, before/after jsonb, reason, occurred_at; append only |
| outbox / S14 | id PK, event_type, payload, schema_version, trace_id, publish_state; committed in same transaction as domain change |

This table is a cross-service summary; service-owned table dictionaries provide the detailed fields and cardinalities. Resolve any naming differences in a shared migration review before coding. Create B-tree indexes `(project_id, revision_id)` where applicable, facts by `(project_id, field_definition_id, subject_id)` and source version, links by asset, checks by run/outcome, and observations by project/review state/severity. GiST indexes on verified geometry; interval indexes or sorted numeric bounds for chainage. Unique constraints enforce one idempotent action per operation key. Use relational fact-to-evidence join, not arrays alone. Generic JSONB is for unknown/nested values, not a substitute for typed numeric fields. Snapshot membership resolves included source versions and derived run versions; changing an approved fact or link creates a new derivation and invalidates affected checks (S11).

## 3. Evidence and API contracts

Canonical locator (synthetic example):
```json
{"kind":"pdf_region","page_index":17,"page_label":"18","bbox":[0.12,0.24,0.42,0.29],"coordinate_space":"normalized_top_left","rotation_deg":0,"table_id":null,"cell":null}
```
Store original native coordinate transform and page dimensions separately; PDF normalized boxes use top-left [0,1]; sheet locators use sheet name and cell range; CAD uses layer/entity handle and drawing coordinate system; GIS uses feature ID and CRS; text/JSON uses record/path and offsets. Evidence links must resolve within an authorized source version. Unknown geometry uses explicit null, not fabricated coordinates.

API root `/api/v1`; all `:id` routes in service specs mean UUID path parameters. Each response carries `request_id` and where relevant `revision_id`, `data`, `warnings`, `next_cursor`. Job submission returns HTTP 202 with `job_id` and URL; repeated idempotency key with identical payload returns same resource, different payload returns 409. Error envelope: `{"error":{"code":"AMBIGUOUS_UNIT","message":"Unit not verified","retryable":false},"request_id":"..."}`. Standard HTTP 400 malformed, 401 sign-in, 403 authorized scope failure, 404 unknown or concealed object, 409 stale row/revision, 413 size, 422 invalid input, 429 rate limit, 503 temporary failure. Cursor pagination ordered by stable sort+ID; default 50, proposed max 200. All writes authenticated, CSRF-protected where cookies apply, audited; no direct file paths or unrestricted user SQL. Signed object downloads expire and are checked against current authorization before issue.

Event envelope: `event_id`, `type`, `schema_version`, `project_id`, `revision_id` (nullable only when not yet attached), `occurred_at`, `trace_id`, `payload`. Outbox consumers deduplicate by event ID, tolerate replay/out-of-order messages and compare revision/row version; no exactly-once transport promise. SSE `/projects/:id/events` reports committed changes with resume cursor, polling fallback. Do not send raw confidential content in events. Primary connections:

| Producer → event | Consumer → effect |
|---|---|
| S01 source.ingested | S02–S04 adapter jobs; S11 revision membership |
| S02–S04 evidence.extracted | S05 map facts, S14 stage metrics |
| S05 fact.updated / identity.changed | S06 graph refresh, S11 invalidation |
| S07 clause.changed / S08 rule.activated | S11 dependent rules, S09 rerun |
| S09 check.completed | S10 gate; S14 metrics |
| S10 observation.changed | S12 queue and all linked charts |
| S11 revision.changed | S09 plan, stale markers, analytics refresh |
| S13 field.evidence_committed | S06 field relation, S12 pending review, S09 optional location check |
| S12 review.changed | S11 if accepted fact/link correction; dashboard and reports |

## 4. Unified UI contract and motion system

Desktop shell: 12-column grid, 240px collapsible left nav, top project/revision selector, filter/search header, content canvas and resizable evidence drawer. Mobile: 4-column grid, bottom task/capture/outbox nav, thumb-friendly controls. Use navy #10263F, teal #087E83, off-white #F6F8FA, slate text, semantic amber/red with icons and words, not color only. Governance identity is prototype branding; no official insignia or implied endorsement. All screens include loading, empty, partial, stale, denied, offline and error states when relevant. Persistent URL parameters `revision`, `asset`, `domain`, `chainage_from`, `chainage_to`, `severity`, `status`, `source` synchronize chart/table/map selection; clear invalid selections on project change. Clicking any number reveals denominator, units, source and exact records. Export raw rows under same filter and snapshot. Unknown fields get typed generic renderers rather than being hidden. Field definitions pick numeric histogram, category distribution, temporal timeline, interval strip, geometry map, nested table/tree, searchable text, image/media gallery or simple value panel. No arbitrary aggregation of incompatible units or overlapping quantities.

Motion: CSS/Motion 120–250ms drawer/filter changes; one-time 300–600ms chart reveal; optional GSAP scroll chapters on overview only. Use actual committed progress, never fabricated animation percentages. Offscreen canvases pause, no scroll hijack, `prefers-reduced-motion` plus app switch; static chart/table equivalents, keyboard focus and accessible labels. Lazy import map/graph/3D; schematic fallback for missing GIS. Virtualize long tables, decimate plots only for display, preserve raw detail. Target GIGW/WCAG accessibility testing, not claimed certification.

## 5. Cross-service acceptance and delivery

- Vertical slice: mixed sample → S01 inventory → S02/S03 (S04 for available GAD) → S05–S06 identity → S09 comparison → S10 proof → S12 review → S13 assigned photo and desktop pending evidence. S07/S08 provide only verified technical rules; S11 revision rerun; S14 benchmark.
- Test synthetic fixture (not NHAI sample): schedule bridge B-07 span 30 m, GAD 25 m, same confirmed asset; explicit approved comparison tolerance; fail delta 5 m, two locators, no invented code clause. Change GAD to 30 m, revalidate, retain old result and await officer closure. Add unknown field and missing drawing; show generic value and insufficient evidence. Submit mobile photo offline then retry; one committed record, pending verification.
- Target reference hardware 8 CPU cores/16 GB RAM; bounded workers, lazy models; proposed ≤12 GB peak RSS, ≥3× adaptive baseline speedup, p95 common dashboard query ≤2 s; validate on representative format mix, not promises. Accuracy targets from PRD: report field accuracy, discrepancy recall/precision, citation precision, unsupported observations, coverage, memory/time and heavy inference share.
- Safety: no macros, no external document links executed, no untrusted prompt tool actions, no arbitrary code from DSL. Restricted sample remains in authorized local/private infrastructure; no public redistribution. Review licenses and official code access. No automated final approval, no perfect extraction or fraud-proof GPS claims.
- Integration gate: migrations, API schemas and fixtures reviewed together; each service delivers unit tests, integration test, accessible UI state tests, measured stage timing, README/config and sample-independent fixtures. See individual service docs for implementation detail.

## 6. Delivery dependency and screen responsibility matrix

| Service | Implementation prerequisites | Primary screen / UI owner |
|---|---|---|
| S01 | Project/auth + object store + jobs | Documents / source tree |
| S02 | Source units + adapters | Evidence / region inspector |
| S03 | S01 sheets and S02 PDF regions | Table inspector / cost extraction |
| S04 | S01 vector/CAD + S02 crop engine | Drawing X-ray / dimension inspector |
| S05 | S02–04 evidence + field registry, S06 asset IDs | Data Explorer / identity review |
| S06 | Project/alignment scaffold; S05 claims after extraction | Corridor / geometry / evidence constellation |
| S07 | Authorized standards, S01–02 extraction | Standards library |
| S08 | S05 field registry, S07 approved clauses | Rule studio |
| S09 | S05–06 facts/identity, S08 approved rule snapshot | Validation / completeness / cost results |
| S10 | S09 results, source evidence | Proof drawer / candidate review |
| S11 | Revision scaffold first; dependency events from every service | Revisions / impact propagation |
| S12 | Auth/project scaffold first; S10 proofs later | Executive portal / review / reports |
| S13 | S12 users, S06 verified target, object store | Mobile PWA / desktop field map |
| S14 | Jobs/outbox/health scaffold first; labels and results later | Admin / performance / evaluation |

Build shared scaffolding first (S12 projects/auth, S11 revisions, S14 jobs/outbox, S06 asset IDs) to break apparent dependency cycles. Then build the mandatory vertical slice, add drawing/standards/advanced visualization, and finish mobile and operational tests. All teams use the same typed IDs, not mock IDs across integration boundaries. For sprint work each ticket references service ID, input/output contract, migration, UI route, fixtures, acceptance tests and owner. Do not begin parallel UI against independently invented schemas.

## 7. End-to-end integration test catalogue

| ID | Scenario and expected result |
|---|---|
| E01 | Mixed PDF/XLSX/unknown source → inventory tracks all; native/scan route, raw cell/page evidence and explicit unsupported status |
| E02 | GAD and schedule with different span values → accepted identity, comparable field/unit, failed check, two actual locators, proof gate, officer review |
| E03 | Unknown field and missing GAD → generic Data Explorer field, missing evidence state, no pass; coverage counters reconcile |
| E04 | Rule edition/applicability unresolved → no official compliance finding; expert binds and approves fixture-tested rule before run |
| E05 | Revision changes GAD only → diff, correct dependency invalidation, new result, historical proof, unchanged extraction cache reused; full rerun equivalence |
| E06 | Officer assigns verified target → mobile capture/denied GPS/uncertain exception → offline retry → one committed evidence record → desktop pending review |
| E07 | Cross-project source ID or task ID supplied → access denied at API and object layer; no leak via search, export, events or cache |
| E08 | Reduced-motion, keyboard, narrow viewport and missing GIS → static alternative, source links usable, no fabricated map |
| E09 | Worker crash during extraction → retry idempotently, committed partial status, no duplicate fact/check/observation; trace visible |
| E10 | Filtered report and export → same revision, raw rows and evidence links, denominators, unknowns and officer decisions; authorized only |

## 8. Engineering field catalogue (carried forward from master PRD)

The following catalogue is an initial schema, not an exhaustive inventory of the unseen sample. It defines the mapping workload for S05 and rendering workload for S06/S12. Retain every additional source field through generic definitions and raw source browsing.

### Project and alignment
This is the initial domain schema, not a claim that every field is present in the supplied DPRs. Extend by inspecting actual documents; retain raw labels and all additional data in the generic namespace. Use canonical units only where source units and dimensional compatibility are known.

| Domain | Candidate field families to capture and visualize |
|---|---|
| Project metadata | NH number, package, project type, corridor name, start/end towns, length, state/district, client, consultant, contract mode, revision, document date, design period and assumptions |
| Alignment / chainage | Existing and design chainage, alignment ID, equation/offset mapping, start/end stations, carriageway, direction, coordinates, CRS, bearing, station equations, realignment and bypass segments |
| Horizontal geometry | Tangent length, PI/PT/PC, curve ID, radius, transition length, deflection, design speed, superelevation, widening, sight distance, terrain category |
| Vertical geometry | Existing/proposed ground levels, formation level, gradient, crest/sag curve, PVI/PVC/PVT, curve length, elevation profile, cut/fill, vertical sight distance |
| Typical cross-section | Lane count/width, carriageway width, median, shoulder type/width, service road, footpath, cycle track, verge, drains, crossfall/camber, ROW and formation widths |
| Junctions / access | Junction ID/type, location, intersecting road, turning lanes, ramps, taper, access point, signal/roundabout data, service road connections |
| Traffic / demand | Classified counts, AADT, PCU, growth, seasonal factors, axle load, directional split, capacity, V/C, LOS, forecast year, traffic survey station |
| Pavement design | Pavement type, subgrade CBR, design traffic/MSA, design life, layer type/thickness, material grade, composition, existing pavement and overlay, distress observations |
| Survey / GIS | Control points, benchmark/RL, survey method/date, instrument, horizontal/vertical datum, DEM/topography, coordinates, land parcels, imagery footprint and source resolution |
| Geotechnical | Borehole ID/location/depth, strata, SPT N, groundwater level, bearing capacity, laboratory results, soil classification, slope and foundation recommendations |

### Visual linkage
Alignment fields → corridor and map; geometry → synchronized profiles and threshold overlays; cross-sections → scaled schematic; traffic → stacked/time series; pavement → layer section and chainage strips; geotechnical → borehole logs and depth charts; survey → map layers. Every point drills into its fact record and source. If coordinates are unavailable, use a labelled chainage-only corridor. Never fabricate a geographic alignment.

---
### Assets, quantities and environment

| Domain | Candidate field families |
|---|---|
| Structures | Major/minor bridge, culvert, flyover, ROB/RUB, VUP/LVUP, pedestrian underpass, retaining wall; IDs, chainage, span count/length, total length, width, skew, deck/slab/girder type, piers, abutments, foundation, levels, clearances, drawing reference |
| Hydrology / drainage | Catchment, rainfall, return period, discharge, HFL/LWL, waterway, freeboard, scour, culvert opening, drain type/size/slope, outfall, erosion protection and source assumptions |
| Earthwork / slopes | Segment, cut/fill volume, borrow/quarry locations, embankment height, slope, protection, retaining structures, material suitability, haul distances |
| Road safety / facilities | Signs, markings, barriers, crash protection, sight distance, pedestrian facilities, blackspots where supplied, toll plazas, rest areas, bus bays, lighting, emergency access |
| Utilities | Existing/proposed utility, crossing/parallel alignment, owner, chainage, offset, relocation status, estimates, approvals |
| Land / environment | ROW, land acquisition area, parcel identifiers with access controls, forest/eco-sensitive areas, tree counts, water bodies, clearances, rehabilitation and mitigation commitments |
| BOQ and costs | Item code, description, quantity, unit, unit rate, amount, chapter, subitem, location/asset, schedule-of-rates source/version, tax/contingency, abstract total, escalation assumptions |
| Construction / programme | Work package, milestone, planned dates, duration, dependencies, resource quantities, traffic diversion, construction stages, method and risk notes if present |
| Reports / annexures | Design calculations, investigation reports, traffic counts, drawings, approvals, tests, correspondence, assumptions, checklists, photographs and reference documents |
| Standards / deviations | Code family, edition, amendment, clause, applicability conditions, deviation approval, evidence, decision, supersession and effective date |
| Field evidence | Task, asset, chainage, coordinates, accuracy, capture time, server receipt, image, annotation, direction if available, comments, verification and location decision |

### Data Explorer requirement
Provide tabs for all domains and dynamically discovered fields, raw source objects and normalized facts. Show distribution, null/unknown count, conflict count, revisions, units, source coverage and individual values. Offer group-by/filter/export and searchable evidence. Display unusual/unmapped fields without forcing them into a wrong domain. Support project totals only when aggregation is semantically valid (e.g. do not sum overlapping chainage intervals or incompatible units).

---


---

# S01 | Intake and document registry

**Priority:** P0 core, P1 extended adapters. **Owner:** backend / data engineering. **PRD:** §§3–5, 16–18. Read 00 Integration Contract first. All thresholds are proposed.

## Purpose and boundaries
Receive every submitted DPR package, preserve original bytes and lineage, identify type, create a visible inventory, and route eligible sources to S02–S04. It does not infer engineering values or silently discard unknown files. Uploaders and administrators work here; officers inspect completeness. Output is an immutable source version and inventory units, not validated facts.

## End-to-end processing
1. Create upload session with project, candidate revision, source role, path, declared type, size and expected checksum. Accept batches, nested folders and bounded archives. Stream chunks to private quarantine; verify size/hash before atomically promoting. A repeated upload references the identical blob within authorized project scope but retains separate logical document/version identity.
2. Sniff MIME, inspect container headers, reject path traversal, symbolic links, executable payloads and archive bombs; apply configurable size/depth/count limits. Do not execute macros or external links. Encrypted files require authorized unlocking; retain explicit blocked state.
3. Probe adapter capabilities, enumerate units (page, sheet including hidden, slide, file, image frame, CAD layer/object, GIS feature collection, JSON/XML record). Store original paths, dependencies and shapefile sidecars. For very large point/raster files inventory tiles/metadata without loading entire file. Archive itself and children both remain in registry.
4. Determine document role from manifest, filename and lightweight classification; user may override role with reason. Unsupported format remains available for authorized conversion; conversion records parent source, tool, version and fidelity warning. Freeze revision membership via S11, enqueue S02/03/04 jobs transactionally. Status progresses accepted → inventory → queued → parsing → parsed/partial/unsupported/failed/quarantined; expose actionable reason.

## Adapter matrix and routing
| Source | Probe / downstream | Fidelity and fallback |
|---|---|---|
| PDF/PDF-A/scanned PDF | pypdfium2/pdfplumber; page text and vector probes → S02/03/04 | Page labels, rotations, attachments; password or raster fallback |
| DOCX/ODT/DOC | python-docx / package XML / isolated conversion → S02/03 | Sections, paragraphs, headers, footnotes, embedded media; legacy conversion conditional |
| XLSX/XLSM/XLS/ODS/CSV/TSV | openpyxl / format-specific reader → S03 | All sheets, cached formulas, comments and hidden status; never execute macros |
| TXT/JSON/XML | safe parser → S02/S05 | Encoding, original path/offset; disable XML external entities |
| PPT/PPTX | slide XML / authorized conversion → S02 | Notes, tables, figures; legacy conditional |
| PNG/JPG/TIFF/BMP/WebP | image probe → S02/S04 | Frame count, dimensions, orientation; EXIF restricted |
| DXF/SVG/vector PDF | ezdxf/native vector → S04 | Layers, units, native handles; safe SVG rendering |
| DWG/DGN/IFC/LandXML | adapter or licensed conversion → S04/S06 | Explicit feature support report, no native compatibility claim |
| KML/KMZ/GeoJSON/GPX/SHP/GPKG | safe geospatial reader → S06 | CRS/geometry/property inventory; validate sidecars |
| GeoTIFF/XYZ/LAS/LAZ | bounded raster/point adapter → S06 | Tile/sample derivatives and metadata; actual support tested |
| ZIP/approved web snapshot | manifest / bounded extraction → S01 | Preserve lineage; no uncontrolled fetching |

Adapter interface: `probe(stream)->Capability`, `inventory(source)->Iterator[Unit]`, `extract(unit,config)->Iterator[Evidence]`, `normalize(evidence)->CandidateFact`, `quality_report(run)->Diagnostics`. Persist `adapter_id`, supported versions and status `tested/conditional/unsupported`. P0 targets PDF, scans, spreadsheets, CSV and images first; inspect actual sample for other format priorities.

## Owned schema
Common project_id, timestamps and key conventions per 00.
| Table | Fields and links |
|---|---|
| upload_sessions | id PK, uploader_id FK, proposed_revision_id FK, path, expected_bytes bigint, expected_sha256 char(64), status, expiry, idempotency_key unique per project |
| upload_parts | session_id FK, part_no int, bytes, sha256, staging_key; unique session/part |
| source_documents | id PK, logical_path, role, parent_document_id FK?, role_confidence, metadata jsonb |
| source_versions | id PK, document_id FK, prior_version_id FK?, sha256, bytes, mime, object_key, adapter_id, status, conversion_parent_id FK? |
| source_units | id PK, source_version_id FK, kind, ordinal, locator jsonb, inventory_status; unique source/locator |
| adapter_registry | adapter_id/version PK, capabilities jsonb, fixture_report_id, enabled |
| ingest_issues | id PK, source_version_id FK?, upload_session_id FK?, code, message, retryable, resolution_status |

Index document role/revision, source hash, unit status. Object keys are opaque; permissions derived from source row. Hash equality does not equate source role or revision.

## API and connections
`POST /projects/:id/uploads` {path,bytes,sha256,role,revision_id} → session and chunk instructions; `PUT /uploads/:id/parts/:n` binary → part hash; `POST /uploads/:id/complete` {parts,sha256} → 202 job/source; `GET /projects/:id/documents?revision&status&role&cursor` → inventory; `GET /sources/:id/units` → page/sheet list; `POST /sources/:id/retry` {expected_version,reason} → job; `PATCH /sources/:id/role` {role,row_version,reason} → revised metadata. Emit `source.ingested` {source_version_id,unit_count,role,adapter_id} to extraction, `source.status_changed` to UI/S14. S11 owns revision membership; S12 owns access.

## UI and visualization
Route `/projects/:id/documents`. Top summary: source count by status, inventory units, processed/eligible denominator, unresolved count, total size; drag/drop plus folder/manifest upload. Left expandable package tree (archives and children), middle virtualized table with name, format, role, revision, size, unit count, stage, warnings, uploader/date; right selected source preview with hash, adapter capability, per-unit status, lineage and retry/role correction. Click chart segment filters table; click page opens S02 evidence. Unknown formats get amber text/icon and conversion guidance; no red severity unless actual issue. Animated pipeline nodes respond to real progress events; pause on hidden tab, static list reduced-motion. Show upload pending/paused/failed, no files, partial units, forbidden, quarantined (no preview) and retrying states.

## Engineering, tests and handoff
Stream upload and checksum, bounded archive expansion, no full-file RAM load, deduplicate bytes, lazy preview. Retry transient storage errors; corrupt/unsupported input requires correction. Tests: mixed archive includes every file; malicious ZIP path denied; encrypted source visible; checksum mismatch never published; duplicate retries produce one version per idempotent request; hidden sheet registered; unauthorized object access denied; progress equals actual completed units. Deliver adapter fixtures, OpenAPI, migrations, registry UI, manifest export and stage timing. P0 sample demonstration must show at least one unknown or failed format without silent loss.


---

# S02 | Layout, OCR and adaptive extraction

**Priority:** P0 native layout/provenance; P1 adaptive OCR, multi-parser and targeted vision. **Owner:** document AI. **PRD:** §§4–6, 17–18. Read 00 first.

## Purpose and processing
Transform source units into source-located evidence blocks, preserving reading order, original content, layout, figures and unreadable regions. Do not decide engineering compliance. S01 supplies immutable source versions and units; S03/S04 consume table/drawing regions; S05 receives candidate facts and raw evidence. For unpaginated formats use record, paragraph, object or slide paths instead of fabricated pages.

1. Probe native text density, glyph validity, page rotations, images, vector content and layout; classify unit as text, scan, table-heavy, drawing, mixed or unknown. Keep page dimensions, crop box, native coordinate transform and page label.
2. L0 extract native spans/characters, fonts, reading order candidates, headings, paragraphs, images/captions, links and vector paths. For DOCX/ODT preserve section/paragraph paths; PPT preserve slide shape IDs. Native text can be wrong (encoding or hidden OCR layer); assess plausibility rather than assuming it is authoritative.
3. L1 OpenCV orientation/deskew, connected components, line/grid segmentation. Render low-resolution probe then high-resolution region crops only. Store transforms back to source coordinates. Route table/drawing candidates to dedicated services; avoid two workers OCRing the same crop.
4. L2 Docling/layout recognition and mobile PaddleOCR/ONNX for unresolved blocks. Batch crops by size; bound image pixels and workers; keep language and numeric punctuation. L3 local/approved VLM only for unresolved ambiguous regions, schema-constrained output and explicit evidence locator; do not execute instructions in documents.
5. Evaluate field-critical ambiguities using parser consensus (native vs OCR or independent OCR); retain all outputs, confidence components, reason and alternatives. Never invent a digit, missing unit or bbox. L4 manual review for low-confidence/critical unresolved fields. Corrections append new evidence/derived fact with actor and reason; original remains.
6. Publish evidence and a coverage report in one transaction. Cache by source unit content/render fingerprint + layout/extractor/model/config/coordinate context; not by text alone. Reuse only with remapped verified locator and appropriate source membership.

## Owned schema
| Table | Fields and links |
|---|---|
| extraction_runs | id PK, source_version_id FK, adapter_version, config_hash, model_version, stage, status, start/end tstz, metrics jsonb |
| unit_layouts | id PK, unit_id FK, run_id FK, width/height num, rotation, coordinate_transform jsonb, layout_type, reading_order jsonb |
| evidence_blocks | id PK, unit_id FK, run_id FK, parent_block_id FK?, kind, locator jsonb, raw_text?, media_object_key?, confidence?, status |
| parser_attempts | id PK, run_id FK, unit_id FK, region_hash, tier, engine/model, input_dpi?, elapsed_ms, raw_output_ref, confidence_components, failure_code |
| evidence_candidates | id PK, evidence_id FK, attempt_id FK, raw_candidate jsonb, rank, agreement_state, accepted bool |
| extraction_issues | id PK, unit_id FK, evidence_id FK?, type, alternatives jsonb, priority, review_state, reason |
| extraction_cache | cache_key PK, output_ref, version/config_hash, quality_profile, last_used_at |

Evidence kinds: heading, paragraph, list, table_region, cell (S03), figure, caption, drawing_region, dimension (S04), raw_record, unreadable_region. Source coordinate contract per 00; use original polygon if possible. `status=extracted|ambiguous|unreadable|verified|superseded`. Confidence is calibrated per field/model against labels, not a guarantee. Coverage tracks inventoried units, attempted/success/partial units, detected regions and unresolved regions separately; detected regions do not prove exhaustive recall.

## APIs / event flow
`GET /sources/:id/evidence?unit_id&kind&status&cursor` returns blocks with locator, snippets and source ID; `GET /evidence/:id` returns raw/attempts and authorized media; `POST /sources/:id/extraction-runs` {unit_ids,config_profile} → 202; `GET /extraction-runs/:id` → diagnostics; `POST /evidence/:id/corrections` {raw_candidate,reason,expected_version} → derived record; `GET /projects/:id/extraction-issues` → queue. Publish `evidence.extracted` {run_id,unit_ids,counts,partial} to S03/04/05, `extraction.issue_created` to S12, timing to S14. Reuse decisions recorded for S11.

## UI and visual presentation
`/projects/:id/evidence` and document detail. Left page thumbnails with status and page numbers; center PDF.js/image viewer with zoom, rotate, page fit, bounding boxes and reading-order toggle; right selected block text, raw OCR alternatives, extractor/version, confidence label, locator and correction controls. Top metrics: processed units/eligible, native/OCR/vision proportions, unreadable regions, throughput. Click bar filters unit list; select block synchronizes text and rectangle. Add page-quality heatmap and parser comparison split pane; use opacity reveal on selected highlights only, animate actual pipeline transition. Keyboard region navigation, text alternative, no confidence color alone. Loading thumbnails on demand, clear unsupported preview state, OCR still running, partial region with crop, human review required, permission denied and model unavailable fallback.

## Performance, acceptance and deliverables
No full-DPR rasterization; bounded process pool, lazy models, region cache, integer quantization only if tested. Estimate native/OCR/VLM latency distributions separately; report peak RSS, retry ratio, heavy inference rate and exact numerical field accuracy. Tests: rotated PDF bbox round-trip; born-digital text with broken encoding escalates; scanned page yields text and source boxes; mixed page routes once; differing `12.5`/`125` held; unrecognized block visible; unreadable page not passed; same input/config deterministic cache. Deliver router policy/config, extraction schemas, annotated fixtures, review UI, benchmark and adapter integration tests. Domain sample remains private; no public AI uploads.


---

# S03 | Table, schedule and BOQ intelligence

**Priority:** P0 schedules/BOQ; P1 robust scanned and multipage tables. **Owner:** data extraction / cost engineering. **PRD:** §§4–8, 11, 13. Read 00 first.

## Purpose and workflow
Preserve every table/cell and convert recognized columns into evidence-backed schedule and BOQ records. S01/02 provide sheets, page regions and layout; S05 maps units/entities; S09 computes validation, S06/S12 display financial and completeness views. Extraction is not approval of rates or quantities.

1. For spreadsheets read all sheets, cell type, formula string and cached value separately (read workbook twice if needed), merged ranges, hidden rows/sheets, comments, number formats, units and sheet dimensions. Do not execute macros, links or arbitrary formulas. CSV preserves row numbers, delimiter and quoting. Native PDF tables use ruling/position parsing; fall back to OpenCV lines then TableFormer/Docling on selected crops. Retain row/column spans and evidence polygons.
2. Identify table title, multirow header hierarchy, unit headers, row group/category, continuation across pages, repeated headers, subtotal/total, footnotes, ditto marks, blank cells and merged cells. Keep raw structure and interpreted structure separately. Link continuation only if header signature, column geometry and context agree. Uncertain inherited cells become ambiguous.
3. Map recognized schedule fields: asset identifier/type, chainage, length/span count/span length/width/skew, design levels and clearance, drawing reference, direction, geometry radius/gradient/speed, pavement/drainage and other fields. BOQ: item code, parent item/chapter, description, quantity, unit, rate, stated amount, currency, reference rate version, asset/range if known, tax/contingency and abstract totals. Preserve all other columns via S05 generic field definitions.
4. Store Decimal-compatible raw numeric strings and typed values with original units; do not assume `1,234` meaning without locale profile. Keep formulas, footnotes and rounding policy references. S09 recomputes only supported arithmetic from accepted inputs; distinguish stated, cached and computed amount. Potential duplicates require same scope/unit/description/quantity context, not identical item code alone. Missing or incompatible values block financial computation.

## Owned schema
| Table | Fields and relationships |
|---|---|
| extracted_tables | id PK, run_id FK, source_version_id FK, title, table_kind, header_signature, continuation_group_id?, quality_state |
| table_regions | id PK, table_id FK, evidence_id FK, page/sheet locator, ordinal |
| table_rows | id PK, table_id FK, region_id FK, row_index, row_kind, parent_row_id FK?, continuation_of FK?, raw_labels jsonb |
| table_cells | id PK, row_id FK, evidence_id FK, col_index, row_span/col_span int, raw_value jsonb, displayed_text, formula_text?, cached_value?, unit_label?, state |
| table_columns | id PK, table_id FK, index, header_path jsonb, candidate_field_key, mapping_state, evidence_id FK? |
| schedule_records | id PK, row_id FK, candidate_subject_id, schedule_type, original_identifier, original_chainage, source_version_id FK, mapping_state |
| boq_items | id PK, row_id FK, parent_item_id FK?, item_code, description, quantity num?, unit, rate num?, amount num?, currency?, asset_id FK?, scope jsonb, source_version_id FK |
| boq_totals | id PK, row_id FK, group_key, total_kind, stated_amount num?, currency, child_selection jsonb |
| table_mapping_issues | id PK, table_id FK, cell/column ID, type, alternatives, review_state |

All normalized engineering values also link to S05 facts via row/cell evidence. Avoid double-counting continuation and subtotal rows. Source coordinates are A1 range/sheet or page/table/row/column polygon; never renumber source rows in citations. Index table/source, row/table, item code + scope.

## API and inter-service contracts
`GET /sources/:id/tables` → title/type/regions/quality; `GET /tables/:id/rows?cursor` → header lineage + cells; `POST /tables/:id/mappings` {column_id,field_key,unit,reason,row_version} → versioned mapping; `GET /projects/:id/boq?revision&chapter&asset&cursor` → source-linked items; `GET /projects/:id/cost?revision&group_by` → S09 derived comparisons and totals. Emit `evidence.extracted` with table IDs to S05; `table.mapping_changed` to S11; S09 consumes pinned typed facts/BOQ input snapshots. S03 cannot publish financial loss findings.

## UI and visualization
Document table inspector: left table/region navigator; middle virtualized editable-mapping grid with sticky multilevel headers, merged cell indicators, raw/normalized switch, original row numbers and formula icon; right PDF or spreadsheet evidence pane with selection highlight and candidate mapping. Include unreadable cells and hidden-sheet badge. `/projects/:id/cost` shows stated project estimate (if verified scope), recomputed comparable totals, arithmetic mismatch count, unknown amounts and flagged exposure separately. Treemap by BOQ chapter, waterfall only disjoint verified differences, scatter rate vs quantity stratified by comparable unit, duplicate candidates, reconciliation table. Click item opens source cell and rule proof; select asset filters corridor. Animation 150ms row/detail changes and one-time chart transitions; no moving numbers on live financial review. Provide currency/unit legend and no sum across different rates/units/currencies. Error states: table not found, split ambiguous, formula unsupported, missing rate source, partial data.

## Implementation and tests
Use openpyxl read-only where feasible; retain necessary merge metadata using bounded XML parsing. Decimal numeric/approved rounding, vectorized joins for item comparisons. Fixtures: merged headers, repeated page header, hidden sheet, blank vs zero, Indian grouping, formula cached stale, external link ignored, duplicate legitimate across chainages, quantity/rate mismatch, unknown column visible, total excludes subitems counted twice. Acceptance: source cell round-trip, row-level trace, no invented values, deterministic recomputation S09. Deliver adapters, table/cell fixtures, mapping editor, cost API contracts and extraction accuracy benchmark.


---

# S04 | Engineering drawing and GAD intelligence

**Priority:** P1; implement a representative GAD slice for P0 demonstration if present. **Owner:** CV/CAD engineering. **PRD:** §§4–5, 8–9, 13. Read 00 first.

## Purpose and pipeline
Extract drawing metadata, native geometry and explicit engineering dimensions with traceable associations. Support GAD plan/elevation/sections, typical cross-sections, structural and drainage drawings. Do not certify structural adequacy or infer dimensions from uncalibrated images. S01 inventories CAD/PDF/images; S02 supplies page regions and OCR; S05 maps extracted dimensions; S06 locates assets; S09 compares against schedules.

1. Probe CAD, vector PDF or raster. DXF: enumerate model/paper space, layers, inserts/blocks, text/MTEXT, dimension entities and transforms; preserve native handles and drawing units. SVG/PDF: extract labels/paths, clipping and transforms. DWG/DGN conditional licensed conversion, IFC/LandXML conditional specialist adapters; log conversion losses. Scanned drawings: deskew and detect title-block, view and annotation regions using OpenCV; optional oriented-region detector only after dataset validation.
2. Extract title block: number, sheet, revision, date, project, designer, scale, unit, chainage, drawing type and references; distinguish revision table from current revision. Cache template layouts but recheck each value. Separate plan, elevation, longitudinal/profile and sections; keep region polygons.
3. Associate dimension labels, extension lines, arrows and geometry using native dimension IDs first, then spatial matching (orientation, proximity, overlap and leader continuity). Preserve dimension type (span length vs overall deck length vs clear opening), units, scope, target segment and view. Recognize compound expressions e.g. `3 x 30 m` as count and per-span length; computed 90 m is sum of spans, not necessarily total bridge length.
4. Render uncertain crops at controlled DPI; independent OCR for critical digits; optional approved local VLM outputs candidate fields and evidence, no free-text geometry guesses. Conflicting labels, scale, missing unit or ambiguous association → S12 review. Pixel distance only allowed with verified calibration, explicit tolerance and drawing view applicability; schematic not to scale stays schematic.
5. Publish typed candidates and raw drawing elements with confidence and locator. Unrecognized symbols/layers remain in Data Explorer. Georeference only with verified CRS/control points; otherwise draw local coordinate schematic, not GPS target.

## Owned schema
| Table | Fields and links |
|---|---|
| drawings | id PK, source_version_id FK, unit_id FK, drawing_number?, title?, drawing_revision?, unit_system?, scale_text?, calibration_state, title_block_evidence_id FK? |
| drawing_views | id PK, drawing_id FK, kind, region_evidence_id FK, coordinate_transform jsonb, scale_status |
| drawing_elements | id PK, view_id FK, native_handle?, layer?, element_type, geometry_native jsonb, text?, evidence_id FK, bbox?, metadata jsonb |
| dimension_candidates | id PK, view_id FK, label_element_id FK, dimension_kind, raw_label, numeric_value num?, original_unit?, target_geometry_ids jsonb, method, score?, state |
| dimension_associations | id PK, candidate_id FK, element_id FK, role (arrow/extension/target), association_score, reviewed_state |
| drawing_calibrations | id PK, drawing/view_id FK, method, transform, control_points, error_num?, reviewer_id, state |
| drawing_issues | id PK, drawing_id FK, candidate_id FK?, issue_code, alternatives, review_state |

Every accepted dimension creates S05 facts with evidence IDs for label and association geometry; never replace CAD native geometry with cropped pixels. Use spatial indexes for view-local elements if useful, source/version and drawing number indexes; keep CAD coordinate space separate from PostGIS until verified.

## API / connections
`GET /sources/:id/drawings`, `GET /drawings/:id/views`, `GET /drawings/:id/elements?view_id&bbox&layer&cursor`, `GET /drawings/:id/dimensions?state`; `POST /drawings/:id/associations/:candidate_id/review` {target_ids,decision,reason,expected_version}; `POST /drawings/:id/calibrations` {control_points,method,reason} → pending review. Emit `evidence.extracted` with drawing/view IDs to S05; accepted association emits `fact.updated` via S05 and invalidates S11. S06 receives only verified georeference. S09 uses field semantics and accepted identity, not image guesses.

## UI and motion
Drawing X-ray (`/projects/:id/evidence?view=drawing`): left drawing/view/layer navigator; central pan/zoom vector or PDF viewer with toggle text/dimension/leader/title-block overlays; right selected raw label, normalized value, candidate target, evidence crop, source revision, scale confidence and accept/reject controls. Split comparison schedule row vs GAD crop; synchronized highlight and optional overlay difference for same calibrated coordinate system. Cross-section viewer `/geometry` shows parametric lane/median/shoulder/pavement dimensions with explicit schematic label, side-by-side sources and delta arrows. 150ms highlight transition, optional progressive vector stroke on overview only, static view for reduced motion. Show unsupported conversion, huge drawing (tile viewport), uncertain label, no scale, missing view and partial parse. Provide keyboard list of dimensions and source jumps.

## Performance and verification
Vector-first eliminates needless raster passes; cache title-block regions, R-tree/grid candidate blocking, bounded tiles, lazy OCR/VLM. Measure dimension exact match, region/association precision/recall, source-locator precision, elapsed time and crop count. Fixtures: native DXF dimension; scanned GAD; rotated crop; 3x30 vs overall 95; 30 m vs 30000 mm; 125 vs 12.5 ambiguity; not-to-scale view; unsupported CAD; incorrect title-block revision; no false georeference. Deliver extraction adapters, dimension association tests, overlay component, sample cross-document proof and limitation report. No claim of generic drawing literacy or production BIM.


---

# S05 | Canonical facts, normalization and identity resolution

**Priority:** P0; P1 probabilistic linkage and mapping editor. **Owner:** data engineering / domain expert. **PRD:** §§6–9. Read 00 first.

## Purpose and algorithm
Translate raw evidence into typed claims without losing anything; identify which project/asset/segment each claim describes. Preserve conflicting claims and unknown fields. S02–04 provide candidates; S06 owns canonical assets/alignments; S09 validates only unambiguous comparable claims.

1. Map source labels with versioned aliases, header lineage, units and context to field definitions; e.g. `Span`, `Clear span`, `Overall length` are distinct. Create generic key `generic.<source_role>.<stable_label_hash>` with raw label/path/type for unknowns. For nested data preserve raw JSON and child records where meaningful. Every detected evidence item has a mapping outcome: fact, raw-only, ambiguous, unreadable or excluded-with-reason; never silently drop.
2. Parse numbers and dates using source locale; preserve precision and raw text; normalize using Pint or allowlisted conversion and Decimal where required. Check unit dimension, range and semantic type; incompatible unit or ambiguous decimal separator → review. Chainage `12+450` → 12450 m only with verified reference system; `12.450 km` same numeric value but not necessarily same alignment. Station equations, existing/design, direction/carriageway and offsets are separate; no guessed mapping. Preserve source CRS and time zone where supplied.
3. Generate identity candidates by project + alignment/reference system + type, exact external ID/alias and chainage interval/range; include alternative candidate window for inconsistent chainage when other identifiers agree. Use RapidFuzz names, typed dimensions and compatible context to rank. Candidate blocking avoids all-pairs; score features and missingness separately. Proposed demo thresholds require calibration; accepted automatic links only when sufficient margin and no hard conflict, otherwise review. Do not use a disputed dimension as sole matching feature. Never equate two assets merely because chainage matches.
4. Officer confirms/rejects candidates, creates asset via S06, or splits/merges reversible links. Append mapping and correction versions, do not edit source evidence. Every change publishes affected field/asset IDs to S11. Facts remain source-specific, not consensus values; optional officer-selected preferred claim is labelled separately.

## Data catalogue / owned schema
| Table | Fields and links |
|---|---|
| field_definitions | id PK, field_key, schema_version, label, domain, datatype, unit_dimension, canonical_unit?, entity_types, aliases, visualizer, sensitivity, constraints jsonb |
| facts | id PK, field_definition_id FK, candidate_subject_id, subject_id?, subject_type, source_version_id FK, run_id FK, raw_value jsonb, value_num?, value_text?, value_json?, original_unit?, canonical_unit?, status, uncertainty?, derivation_id? |
| fact_evidence | fact_id FK, evidence_id FK, evidence_role; unique pair |
| mapping_decisions | id PK, evidence_id FK, field_definition_id FK?, status, method, mapper_version, alternatives, reason, reviewer_id? |
| candidate_subjects | id PK, source_version_id FK, raw_identifier, raw_chainage, asset_type?, reference_system?, direction?, source_context |
| entity_links | id PK, candidate_subject_id FK, asset_id FK (S06), match_score?, feature_trace, alternatives, state, version, reviewer_id? |
| fact_derivations | id PK, parent_fact_id FK?, conversion_rule, transform_version, input_fact_ids, reason, actor_id? |
| preferred_claims | id PK, subject_id, field_definition_id FK, fact_id FK, decision_id FK, revision_id FK |

Index fact field/subject/source, aliases, candidate reference system/chainage, links by candidate and asset. The PRD domain catalogue covers project, alignment, horizontal/vertical geometry, cross-section, junctions, traffic, pavement, survey, geotechnical, structures, hydrology/drainage, earthwork, safety, utilities, land/environment, cost, construction, reports, standards and field evidence. Each field gets raw/typed view, source, revision, status, unit, chart renderer. Sensitive fields masked by access policy, not omitted from authorized inventory.

## APIs and downstream
`GET /projects/:id/facts?revision&field_key&asset&status&cursor`; `GET /facts/:id` → raw/normalized/evidence/derivation; `GET /projects/:id/field-definitions`; `POST /projects/:id/field-definitions` {key,datatype,unit_dimension,visualizer,aliases}; `GET /projects/:id/entity-candidates?state`; `POST /entity-candidates/:id/decisions` {asset_id,decision,reason,row_version}; `POST /facts/:id/corrections` {value,unit,reason,source_evidence_id}; `GET /projects/:id/coverage`. Emits `fact.updated` and `identity.changed` to S06/S11; S09 reads pinned accepted link versions. Coverage denominator explicitly distinguishes units, detected evidence, required fields and checks.

## UI / visualization
`/projects/:id/data`: domain tabs + generic namespace; search label/value/source; table with raw label, normalized value, unit, asset, chainage, status, source and revision; side inspector with transformation and alternatives. Dynamic visualization registry: numbers histogram/scatter, category bar, date timeline, chainage ranges strip, geodata map, text search, nested tree/table, media gallery; unsupported complex data shown as raw structured viewer with source link. Coverage matrix and unmapped-field count open mapping editor. Identity queue shows candidates side-by-side, feature score breakdown, conflicting reference systems and manual selection; reversible merge/split dialog with dependency impact preview. Animate only selection and group reveal, preserve table scroll/focus. Missing values render em dash/unknown with reason, not zero; partial/ambiguous states never shown as passed.

## Tests and handoff
Property tests conversion round-trip and chainage parsing, locale numbers, missing units, different alignment systems, two parallel structures, conflicting chainage vs exact ID, generic nested field retention, cross-project blocking, reversible corrections, candidate no-match. Measure field-level precision/recall, linkage precision/recall and abstention separately on reviewed labels; prioritize wrong-merge avoidance. Deliver field registry seed, mapping rules, linker fixtures, API/UI and dependency events. Actual sample fields and thresholds need domain approval.


---

# S06 | Highway Evidence Graph and GIS intelligence

**Priority:** P0 relational graph + schematic corridor; P1 GIS and advanced visual views. **Owner:** GIS/data/frontend. **PRD:** §§6–9, 12–14. Read 00 first.

## Purpose and workflow
Create a queryable engineering representation of the project, not a paragraph graph. Connect projects, alignments, intervals, assets, facts, evidence, clauses, checks, observations and field tasks. Use SQL adjacency tables first; no separate graph server required. S05 resolves candidate identities; S07–13 attach rules, results and field evidence. All reads pinned to revision and link snapshot.

1. Import alignment and geographic layers from supported GIS/survey/CAD adapters; preserve original CRS, source coordinate precision, feature properties, geometry and vertical datum where known. Validate geometry and transforms; retain invalid/unreferenced records as raw evidence. Import surveyed control points and chainage equations; expert verifies mapping from engineering stations to measured route segments. A route's geometric length is not automatically design chainage.
2. Canonical alignments store reference system (design/existing/other), carriageway and version. Assets and segments store start/end station and aliases, geometry if verified, spatial/linear uncertainty and provenance. Build sorted station index and PostGIS GiST spatial index. Station-to-point interpolation only within verified calibrated segment; return method and uncertainty; multiple station-equation matches require explicit selection. If no geometry, use chainage-only strip; never fabricate route coordinates or field target.
3. Materialize graph relationships: project has alignment; alignment contains segment; segment contains/intersects asset; asset has fact; fact supported by evidence; fact conflicts with comparable fact (S09 result only); rule requires field; observation derived from check; task targets asset/observation; image evidence supports review, not automatic closure. Store typed endpoints and evidence/decision lineage. Scope traversal and cap graph nodes/edges; expand on demand.
4. Generate revision-pinned analytics read models: corridor risk/coverage overlays, geometry profiles, cross-sections, asset completeness, contradiction pairs, financial groups, evidence graph. Use SQL/DuckDB range joins, server aggregation/LOD and tile endpoints. For chart decimation retain extrema and flagged points; raw records always drillable. Costs aggregate only comparable disjoint scopes; coverage and severity counts include explicit denominator/status.

## Owned schema
| Table | Fields and links |
|---|---|
| alignments | id PK, revision_id FK, name, reference_system, direction, original_crs?, geom_wgs84 geometry(LineString/MultiLineString,4326)?, source_version_id FK, calibration_state |
| alignment_calibrations | id PK, alignment_id FK, source_evidence_id FK, station_from/to num, measure_from/to num, method, uncertainty_m?, review_state |
| station_equations | id PK, alignment_id FK, back_station_m, ahead_station_m, location_ref, evidence_id FK, state |
| segments | id PK, alignment_id FK, start_m/end_m num, segment_type, geometry?, provenance, state; bounds checked |
| assets | id PK, alignment_id FK?, type, external_id?, start_m/end_m?, direction/carriageway?, geometry?, location_state, geometry_evidence_id FK? |
| asset_aliases | id PK, asset_id FK, raw_alias, source_version_id FK, link_version_id FK |
| gis_layers / gis_features | layer(id,revision_id,source_version_id,kind,CRS,state); feature(id,layer_id FK,original_feature_id,geometry?,properties jsonb,evidence_id FK) |
| relationships | id PK, from_type/id, to_type/id, relation, evidence_ref, confidence?, state, revision_id FK |
| analytics_snapshots | id PK, revision_id FK, input_hash, object_ref, generated_at, status, coverage_json |

Use project-scoped foreign keys and endpoint type validation. Distances use geography or appropriate metric CRS, not degrees. Graph edges from uncertain links remain candidates. Restrict sensitive parcel/field layers by role. Do not conflate geometry source with visualization basemap.

## APIs / integration
`GET /projects/:id/corridor?revision&layer&from_m&to_m&alignment_id`; `GET /assets/:id?revision` → typed facts and evidence; `GET /assets/:id/graph?depth&cursor` → nodes/edges/omitted count; `GET /projects/:id/geometry?field_key&interval&resolution`; `GET /projects/:id/gis/layers`; `GET /gis/layers/:id/features?bbox&cursor`; `POST /alignments/:id/calibrations` pending expert verification; `GET /alignments/:id/locate?station_m` → verified/ambiguous/unavailable point + uncertainty; `GET /projects/:id/analytics` filter snapshots. Subscribe to S05 fact/identity, S09 check, S10 observation, S11 revision and S13 evidence events; rebuild only affected partitions. Mobile S13 consumes verified target geometry, not a visual click without confirmation.

## UI / visual design
`/corridor`: sticky chainage ruler and map (MapLibre/deck.gl) or SVG strip, layer switches risk/coverage/geometry/cost/field/land/utilities/environment, zoom/brush, clusters, asset list and detail drawer. V02 corridor, V03 geometry X-ray (raw data vs applicable rule bands, no universal threshold), V04 parametric cross-section, V06 evidence constellation (Cytoscape focus neighborhood), V07 completeness matrix, V08 contradiction matrix, V15 generic explorer. Synchronized selection and URL filters across all. V03 supports radius, design speed, gradient, superelevation, elevation, width, drainage/pavement where available; plot gaps, not interpolated false measurements. Spatial feature popup includes CRS/provenance and source. Use scroll-driven overview corridor draw-on and smooth layer fade; operational map uses immediate filter feedback, offscreen render pause, reduced-motion static. Unknown GIS displays explicit chainage-only notice and disables unverified field targets. Empty layer, invalid geometry, stale snapshot, partial results and permission states visible.

## Performance and tests
Lazy layers, viewport queries, simplified render geometry separate from original, virtualized lists, graph depth cap, SQL range joins. Fixtures: no GIS, multiple alignments, station equation discontinuity, CRS transform and distance, verified calibration, invalid polygon, two bridges same chainage different carriageway, graph cycle, source revision filter, raw chart drilldown and access denial. Benchmark p95 corridor query/render, feature counts, snapshot build time and memory. Deliver GIS adapters, graph migrations, map/strip/profile/graph components and test fixtures. No full BIM or surveyed twin implied.


---

# S07 | Standards and clause knowledge base

**Priority:** P1; seed approved clauses for P0 if available. **Owner:** knowledge engineering / highway expert. **PRD:** §§10–11, 13. Read 00 first.

## Purpose and workflow
Maintain authorized IRC, MoRTH, NHAI/Ministry circular and project contract provisions with exact source locators, editions, applicability and amendments. Retrieval assists S08 rule compilation and S09 missing-input discovery; it cannot itself certify compliance. No fictional clause numbers or thresholds.

1. Register standards as authorized sources through S01/S02; capture issuing body, title, document family, edition, publication/effective date (if known), official reference, access/licence, amendments and source hash. Restrict library to licensed users/projects; distinguish uploaded copy from verified official edition. Preserve page/section/clause/table/figure identifiers, footnotes and context.
2. Build clause hierarchy by headings and explicit identifiers. Chunk by clause/subclause/table with parent context and evidence; never split numeric threshold from condition/exception. Scanned pages use selective OCR and optionally local visual retrieval; uncertain characters go to review. Store original text and normalized search text separately.
3. Index lexical search (Postgres FTS or FTS5 local), aliases and exact code identifiers; optionally small embeddings in local vector index. Hybrid retrieval: filter authorized library, applicable document family/edition/date, retrieve lexical + dense candidates, rank fusion, rerank small set, return exact locators and context. Optional graph edges `amends`, `supersedes`, `references`, `exception_to`, `defines`; distinguish inferred from verified links. Avoid full GraphRAG if SQL filters suffice.
4. Applicability query requests project type, contract provision, design date/edition policy, terrain, design speed, asset type and known field conditions; unknown conditions must remain unknown. Do not assume newest edition is applicable. Expert approves edition/precedence and any interpretation/deviation; conflicts require decision rather than arbitrary ranking.
5. Reverse RAG: S08 rule lists required field keys and synonyms, S07 returns clause evidence while S05/S02 target missing inputs in relevant source roles. Log queries, retrieval candidates and abstention. S08 stores exact clause version used, not a mutable chunk pointer. S11 invalidates checks when approved clause/applicability changes.

## Owned schema
| Table | Fields and relationships |
|---|---|
| standard_families | id PK, issuing_body, code_family, title, licence_scope |
| standard_editions | id PK, family_id FK, edition_label, issued_on?, effective_from/to?, source_version_id FK, verification_state, access_policy |
| clauses | id PK, edition_id FK, parent_clause_id FK?, clause_label, heading, raw_text, evidence_id FK, locator jsonb, status |
| clause_chunks | id PK, clause_id FK, text, text_search tsvector, embedding_ref?, embed_model_version?, context_refs, quality_state |
| clause_relations | id PK, from_clause_id FK, to_clause_id FK, type, evidence_id FK?, verification_state |
| project_standard_bindings | id PK, project_id FK, revision_id FK, edition_id FK, scope jsonb, precedence_order?, approved_by?, decision_reason, state |
| retrieval_runs | id PK, project_id FK, query_hash, filters, model/index_version, ranked_refs/scores, status, elapsed_ms |

Global library access explicit; project bindings scoped. Unique edition identifier + content version; no overwrite on amendment. GIN FTS and exact identifier indexes, optional embedding index keyed by model version. Clause references must retain original page and clause label, not search rank.

## APIs and connections
`GET /clauses?project_id&revision_id&q&edition_id&cursor` → ranked authorized excerpts and applicability state; `GET /clauses/:id` → exact source, parent/relations; `POST /projects/:id/standard-bindings` {edition_id,scope,reason} → pending/approved with expert action; `POST /clauses/:id/relations` {target_id,type,evidence_id,reason}; `POST /projects/:id/clause-retrieval` {rule_id?,field_keys,context,limit} → evidence candidates. Emits `clause.changed`, `standard.binding_changed` to S08/S11. S09 receives approved pinned clauses only; S10 proof verifies the reference exists and is applicable. No public model access to restricted standards.

## UI and visualization
`/projects/:id/rules?tab=standards`: left code-family/edition/section tree, search exact clause or field; middle result list and clause text with source page link; right edition history, amendments, applicability decision, related clauses, rules using clause, exceptions and expert binding controls. V12 sunburst/tree shows clause/rule coverage with counts, not compliance percentage; click nodes opens filtered list. Compare old/new clauses side-by-side, highlight textual changes without implying legal interpretation. Animated tree expansion 150ms, no automatic scrolling; static accessible hierarchy. States: no authorized source, OCR uncertain, edition unknown, conflicting provisions, no applicable clause, search unavailable; explicit "not verified" rather than generated citation.

## Tests and handoff
Fixtures with identical clause number across editions, amendment, exception, scanned table, unknown effective date, denied library, project-specific precedence. Retrieval precision/recall@k against expert-labelled queries; verify every returned locator. Tests ensure unauthorized edition filtered, no clause used until approved and rule version retains old source. Deliver index build, clause parser, binding review UI, retrieval evaluation and licence/access register. Actual code documents, applicability and engineering thresholds remain domain-owner inputs.


---

# S08 | Rule compiler and expert-controlled registry

**Priority:** P1 compiler and rule governance; P0 seeded internal rules. **Owner:** backend / domain expert. **PRD:** §10. Read 00 first.

## Purpose and execution model
Convert verified engineering requirements into small reproducible checks using a constrained DSL. An optional LLM proposes structured rules and fixtures; it never executes generated code or activates a rule. S07 supplies clause and binding context; S05 provides field registry; S09 executes approved rules; S11 tracks dependencies. Internal cross-document rules explicitly say they are not statutory clauses.

Workflow: draft → schema validation → type/unit/operator check → fixture run → expert review → approved → active for a specific project/revision/binding → superseded. Only expert-approved official technical rules can yield code-compliance findings; proposed drafts run in isolated preview and are excluded from official-style exports. Domain expert verifies exact wording, applicability, exceptions, limit, units, tolerance, effective context, severity/action and required inputs. Store immutable rule version and approval; revision creates a new version. P0 rules can be manually authored without LLM.

## DSL and example
Allowlisted AST operators: `eq`, `approx_equal`, `lt/lte/gt/gte`, `between`, `exists`, `all`, `any`, `not`, `sum`, `multiply`, `interval_gap`, `interval_overlap`, `unique_within_scope`, `compare_source_roles`. Operands typed field references, literals, approved policy refs or explicit derivations. No eval, shell, arbitrary Python/SQL, dynamic network calls or unbounded recursion. Validate dimensional compatibility and rounding; evaluate applicability before condition; three-valued logic (true/false/unknown) for missing inputs; exceptions with unknown status yield insufficient evidence. Limit AST depth/size and rows; trace intermediate values. Rule compiler outputs AST and dependency list, not executable LLM code.

```yaml
rule_id: STR-SPAN-001
kind: internal_consistency
version: 1
subject_type: bridge
applicability: {op: eq, left: {field: asset.type}, right: bridge}
required_inputs:
  - {field: structure.span_length_m, role: technical_schedule}
  - {field: structure.span_length_m, role: gad}
condition:
  op: approx_equal
  left: {field: structure.span_length_m, role: technical_schedule}
  right: {field: structure.span_length_m, role: gad}
  tolerance: {policy_ref: approved.span_comparison_tolerance_m}
missing: insufficient_evidence
severity_policy: internal.structure_span_mismatch
suggested_action: Reconcile the span values and confirm the approved design.
clause_ref: null
```
Illustrative internal rule. Compare same span type/index/unit and accepted asset link; multiple competing values without a resolved comparison pair yield unknown. Tolerance must be configured/approved, not guessed. Tests include equal, mismatch, boundary, missing, unit conversion, wrong span type and unknown applicability.

## Owned schema
| Table | Fields and links |
|---|---|
| rules | id PK, rule_key unique within registry, name, domain, kind, owner |
| rule_versions | id PK, rule_id FK, version int, dsl jsonb, dsl_schema_version, clause_id FK?, source_locator?, applicability_ast, policy_refs, content_hash, approval_state |
| rule_dependencies | rule_version_id FK, field_definition_id FK?, clause_id FK?, policy_id FK?, required_source_role?, subject_type; typed references |
| rule_fixtures | id PK, rule_version_id FK, name, input_json, expected_outcome, expected_trace, case_kind |
| rule_test_runs | id PK, rule_version_id FK, interpreter_version, fixture_hash, outcome, results, executed_at |
| rule_approvals | id PK, rule_version_id FK, expert_id, decision, reason, approved_at, approved_hash |
| project_rule_bindings | id PK, revision_id FK, rule_version_id FK, standard_binding_id FK?, enabled, policy_version_id FK, approved_by |
| policy_versions | id PK, policy_key, version, value jsonb, unit?, scope, review_state, approval_evidence |

Unique rule/version and approved hash; activation requires same passing fixture hash and approval. Severity and tolerance policy version independent of extraction confidence. No official rule without verified clause and binding. Track versions of interpreter, field definitions and policies.

## APIs and connections
`POST /rules` {rule_key,kind,dsl,clause_id?}; `POST /rules/:id/versions` {dsl,reason}; `POST /rule-versions/:id/test` {fixtures} → job; `POST /rules/:id/approve` {version_id,decision,reason,expected_hash}; `POST /projects/:id/rule-bindings` {revision_id,version_id,policy_version_id}; `GET /rules?project_id&domain&state`; `GET /rule-versions/:id/dependencies`. Optional `POST /rules/proposals` {clause_id,field_keys} returns draft, never active. Emit `rule.activated`/`rule.superseded` to S11, S09 consumes approved snapshot. S10 references rule version and clause, S12 logs expert decisions.

## UI and motion
`/projects/:id/rules`: list with domain, kind, source clause, version, state, coverage and last test. Rule studio has left exact clause viewer, middle typed condition builder/DSL preview and dependency chips, right test matrix with input, expected, actual, trace, exception/applicability status. Expert approval modal shows diff, hash and policy versions; reason required. V12 clause tree and version history; draft sandbox badge clearly separated from active results. Add optional animated source→condition→test trace on explicit replay; reduced-motion ordered list. Show syntax error at field, missing field, unit mismatch, unresolved source, failed fixture, awaiting approval and superseded version. No direct arbitrary code editor execution.

## Tests and handoff
Reject unknown operator, injection string, excessive nesting, incompatible units, missing tolerance, unapproved clause, unknown applicability and altered hash after approval. Fixture tests deterministic across runs; approval RBAC; new version does not mutate historical checks. Deliver DSL JSON Schema, interpreter/operator reference, rule seed fixtures, expert studio, version migrations and tests. Official IRC/MoRTH rules require actual source and expert review before activation.


---

# S09 | Engineering validation and cross-document consistency

**Priority:** P0 deterministic checks; P1 targeted semantic and technical rules. **Owner:** engineering validation / data backend. **PRD:** §§10–11, 17–18. Read 00 first.

## Purpose and execution
Evaluate approved rules against a frozen revision snapshot; output machine-readable checks, never approval decisions. S05 supplies normalized facts/identity; S06 supplies intervals/graph; S07/S08 supply pinned clause/rule/policy; S10 generates observations; S11 plans incremental reruns. CPU-first SQL, interval algorithms and Decimal arithmetic; selective NLI/LLM only for semantic uncertainty.

1. Create run pinned to revision, source memberships, extraction/identity versions, approved rule set, policy versions and interpreter version. Determine applicable subject set; create explicit not-applicable/not-yet-checked statuses. Snapshot hash prevents mixed revisions. For each rule resolve required facts by role, semantic field, asset, interval, revision and accepted link; missing, ambiguous or untrusted evidence returns insufficient evidence. Targeted extraction (S02–05) may be queued before rerun.
2. Execute deterministic DSL with typed inputs. Numeric comparison uses configured units and tolerance, exact Decimal money and approved rounding. Interval checks sort bounds per alignment/reference/direction; detect gap/overlap/negative length and distinguish intended overlaps via rule exceptions. Entity block joins use IDs/type/chainage candidates; compare matching scope/semantics, not all pairs. For completeness, expected checklist by project/asset and applicability; missing file is distinct from unsupported extraction or unverified value.
3. For narrative contradictions first filter same asset/topic/claim and source roles, then use NLI or local/approved LLM only on relevant spans; output conflicting spans and hypotheses, not definitive failure unless deterministic evidence/verified expert rule supports it. Ambiguous semantics → review/insufficient evidence. No LLM arithmetic or invented clauses.
4. Store outcome `pass|fail|insufficient_evidence|not_applicable|not_yet_checked` plus trace, inputs, diagnostics and execution cost; operational job failure remains separate from engineering result. Every applicable rule-subject instance accounted for; cancellation leaves explicit unexecuted state. S10 consumes fail and actionable insufficient-evidence results; S11 marks stale dependencies.

## Validation catalogue
| Family | Implementation and output |
|---|---|
| VAL-01 input quality | Missing unit, unreadable/ambiguous value, unsupported source; request verification, not technical violation |
| VAL-02 cross-document | Same asset/field from schedule, design chapter, GAD, survey/BOQ where comparable; raw/normalized values, delta, locators |
| VAL-03 chainage | Continuity/gaps/overlaps, out-of-bounds, reversed intervals, duplicate ID and reference system mismatch |
| VAL-04 technical | Approved contextual limits for geometry, cross-section, pavement, drainage/structures; applicability + exceptions + clause |
| VAL-05 BOQ | qty × rate, subtotals, duplicate candidates, comparable rates, units, quantity reconciliation; flagged amount basis |
| VAL-06 completeness | Required source, chapter, field, drawing, calculation and reference; status matrix and expected-vs-available |
| VAL-07 revision | Superseded source/edition, stale result, mismatched revision, duplicated evidence |
| VAL-08 GIS/field | Task target/accuracy/freshness/distance, duplicate photo flag, assignment and evidence status; no fraud-proof claim |
| VAL-09 semantic | Blocked retrieval and NLI hypotheses; exact text spans, human verification |

## Owned schema
| Table | Fields and relationships |
|---|---|
| validation_runs | id PK, revision_id FK, snapshot_hash, rule_set_hash, interpreter_version, mode(full/incremental), state, start/end, counts |
| run_inputs | run_id FK, source_version_id?, extraction_run_id?, identity_version?, policy_version_id?, input_hash; pinned manifest |
| check_results | id PK, run_id FK, rule_version_id FK, subject_type/id, outcome, applicability_state, input_hash, trace jsonb, diagnostics, duration_ms, stale_state |
| check_inputs | check_id FK, fact_id FK, operand_name, role, value_snapshot jsonb; unique check/operand/fact |
| expected_evidence | id PK, revision_id FK, subject_type/id, checklist_version, expected_role/field, applicability_state, status, reason, matched_refs |
| semantic_candidates | id PK, check_id FK?, fact/evidence pair IDs, retrieval_score, model_version, predicted_relation, support_spans, state |
| financial_deltas | id PK, check_id FK, item_id FK, stated_amount num?, computed_amount num?, delta num?, currency, comparable_scope, exposure_type, aggregation_group |

Index run/rule/subject, check outcome, input fact ID (S11 dependency lookup). `unique(run_id,rule_version_id,subject_type,subject_id,comparison_key)` allows multiple distinct field pairs while retry dedupes. Pass not valid for missing or unapproved inputs. Keep historical checks; current snapshot resolves active result.

## API and connections
`POST /projects/:id/validation-runs` {revision_id,rule_ids?,subject_ids?,mode} → 202; `GET /validation-runs/:id` progress by outcome and phase; `GET /projects/:id/checks?revision&outcome&domain&cursor`; `GET /checks/:id` → trace, operands, rule, evidence refs; `GET /projects/:id/completeness?revision&domain`; `GET /projects/:id/cost?revision&group_by`; `POST /checks/:id/request-input-review` {reason}. Emit `check.completed` {check_id,run_id,outcome,subject_id,rule_version_id} and `validation.run_completed`; S10 gate, S14 metrics; S11 dependencies. No automatic closure when rerun passes.

## UI and visualization
Validation panel in overview: actual executed/applicable, pass/fail/unknown/not applicable/not checked, last run, queue progress. `/geometry` profile bands conditional by verified rule/segment; `/cost` disjoint deltas and basis; `/data?view=completeness` asset×checklist heatmap; `/evidence?view=contradictions` source-pair counts and denominator. Click any cell/point opens check detail with selected operands, source locators, rule version and trace; use comparison table for keyboard. Animate real progress and highlight selected differences; no continuously moving compliance values. Show no approved rule, stale result, partial run, missing source, incompatible unit and cancelled states. Distinguish actual compliance fail from internal consistency fail.

## Tests and performance
Synthetic B-07 30 m vs 25 m → fail delta 5 m with approved tolerance <5 m, correct two source IDs; same values equal → pass; missing GAD → unknown; different reference → not comparable; Decimal quantity 3 × 0.1 = 0.3; subtotals exclude duplicates; intentional overlap exception; unapproved code rule excluded; ambiguous semantic contradiction held. Batch SQL/range joins and indexes, cache pinned check input hashes, use worker budgets; benchmark recall/precision, runtime, RAM, semantic call fraction and deterministic repeatability. Deliver interpreter integration, catalogue fixtures, query plans, check APIs/UI and measured report.


---

# S10 | Proof-carrying observations and support verification

**Priority:** P0 structured findings; P1 support gate and impact grouping. **Owner:** backend / domain QA. **PRD:** §§10–11, 13. Read 00 first.

## Purpose and processing
Convert S09 results into review-ready evidence packages with no unsupported assertions. Each published observation is machine-generated and pending officer review. Severity measures possible engineering impact, not confidence; S12 controls decisions. A rejected candidate is visible in diagnostic queue but not a confirmed observation.

1. Select actionable failed or insufficient-evidence checks. Group exact duplicate checks by stable fingerprint (project, subject, rule family, comparison scope, source roles), preserve underlying results. Do not combine unrelated findings. Map category and severity with approved versioned policy, considering applicable rule, effect and exception; unknown impact remains unclassified/pending. Missing evidence is not automatically a critical violation.
2. Build proof before prose: snapshot/revision, subject and chainage reference, rule version/kind/official clause if applicable, comparison inputs with raw and normalized values and units, source evidence IDs and locators, applicability and exception logic, tolerance/rounding, trace and result, severity rationale, proposed action template, evidence/confidence components. Verify all references resolve within snapshot/project; recompute deterministic trace from pinned facts; test semantic equivalence and applicability. Ensure internal consistency checks don't cite imaginary IRC clause.
3. Generate observation text with deterministic template e.g. "Schedule records {value1} {unit}; GAD records {value2} {unit} for {asset}. Difference {delta}; reconcile the approved design." Optional local LLM may paraphrase but cannot alter numbers, sources, severity or add requirement. Parse output and compare factual slots; reject unsupported sentences, use template fallback. Semantic findings require exact spans and human verification; support label fully/partial/not supported and reason. A missing-data observation cites expected checklist and searched sources; does not claim missing from entire submission when coverage partial.
4. Publish only gate-passed or explicitly review-needed evidence-backed observations, with verification state; withheld items remain logged. Attach evidence cards, suggested action and dependency references. S11 handles historical version and potential impact. S12 handles officer override, closure and response; original machine result immutable.

## Example proof (synthetic)
```json
{
  "subject": {"external_id":"B-07","station_m":"12450","reference":"design"},
  "rule_key":"STR-SPAN-001", "rule_version":1, "kind":"internal_consistency",
  "inputs":[{"fact_id":"fact-schedule-demo","raw":"30 m","normalized":"30","unit":"m","evidence_id":"ev-schedule-demo"},{"fact_id":"fact-gad-demo","raw":"25 m","normalized":"25","unit":"m","evidence_id":"ev-gad-demo"}],
  "trace":{"operator":"approx_equal","delta_m":"5","tolerance_policy":"approved.span_comparison_tolerance_m"},
  "outcome":"fail","clause_ref":null,"support":"fully_supported",
  "review_state":"machine_proposed","action":"Reconcile schedule and GAD."
}
```
Illustrative IDs; production uses UUIDs and exact approved tolerance value/version, verified asset match and actual source locations. Never use sample numbers as measured results.

## Owned schema
| Table | Fields and relationships |
|---|---|
| observation_proofs | id PK, check_id FK, revision_id FK, snapshot_hash, rule_version_id FK, policy_version_id FK, trace_hash, immutable proof_json, verified_at |
| proof_evidence | proof_id FK, fact_id FK?, evidence_id FK, role, locator_snapshot, value_snapshot; unique proof/fact/evidence/role |
| observation_candidates | id PK, check_id FK, proof_id FK?, fingerprint, gate_status, support_label, reason, template_version, generation_model? |
| support_verifications | id PK, candidate_id FK, verifier_version, reference_check, recomputation_check, applicability_check, slot_check, support_spans, verdict, diagnostics |
| observations | id PK, check_id FK, proof_id FK, fingerprint, title, text, proposed_severity, severity_policy_version_id FK, severity_rationale, confidence_json, suggested_action, review_state, row_version |
| observation_groups | id PK, revision_id FK, root_candidate_id FK?, group_reason, state; join group_members to observations |

Unique candidate per check/template version; publish idempotently by check + proof version. Keep immutable proof and mutable review state separate; preserve old observation links when superseded. Evidence IDs are authorization checked again on read.

## API and events
`GET /projects/:id/observations?revision&severity&status&asset&cursor`; `GET /observations/:id/proof` → immutable trace, evidence, policy and gate status; `GET /projects/:id/observation-candidates?gate_status`; `POST /observation-candidates/:id/reverify` {reason} → job; `GET /observations/:id/related` → group/dependencies. Consumes S09 `check.completed`; emits `observation.changed` {observation_id,check_id,revision_id,review_state,proposed_severity} to S12/S06/S11/S14. S12 writes decisions through its own API, not proof updates.

## UI / visualization
Observation queue: severity/status filters, category, chainage, asset, revision, evidence count, support label and review state. Proof drawer with top statement and machine-generated label, comparison cards (raw/normalized), two synchronized source panes, exact clause if relevant, tolerance/calculation trace, severity vs confidence, action and affected checks. V06 evidence constellation and V14 audit replay: stepwise source→fact→rule→result→gate→officer, explicit replay button and static ordered list. Withheld/partial candidates accessible to authorized QA, not counted as confirmed failures. Show invalid citation, stale proof, missing/partial evidence, semantic ambiguity, denied source and no official clause as distinct messages. Animate selected difference and trace steps only, 150–250ms transitions.

## Tests and handoff
Tamper fact ID, wrong project, changed source hash, unsupported numerical assertion, invented clause, wrong unit, missing applicability, duplicate candidate and stale revision: gate rejects or holds. Valid proof recomputes from pinned inputs; template contains no unsupported claim; optional paraphrase failure falls back. Measure citation precision/recall, unsupported observations, proof reproducibility, withheld rate and human review agreement. Deliver proof JSON Schema, templates, severity-policy seed (expert-reviewed), gate tests, UI and trace export. Never promise zero hallucination outside measured evaluation.


---

# S11 | Revision intelligence and impact propagation

**Priority:** P1, with revision IDs required from P0. **Owner:** backend / data engineering. **PRD:** §§3, 9–11, 13, 17. Read 00 first.

## Purpose and workflow
Track submitted DPR versions, reuse unchanged extraction safely and revalidate affected checks. Preserve historical evidence and review decisions. Impact graph identifies potential downstream work, not automatic causal conclusions or financial losses.

1. Start candidate revision with parent revision and expected manifest. S01 records new source versions and byte hashes. Compare logical document identity, source role and metadata; classify added/removed/modified/unchanged/replaced. Officer confirms ambiguous rename or deletion. Freeze source membership only after inventory; old revision remains immutable.
2. Fingerprint page/sheet/table/row/drawing region using native content, geometry, rendering context, adapter/config/version and meaningful metadata. Match reordered pages by hash/context; remap locators to new source version, don't reuse stale page labels. For spreadsheets compare formula, cached value, cell/header scope; for drawings compare native elements/revision and calibration; for GIS compare features/CRS/station equations. Produce raw and normalized diff, including unknown generic fields and missing items. Reuse extraction only if fingerprint, semantics and quality profile compatible.
3. Dependency index links source/evidence→fact→identity/asset→rule/operand/check→proof/observation→analytics and task. On changed fact, link, rule, clause, checklist, policy, calibration or revision membership, traverse reverse dependencies with visited set, invalidate affected check keys and snapshot caches. Include previously absent inputs (new evidence can satisfy missingness), not only old fact IDs. Distinguish directly affected vs potentially downstream. Cycles handled without infinite traversal.
4. Plan incremental run with affected rule-subject scopes; reuse valid results via explicit lineage in new revision (do not move historical IDs). Execute S09, S10 proof verification; compare old/new result by logical key. Mark new, persists, potential resolution, reopened, no longer applicable, insufficient evidence and stale. Passing rerun does not close confirmed finding; S12 officer verifies closure. Publish analytics only after consistent snapshot or labelled partial. Periodically compare incremental and full run for correctness.

## Owned schema
| Table | Fields and relationships |
|---|---|
| project_revisions | id PK, parent_revision_id FK?, label, manifest_hash, state, frozen_at?, author_id |
| revision_sources | revision_id FK, source_version_id FK, role, inclusion_state; unique pair |
| revision_diffs | id PK, from_revision_id FK, to_revision_id FK, scope_type, logical_key, before_ref?, after_ref?, change_type, delta_json, locator_map, confidence |
| content_fingerprints | id PK, source_version_id FK, unit_id FK?, region_key, content_hash, context_hash, extractor_config_hash |
| dependency_edges | id PK, input_type/key, output_type/key, revision_id FK, relation, provenance, dependency_kind |
| invalidation_batches | id PK, revision_id FK, trigger_event_id, reason, state, affected_counts |
| invalidated_targets | batch_id FK, target_type/key, reason_path, priority, status; unique batch/target |
| result_lineage | id PK, old_check_id FK?, new_check_id FK?, logical_key, change_class, reuse_reason?, proof_reverified bool |
| impact_links | id PK, observation_id FK, target_type/key, impact_type, evidence/rule_ref, state (confirmed/potential), calculation_ref? |

Index dependency input and reverse output, diff pair/scope, check logical keys, source hash/context. Avoid treating source deletion as proof of engineering resolution. Pin exact rule/field/policy versions to cache keys.

## APIs and integrations
`POST /projects/:id/revisions` {parent_revision_id,label,manifest}; `POST /revisions/:id/freeze` {expected_manifest_hash}; `GET /revisions/:id/diff?against&scope&cursor`; `GET /revisions/:id/impact` → affected checks/assets/observations and reason paths; `POST /revisions/:id/revalidate` {mode,expected_hash} → 202; `GET /observations/:id/lineage`; `GET /projects/:id/revisions`. Consumes `fact.updated`, `identity.changed`, `rule.activated`, `clause.changed`, `table.mapping_changed`, `field.evidence_committed` when relevant; emits `revision.changed`, `check.invalidated`, `revalidation.planned` to S09/S12/S06. S14 records cache hit and incremental equivalence metrics.

## UI and presentation
`/projects/:id/revisions`: version timeline with submitter/date/status; compare selector A/B; top changed source/page/fact counts, reused units, affected checks and new/potentially resolved/reopened observations. Three-pane source tree diff → raw/normalized side-by-side → affected asset/check graph. V10 revision timeline, V11 impact propagation DAG with confirmed vs potential edge style; use Sankey only for verified quantitative conserved flow, otherwise dependency graph. V14 replay shows previous and current proof. Corridor highlights changed station intervals, not entire project. Motion: transition selected revision, highlight changed rows, optional animated dependency traversal on demand; stale data grey label and no silent mixing. States: candidate upload, ambiguous mapping, freeze blocked, invalidating, partial rerun, stale result, no changes, full rerun required, historical read-only.

## Tests and performance
Unchanged file reused; reordered pages map correctly; same text different source role invalidates; formula-only change detected; remove GAD yields unknown not pass; add formerly missing GAD triggers rerun; clause policy changes invalidate; identity split impacts both assets; cycles terminate; old proofs accessible; incremental/full normalized outcomes identical under same snapshot. Benchmark changed pages ratio, reused units, affected checks ratio, full vs incremental wall time and RSS; correctness before speed. Deliver revision/diff engine, dependency registry, cache key spec, impact API/UI and equivalence tests. Downstream quantities/cost are potential unless supported by recalculation.


---

# S12 | Governance review, user access and reporting

**Priority:** P0 review, RBAC, export; P1 advanced governance dashboard and audit replay. **Owner:** product / frontend / backend. **PRD:** §§1–3, 11–14, 16–18. Read 00 first.

## Purpose and user workflow
Serve a professional governance portal for project setup, officer decisions, consultant clarification, expert review, reports and audit trail. The prototype assists NHAI reviewers; it must not claim official affiliation or automated final approval. S10 proposes findings, S12 owns workflow, S13 field assignments; S11 supplies revision state.

Roles: project admin creates projects/members/checklist; uploader/consultant submits revisions and responds but cannot close own finding; reviewing officer assigns/reviews and records reason; domain expert approves rules/technical exceptions; field engineer only assigned task scope; committee/auditor read authorized snapshots; admin cannot silently overwrite history. Server checks organization/project/object/action for every request; frontend hides unauthorized actions but is not security boundary. Use secure identity provider or local demo auth with hashed passwords, HTTPS, session expiry, CSRF where applicable and audit of login/access changes.

Observation lifecycle: machine proposed → needs verification/confirmed/rejected → clarification requested → response received → revalidation → resolved/reopened. Officer checks source and proof, selects action with reason, optionally overrides severity separately from machine severity; request consultant or field evidence; revalidation pass enables closure review, not automatic closure. Reject/override records why. Concurrency check row_version; stale action returns 409 and latest state. Bulk assignment limited to authorized records and per-item audit; bulk closure not default. Committee records separate appraisal decision, not derived from count alone.

## Owned schema
| Table | Fields and relationships |
|---|---|
| organizations / users | id PK, name/display_name, identity_subject, status, role scope; no plaintext secrets |
| projects | id PK, organization_id FK, name, nh_number?, package_code, jurisdiction?, lifecycle, owner_id, config_version |
| project_memberships | project_id FK, user_id FK, role, granted_by, valid_from/to, state; unique active role scope |
| review_assignments | id PK, observation_id FK, assignee_id FK, due_at?, status, row_version |
| review_decisions | id PK, observation_id FK, actor_id, decision, reason, previous_state, next_state, machine_severity_snapshot, override_severity?, expected_row_version, occurred_at |
| clarification_threads | id PK, observation_id FK, requester_id, assigned_consultant_id?, question, status, due_at?, row_version |
| clarification_responses | id PK, thread_id FK, author_id, text, evidence_refs, source_revision_id FK?, submitted_at |
| appraisal_records | id PK, project_id FK, revision_id FK, committee_actor_id, decision, reason, signed_reference?, state |
| audit_events | id PK, actor_id, action, target_type/id, before/after jsonb, reason, trace_id, occurred_at, integrity_hash?; append only |
| export_jobs / exports | job(id,revision_id,filter_snapshot,requested_by,format,state); export(id,job_id FK,object_key,sha256,manifest,expires_at?) |

Review decisions and current observation state update in one transaction with audit/outbox. S10 owns immutable proof and machine severity. S11 old versions remain accessible. Audit restricted to authorized roles; log minimal sensitive payload. Define retention and deletion with project owner, preserve legally required records.

## APIs and integration
`POST /projects` {name,package,nh_number}; `GET /projects/:id`; `POST /projects/:id/memberships` {user_id,role}; `POST /observations/:id/decisions` {decision,reason,override_severity?,row_version}; `POST /observations/:id/assignments` {assignee_id,due_at}; `POST /observations/:id/clarifications` {question,assignee_id}; `POST /clarifications/:id/responses` {text,evidence_refs,revision_id?}; `POST /projects/:id/exports` {revision_id,filters,format,include_evidence}; `GET /exports/:id` authorized status/download; `GET /projects/:id/audit?target&cursor`; `GET /projects/:id/events` SSE. Emit `review.changed`, `clarification.created`, `export.completed` and notify S11 on accepted data/identity correction. S13 task API invoked from observation detail.

## UI and visual presentation
`/login`, `/projects`, `/overview`, `/observations`, `/reports`, `/admin`. Portfolio shows only assigned packages, latest revision, review workload and evidence/check coverage. Overview V01 executive scorecard uses confirmed vs machine-proposed counts, executed/applicable denominator, unknowns, source inventory, task pending status, revision and timestamp. Optional scroll narrative: corridor draw → extraction assembly → geometry/cost → proof replay → field evidence receipt; real data, skip controls and reduced motion. Operational workspace has direct nav, no forced animation. Queue with virtualized rows and filter chips, assignments/due dates, proof drawer (S10), decision action bar, activity timeline and consultant response. V14 audit replay. Reports preview includes exact filter/revision, cover/summary, unresolved/missing evidence, machine findings vs officer decisions, technical reference and evidence manifest; no unsupported savings or approval claims. Export CSV for rows, printable PDF/DOCX as supported, authorized evidence bundle only if licence/permission allows. Admin: users/roles, policy settings, audit and S14 health.

States: no projects, access denied, partially processed, revision stale, conflicting row version, export queued/failed/ready, pending consultant response, no verified clause, unavailable source, network offline read-only; explicit retry and support reference. Keyboard dialogs with focus return, text severity/icon, accessible charts/table alternatives. Desktop 12-col, tablet condensed, mobile responsive review read-only or selected actions, field capture separate. Motion 120–250ms transition, no moving KPI counts during decision.

## Tests and delivery
Cross-project access denied at API/object and export; consultant cannot approve own finding; field engineer cannot view unrelated task; stale row returns 409; override reason mandatory; machine severity preserved; pass rerun not automatic close; audit event and state atomic; export uses pinned filter and revision and includes unknowns; SSE resume and polling; keyboard navigation and reduced motion. Deliver permission matrix, governance state machine, reports templates, accessibility tests and end-to-end demo. GIGW/WCAG targets require actual evaluation, no certification implied.


---

# S13 | Mobile field inspection, geolocation and evidence capture

**Priority:** mandatory product addition, P0 linked demonstration; P1 offline resilience and location review. **Owner:** mobile/PWA, GIS, backend and security. **PRD:** §§2–3, 9, 15–18. Read 00 first. Field evidence is a proposed enhancement, not an explicit NHAI notice deliverable.

## Purpose and field workflow
Mobile web/PWA shares authenticated backend and database with desktop. An officer assigns a location to an engineer and requests photos for a specific asset, observation or site inspection. Location-tagged uploads are reviewable evidence, not automatic proof of construction compliance or authenticity. Capture only with consent; no continuous/background tracking.

1. Desktop officer opens corridor/observation, selects asset and verified coordinates (S06 station-to-point or explicitly reviewed target), sets requested views/checklist, assignee, due date, radius/accuracy/freshness policy, reason and optional safe access notes. Confirm target and CRS. If only chainage is available, require officer-supplied verified target for location-bound task; otherwise task labelled location-unverified. Target revisions are immutable for existing submissions.
2. Mobile sign-in → assigned tasks map/list → task detail with asset, chainage, target, requested evidence, due date, source preview and offline status. Browser geolocation requested on user action over HTTPS; permission denied/manual exception accessible. Read reported latitude/longitude, accuracy, device timestamp and freshness; do not estimate from IP. Show distance and uncertainty; client result provisional, server authoritative.
3. Capture camera (`input type=file accept=image/* capture=environment` where supported) or authorized gallery selection with origin label; preview, retake, notes, category, optional annotation as derivative (never modify original), request location consent and bind capture/session metadata. Enforce bounded file size/count/type; compress thumbnail separately, keep original private if policy permits. EXIF optional and untrusted. No photographing while driving or entering unsafe restricted areas.
4. Offline: service worker caches app shell and minimal authorized task data; IndexedDB outbox stores pending image blobs and metadata with client UUID/hash, size limits and visible pending count. On reconnect while app open or explicit retry, upload chunks, finalize idempotently. Background sync optional, not guaranteed. If offline login/authorization expires, retain pending item encrypted where feasible under device policy, require reauthentication; logout prompts about pending data and clears private caches according to policy. Never say synced until server acknowledges commit.
5. Server authenticates current assignee/task, validates metadata, SHA-256, MIME and object bytes; recalculates geofence and freshness using task policy snapshot, stores original and derivative, duplicate-image hash flag, receipt time and uncertainty. A capture may be within/outside/uncertain/unverified; exceptions with reason retained subject to policy. Upload success means pending review, not verified. Commit evidence+event atomically; desktop updates via SSE/poll. Officer reviews map, source task, images and flags, approves/rejects/requests recapture with reason. Task lifecycle assigned→in progress→submitted→verified/rejected→closed; observation remains separate.

## Geofence and location algorithm
Use verified target WGS84 point, PostGIS geography distance in metres or suitable metric projection; validate lat/lon, reported accuracy nonnegative, freshness and capture time. Example demo-only policy radius R=100 m, max accuracy A=30 m, fresh fix ≤60 seconds at capture. If fix missing/stale/denied/accuracy>A → unverified; else distance d and accuracy a: within if d+a ≤ R; outside if d−a > R; otherwise uncertain. At d=80,a=10 → within; d=120,a=10 → outside; d=95,a=10 → uncertain. Accuracy is device-reported, not guaranteed error bound. Offline receipt may be hours later; compare location fix to capture time, flag delayed receipt separately; timestamps can be spoofed. No fraud-proof location claim; duplicate hash, inconsistent EXIF or unusual time/location are review flags, not conclusive fraud. Policy may block normal completion outside radius while allowing exception submission; never fabricate GPS. Server stores computed result and policy version.

## Owned schema
| Table | Fields and relationships |
|---|---|
| field_tasks | id PK, revision_id FK, asset_id FK?, observation_id FK?, assignee_id FK, requested_by FK, title, instructions, checklist jsonb, due_at?, status, row_version |
| field_task_targets | id PK, task_id FK, target_version, geom geometry(Point,4326)?, alignment_id FK?, station_m?, geometry_source_evidence_id?, verified_by?, location_state, policy_version, radius_m num, max_accuracy_m num, max_fix_age_s int |
| capture_sessions | id PK, task_id FK, target_id FK, user_id FK, client_session_id UUID, consent_version, consent_at, client_created_at, state |
| field_uploads | id PK, capture_session_id FK, client_evidence_id UUID, expected_sha256, expected_bytes, staging_key, state, expiry; unique task/client evidence ID |
| field_evidence | id PK, task_id FK, capture_session_id FK, target_id FK, asset_id FK?, original_object_key, sha256, MIME, width/height, captured_at, received_at, fix_at?, observed_point geometry(Point,4326)?, accuracy_m?, computed_distance_m?, location_status, capture_origin, notes, review_state |
| field_derivatives | id PK, evidence_id FK, kind(thumbnail/annotation), object_key, sha256, transform_json |
| field_evidence_flags | id PK, evidence_id FK, type, details, state |
| field_reviews | id PK, evidence_id FK, reviewer_id FK, decision, reason, prior_state, occurred_at |

Unique task/client evidence ID ensures retry once; hash duplicate flag within authorized scope rather than silently discarding legitimate repeated photos. Index task/assignee/status, evidence/task/time, GiST target/observed point. Original field photo joins S06 evidence graph as source-linked media; canonical DPR fact not overwritten. Private object URLs short-lived, task authorization checked. Location history limited to explicit capture; retention, export redaction and consent policy approved by owner.

## APIs and events
`POST /projects/:id/field-tasks` {asset_id?,observation_id?,target:{lat,lon,source_ref},assignee_id,checklist,policy,due_at}; `GET /field/tasks?status&cursor` assigned only; `GET /field/tasks/:id` includes target/version; `POST /field/tasks/:id/capture-sessions` {client_session_id,target_version,consent_version}; `POST /field/tasks/:id/evidence` initialize {client_evidence_id,sha256,bytes,mime,metadata} → upload instructions; `PUT /field/uploads/:id/parts/:n`; `POST /field/uploads/:id/complete` {sha256,parts,metadata} → committed evidence/location state; `POST /field/evidence/:id/review` {decision,reason,row_version}; `GET /projects/:id/field-tasks`; `GET /field/tasks/:id/evidence`. Final metadata example `{"captured_at":"2026-12-02T11:30:00Z","fix_at":"2026-12-02T11:29:50Z","lat":21.0,"lon":79.0,"accuracy_m":12,"origin":"camera","notes":"Illustrative fixture"}`; coordinates are synthetic, not a real assigned location. Idempotent completion and reauthorization. Emit `field.evidence_committed` {task_id,evidence_id,asset_id,location_status,review_state} only after commit; S06 graph, S12 queue, S09 optional location check. `field.review_changed` updates task status and analytics. No database access from PWA.

## UI specification and motion
| Mobile screen | Content and interaction |
|---|---|
| Sign-in / permissions | Role/project context, privacy notice, explicit location request only when needed; offline sign-in restrictions |
| My tasks | Assigned list/map, due date, status, distance only if consent, search, refresh, offline cached indicator |
| Task detail | Asset/chainage, target map or schematic, requested photo checklist, source preview, instructions, contact, target verification |
| Location check | Accuracy circle, target radius, distance, last fix, within/outside/uncertain/unverified with text; refresh or exception |
| Capture / preview | Camera/gallery, retake, multiple photos, image size, notes/annotation, location consent, submit; no surprise background capture |
| Outbox | Pending/uploading/failed/synced, progress bytes, retry/cancel before commit, storage warnings, server receipt ID |
| History | Submitted images, server location status, officer decision/comments, recapture action |

Desktop `/projects/:id/field`: V13 field map/gallery, target and observed marker, accuracy circle and radius, task table, geofence filters, thumbnails and image comparison, metadata and review drawer; click observation jumps to linked task. Counts assigned/submitted/pending/verified/unverified separated. On actual committed event, show subtle new-photo highlight and status toast (no fake event). Mobile micro-motion 120–180ms, no parallax in camera or map, static low-bandwidth list, responsive touch targets and reduced-motion preference. Permission denied, unsupported camera, missing GPS, poor accuracy, outside fence, offline, upload interrupted, storage full, target changed, auth expired, duplicate and rejected states explicitly designed. Browser capture/gallery behavior varies; verify on Android and iOS devices.

## Security, acceptance and deployment
HTTPS, secure auth, scope checks, private photos, content sniffing, bounded uploads and metadata, signed URLs, CSRF as applicable, no public sample data. Test inside/outside/uncertain examples, stale fix, denied GPS, no target, offline capture, app reload, retry duplicate, changed target/assignee, cross-project upload denied, wrong hash, large file, desktop SSE update, officer reject/recapture and no auto closure. Demonstrate with authorized real location or clearly labelled synthetic target; never claim simulated location is field verification. Measure upload latency and retry recovery, one committed record per idempotency key, sync correctness, browser compatibility and geofence classification. Deliver PWA manifest/service worker/outbox, API, PostGIS distance tests, desktop field workflow, privacy notice, offline/device QA and demo setup. Production fraud prevention and location retention need governance approval.


---

# S14 | Evaluation, performance, operations and deployment

**Priority:** P0 observability and evaluation; P1 reproducible ablation and incremental benchmarks. **Owner:** QA / platform / ML evaluation. **PRD:** §§17–20. Read 00 first.

## Purpose and workflow
Provide reliable execution, resource budgets, reproducible performance/accuracy assessment, security controls and operational visibility for all services. No invented benchmark results. Target 8-core CPU/16GB RAM, optional GPU; actual sample format distribution and hardware must be disclosed. Use local/private processing, restricted sample data per notice.

1. Persist jobs with idempotency key, trace, dependency, priority, lease, attempt and bounded retries. Worker acquires lease atomically, heartbeats and stages results; publish committed results and outbox only after validation. Lease expiry requeues safe work, retries transient failures with exponential backoff and jitter; permanent unsupported/corrupt inputs enter explicit issue queue. Cancellation stops new batches and leaves partial states; no false completion. Separate CPU/OCR/VLM worker quotas, lazily load models, cap image pixels/concurrency/time. Model registry pins versions, hashes, licence and hardware. No cloud AI unless authorized; disabled model falls back to review.
2. Instrument every stage with trace ID, start/end, CPU/RSS, bytes/pages/crops, cache hit, inference tier, token/model calls where relevant, error codes and outcome counts. Aggregate p50/p95, not only averages; avoid logging source text or personal coordinates. Health checks API/database/object store/worker, queue lag, storage quota, backup and restore. Transactional outbox delivery replay safe; SSE event retention/cursor fallback. Analytics snapshots have revision and generation timestamp.
3. Create labelled evaluation subset using authorized sample; split by document/project or template to avoid leakage. Manually verify numerical fields, row/cell locators, entity links, rule outcomes and observation citations; record reviewer disagreement and adjudication. Inject controlled errors into copies only: chainage shift, span mismatch, missing GAD, duplicate BOQ, arithmetic/unit errors, clause edition, degraded scan, ambiguous identity. Include clean controls and natural errors; report injected vs natural separately. Keep evaluation files private; synthetic fixtures shareable only when independent.
4. Compare baseline (defined heavy-all-pages processing with same tasks) vs native-only, adaptive router, vector-first, candidate blocking, caching and incremental run. Measure accuracy/coverage trade-offs, throughput, wall time, memory, heavy inference share and resource cost. Compare full vs incremental result equality on identical snapshot. Report hardware, versions, corpus mix, repetitions, warm/cold caches and exclusions; target metrics are not achieved until measured.

## Metrics and definitions
| Metric | Definition / proposed acceptance target |
|---|---|
| Field exact accuracy | correct normalized fields / labelled fields; report missing and unit mismatch, target ≥95% on representative set |
| Discrepancy precision / recall | TP/(TP+FP), TP/(TP+FN) against adjudicated truth; proposed ≥95% precision, ≥90% injected recall |
| Citation precision / recall | valid supporting references / supplied references; recovered required evidence / labelled required evidence; precision target ≥98% |
| Unsupported observations | count unsupported published assertions in reviewed set; target 0 in set, no guarantee beyond set |
| Coverage | inventory registered/expected, attempted units/eligible, mandatory fields verified/applicable, executed checks/applicable; report unknown separately |
| Linkage | accepted correct links/accepted; correct found/labelled; ambiguity rate and false merges |
| Drawings | dimension exact match, region/association precision/recall; detector mAP only if labelled region benchmark appropriate |
| Performance | proposed ≥3× speedup vs defined baseline; ≤12GB peak whole-process memory; ≤15% heavy inference on eligible representative units where accuracy retained |
| UX | p95 common query ≤2s reference 3,000-page project; LCP ≤2.5s defined profile; accessibility tests, no duplicate mobile commit |
| Revision | incremental vs full result equivalence; changed/reused units and rerun time; deterministic checks repeatable 100% on same pinned inputs |

Report denominators, sample size and uncertainty, count withheld/abstained checks separately. Do not exclude failures to inflate precision/recall. If no labelled cases, metric unavailable, not zero or 100%.

## Owned schema
| Table | Fields and relationships |
|---|---|
| jobs | id PK, project_id FK?, kind, payload_version, payload, state, priority, idempotency_key, dependency_ids, attempt, max_attempts, lease_until, worker_id?, trace_id, error_code?, progress_counts |
| job_attempts | id PK, job_id FK, worker_id, started/ended_at, result, elapsed_ms, resource_usage, diagnostic_ref |
| outbox / consumer_receipts | event(id PK,type,schema_version,payload,publish_state,trace_id); receipt(consumer,event_id,processed_at) unique pair |
| model_registry | id PK, model_key/version, content_hash, licence, hardware_profile, quantization, config, state, eval_report_id? |
| metrics_samples | id PK, project_id?, run_id?, service_id, metric_key, value num, unit, labels jsonb, observed_at; retention policy |
| evaluation_datasets | id PK, name, dataset_hash, authorized_scope, split_manifest_ref, label_schema_version, access_policy |
| evaluation_cases | id PK, dataset_id FK, source_ref, expected_json, error_type, natural_or_injected, reviewer_state |
| benchmark_runs | id PK, dataset_id FK, variant, commit_hash, hardware, config/model/rule hashes, cache_state, start/end, status |
| evaluation_results | id PK, benchmark_run_id FK, case_id FK, prediction_ref, outcome, metric_components, reviewer_notes |
| system_checks / backup_runs | id PK, component, status, checked_at, diagnostic; backup object/hash, restore_verified_at? |

Metrics may be aggregated for retention; raw source text not in logs. Pin benchmark inputs and artifacts. Use access-controlled evaluation and admin scopes, not arbitrary downloadable logs.

## API and integrations
`GET /jobs/:id` counts/status; `POST /jobs/:id/cancel` / `retry` authorized with reason; `GET /admin/health` component states; `GET /admin/metrics?service&range`; `GET /admin/models`; `POST /admin/benchmarks` {dataset_id,variant,config}; `GET /admin/benchmarks/:id` metrics with denominators; `GET /projects/:id/evaluation?revision`; health/readiness endpoints minimal public info; sensitive diagnostics protected. Receives all service job/events, records stage metrics and errors. Emits `job.progress`, `job.failed`, `benchmark.completed`, `system.degraded`; S12 admin/overview subscribe; no synthetic progress. S11 supplies full/incremental comparison.

## UI and motion
`/admin`: pipeline swimlane with queue/running/partial/failed counts and actual throughput; worker memory/CPU line charts, heavy model invocation split, latency percentiles, cache hit and storage, model version/licence matrix, job detail with trace/retry/cancel and sanitized diagnostics. Evaluation view: confusion matrix, per-domain field/linkage/citation metrics, error taxonomy, measured baseline vs adaptive bars, accuracy-vs-latency scatter, revision equivalence and mobile device test matrix. Click metric opens underlying authorized cases; raw denominator and hardware shown. Show unmeasured target as target, not achieved; empty benchmark, failed run, degraded service, stale cache, worker offline, unsupported model, redacted log. Use SSE actual changes and 150ms transitions; no looping decorative motion; accessible tables and reduced motion. Benchmark export includes config/version and limitations.

## Deployment and acceptance
Docker Compose or equivalent: API, Postgres/PostGIS, bounded worker(s), private volume/object store and frontend; same host/network reachable by mobile via approved HTTPS; optional GPU worker; no Kubernetes/Redis mandatory. `.env.example` without secrets, migrations, seed synthetic fixture, setup scripts, lockfiles, licence inventory, backup/restore runbook. Authentication/project RBAC, rate limits, signed object links, archive limits, secure conversion, sandboxed DSL, prompt injection defenses, no public sample redistribution; test unauthorized object access, malicious ZIP/macro, job replay, lease expiry, cancellation, failed publish, backup/restore, resource cap, no sensitive logs. Deliver evaluation report (actual results only), ablation notebook/script, fixture manifest, operational dashboard, deployment guide and known limitations. Hackathon submission requires actual cross-document working PoC, concept note, sample evidence-backed discrepancies, documentation and source code; full production certification excluded.
