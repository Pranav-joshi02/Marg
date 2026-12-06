# MARG | Product Requirements Document

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**Multi-source Audit and Road Governance**

Highway DPR intelligence, engineering validation and geospatial field evidence platform

**Version:** 1.0 · Proposed product baseline · 2 December 2026

**Audience:** Product, engineering, GIS, AI/ML, design, QA and highway-domain reviewers

**Scope:** P0 + P1 functionality from the design discussion, plus a linked mobile web/PWA field-evidence module. Built for the NHAI Innovation Hackathon 8.0 prototype; production readiness is a separate milestone.

**Product thesis:** Reconstruct the project as an evidence-linked highway model rather than a collection of searchable documents. Extract once, normalize once, validate repeatedly, and show the officer exactly what supports each result.

**Primary deliverables:** Working cross-document validation prototype; officer portal; mobile field-evidence capture; source code; concept note; sample findings; technical and evaluation documentation.

**Decision status:** Requirements below are proposed unless explicitly attributed to the NHAI notice. All numerical performance, confidence, location and severity settings are initial design targets, not achieved benchmarks or approved engineering standards.

**Source:** NHAI Public Notice (Hackathon 8.0), supplied by the user, pp. 1–3. Sample DPR archive has not been inspected. All sample-data adapter mappings and actual IRC/MoRTH clause rules remain subject to verification.

---
## 01 | Product goals and release scope

### Problem and success criteria
NHAI identifies DPRs spanning thousands of pages, sample-based manual review, variable observation quality, evolving code references, and arithmetic/quantity inconsistencies discovered late. The solution must support extraction, technical validation, schedule validation, completeness/consistency and evidence-linked observations. Machine-generated findings assist rather than replace appraisal experts. [Notice pp. 1–2]

| ID | Product outcome | Definition of success |
|---|---|---|
| G1 | Universal evidence inventory | Every accepted source and extracted block, cell, figure, coordinate and attachment is registered; unreadable or unsupported items explicitly surfaced. |
| G2 | Reliable engineering checks | Reproducible cross-document comparisons and verified technical rules; unknown inputs never yield a pass. |
| G3 | Traceable observations | Source, page/row/region, raw and normalized values, applicable requirement, computation, severity and recommended action visible. |
| G4 | Professional governance experience | Corridor-linked, accessible, filterable data exploration and an officer-controlled review lifecycle. |
| G5 | Field-to-office connection | Location-tagged mobile images linked to assignments, highway assets and findings, reviewable on desktop. |
| G6 | Lightweight operations | CPU-first extraction, selective model inference, revision reuse and measurable resource consumption. |

### Release priorities
- **P0 – functional core:** secure project/workspace, source inventory and provenance, native schedule/BOQ extraction, chainage/entity resolution, deterministic validation, completeness, proof-carrying observations, corridor view, split evidence viewer, officer review and exports.
- **P1 – competitive scope:** vector-first GAD, adaptive OCR/vision, clause knowledge base and rule compiler, targeted RAG, multi-parser verification, revision diff and selective revalidation, impact propagation, geometry X-ray, financial analytics, evidence matrix and advanced graph views. Mobile PWA, location assignments and image sync are mandatory additions to the intended release.
- **P2 – explicitly excluded:** full engineering-grade BIM/digital twin, automated final approval, autonomous structural certification, model training at scale, nationwide deployment and formal production accreditation. Optional parameterized 3D views may be used without asserting engineering-grade reconstruction.
- **Hackathon gate:** deliver actual schedule-vs-document validation on provided sample data; if time is insufficient, visibly mark incomplete P1 adapters and demonstrate only verified functionality. Do not simulate live results as genuine findings.

---
## 02 | Users, permissions and governance workflow

| Role | Capabilities | Restrictions |
|---|---|---|
| Project administrator | Create packages, manage access, configure evidence checklist and retention, monitor jobs | Cannot silently change approved evidence or bypass audit history |
| DPR consultant / uploader | Submit documents and revisions, view assigned findings, respond with evidence | Cannot approve rules or close own findings |
| Reviewing officer | Inspect sources, confirm/reject observations, request clarification, assign field tasks | Must provide reason for overrides; no automatic final approval |
| Domain expert | Approve clause mappings and rules, adjudicate technical disputes | Only authorized domains/projects; approval is version-specific |
| Field engineer | View assigned locations, capture photos, submit notes and sync | Cannot edit DPR facts or approve observations |
| Committee / decision maker | Review consolidated findings, status, signed-off reports | Read-only by default; decisions recorded separately |
| Auditor | Inspect immutable event and evidence history, export authorized records | No edits or cross-project access |

### Primary user journeys
1. Administrator creates project and package; configures alignment, chainage reference and expected submission manifest; assigns officer.
2. Uploader submits files/folders; portal shows inventory, extraction progress, warnings and revision lineage.
3. Engine extracts facts, resolves assets, evaluates applicable rules and builds proofs; officer reviews unresolved extraction and identity candidates.
4. Officer explores corridor, severity and coverage; opens observation with side-by-side source evidence; confirms, rejects or requests clarification.
5. Officer creates a field task at a known location or chainage; assigned field engineer opens mobile route, captures and submits geotagged evidence; desktop receives pending evidence.
6. Consultant uploads revised source; engine recomputes affected checks, marks changes; officer reviews closure and produces an appraisal pack.

### Workflow states
Project: Draft → Uploaded → Indexing → Extracting → Validating → Review ready / Partial / Failed → Under review → Archived. Observation: Machine proposed → Needs verification / Confirmed / Rejected → Clarification requested → Response received → Revalidation → Resolved / Reopened. Field task: Draft → Assigned → In progress → Submitted → Verified / Rejected → Closed. Every transition logs actor, timestamp, reason and prior state. Machine severity and officer override are separate fields.

---
## 03 | System architecture and service contracts

**Flow:** Upload gateway → immutable file store → adapter/router → evidence blocks → canonical facts → entity resolution / highway graph → rules + targeted retrieval → validation proofs → officer review → exports. Mobile PWA → secure API → field evidence → same graph, findings and task store. New evidence and revisions emit dependency invalidations.

| Service | Responsibilities and output |
|---|---|
| S01 Intake & registry | MIME sniffing, manifest, checksum, safety checks, revision links, document inventory |
| S02 Layout / OCR | Page geometry, reading order, blocks, confidence, native extraction and selective OCR |
| S03 Table & BOQ | Row/column/span cells, header lineage, formulas, units, totals, spreadsheet coordinates |
| S04 Drawing intelligence | CAD/vector extraction, title blocks, dimension associations, crops and targeted OCR/VLM |
| S05 Normalization & identity | Typed facts, unit/chainage mapping, candidate links, ambiguous identity queue |
| S06 Evidence graph & GIS | Assets, claims, relationships, geospatial and linear indexing, source lineage |
| S07 Clause knowledge | Source edition, effective dates, applicability, lexical/semantic search, clause links |
| S08 Rule compiler | Restricted DSL, expert approval, fixtures, rule version and dependency registration |
| S09 Validation | SQL, Decimal, interval checks, consistency, optional NLI/LLM exceptions, missingness |
| S10 Observation & support gate | Structured proofs, severity policy, confidence, evidence validation, template generation |
| S11 Revision & impact | Hash reuse, diff, stale-result invalidation, dependency/impact graph |
| S12 Review / reporting | RBAC, assignment, officer decisions, exports, audit events |
| S13 Field & GIS capture | Tasks, consent, coordinates, geofence, photo storage, offline sync and review |
| S14 Evaluation & operations | Metrics, trace IDs, model/rule registry, health, benchmarking and QA |

### Deployment decision
Modular Python/FastAPI backend with separate bounded worker processes; React/TypeScript web and mobile routes. One authoritative transactional store (PostgreSQL + PostGIS for shared deployment, SQLite for strictly single-user local mode). DuckDB/Parquet for analytical snapshots and vectorized checks, not concurrent officer transactions. File/object storage for original bytes and derivatives. Same API for desktop and mobile; never expose the database directly to browsers. Use a persisted jobs table and worker leases rather than a distributed microservice platform initially.

---
## 04 | Universal document compatibility

**Requirement DOC-01:** detect format by content and declared extension; inventory nested attachments, file revisions, original paths and checksum. Upload mixed folders, individual files or bounded ZIP archives. Keep originals immutable. Assign statuses Accepted / Parsed / Partial / Unsupported / Quarantined / Failed. Never silently skip a file.

| Source | Target adapter and extraction behavior |
|---|---|
| PDF, PDF/A, scanned PDF | Native text/vector extraction first; layout, reading order, tables, OCR for selected pages; encrypted files require authorized password. |
| DOCX, ODT, DOC | Paragraphs, lists, headers, footnotes, tables, images; legacy formats via isolated conversion, preserve original and conversion link. |
| XLSX, XLSM, XLS, ODS | All sheets, hidden sheets flagged, merged cells, values/formulas, units, comments; never execute macros; cached formula results labelled. |
| CSV, TSV, TXT, JSON, XML | Encoding and delimiter detection; typed rows/fields; preserve source row and JSON/XML path. |
| PPTX, PPT | Slide text, tables, figures and notes where available; isolated legacy conversion. |
| PNG, JPEG, TIFF, BMP, WebP | EXIF where permitted, multipage TIFF, OCR, region crops and image metadata. |
| DXF, SVG, vector PDF | Layers, paths, native labels, blocks, dimensions, title block; coordinate systems and drawing units retained. |
| DWG, DGN, IFC, LandXML | Conditional adapter/authorized conversion; record version, conversion fidelity and unsupported features. No unsupported native promise. |
| KML/KMZ, GeoJSON, GPX, SHP, GeoPackage | Points/lines/polygons, CRS, geometry, properties and route metadata; shapefile sidecars bundled; invalid geometry flagged. |
| GeoTIFF, survey XYZ/point files | Raster bounds/CRS, elevation/point metadata, configurable survey-column schema; sampled/tiling views for large rasters. |
| LAS/LAZ, specialized survey formats | Extension interface and metadata inventory; detailed extraction conditional on available libraries and actual dataset. |
| ZIP / nested attachments | Bounded recursive unpack, reject traversal, oversized or suspicious content; maintain container lineage. |
| Web links / standards references | Explicit approved source import, snapshot/version and access rights; no uncontrolled crawling or external upload. |

**DOC-02:** adapter contract `probe → inventory → extract → normalize → quality_report`. Outputs evidence blocks, facts, diagnostics and resource usage; unknown formats remain visible and support authorized manual mapping or conversion. New adapters use fixtures and schema tests. P0 prioritizes PDF, scanned PDF, spreadsheets, CSV and images; P1 adds vector GAD and GIS, then actual supplied format adapters. All listed format types are design targets, not tested compatibility claims.

---
## 05 | Extraction pipeline and adaptive inference

### FR-EXT-01: universal capture contract
Preserve source bytes, document/page metadata, every detected text block, paragraph, list, title, table cell, formula, figure, caption, drawing region and GIS feature with stable IDs. Record page/slide/sheet/row/column/layer and bounding polygon when available. For non-paginated sources retain record or object paths. Raw content remains discoverable even before semantic mapping. Unreadable regions and extraction failures are explicitly logged.

### FR-EXT-02: progressive routing
- L0 native extraction: pypdfium2/PyMuPDF (licence review), pdfplumber, openpyxl, python-docx, ezdxf and geospatial adapters. Use text/vector coverage and page type detection.
- L1 OpenCV: deskew, orientation, lines, grid detection, region segmentation, title-block localization; render only needed regions.
- L2 specialized ML: Docling/TableFormer where native extraction fails; PaddleOCR/mobile OCR, ONNX where supported; batch similar crops, limit DPI and memory.
- L3 multimodal model: ambiguous labels, nested tables or drawing crops only; constrained structured output and evidence coordinates; local/approved deployment only.
- L4 human queue: unresolved or safety-relevant values, contradictory parser outputs, ambiguous asset matches and unverified drawing scales. Never force a guess.

### FR-EXT-03: table and schedule fidelity
Detect repeated headers, split tables across pages, merged cells, subtotals, footnotes, ditto marks, units and hierarchical items. Preserve original cells alongside inferred headers and normalized values. Detect ambiguous row association and prevent automatic propagation of unverified merged values. For BOQ arithmetic use Decimal with approved rounding policy. Recompute only allowlisted formulas; do not evaluate macros or external workbook links.

### FR-EXT-04: drawings and GADs
Use CAD/dimension entities and PDF paths before raster CV. Extract drawing number, revision, scale, chainage, views, labels, units, dimension arrows and extensions, span configurations and cross-section annotations. Spatially associate labels with geometry; capture region, association confidence and alternatives. Crop uncertain labels at higher DPI and run independent OCR when required. Never infer engineering dimensions from pixels without calibration; schematic drawings may not be to scale.

### FR-EXT-05: quality and provenance
Persist extractor/model/version, parameter configuration, run ID, confidence and diagnostics. Multi-parser consensus on uncertain/high-impact fields; agreement is not proof. Confidence calibrated against labelled samples. Retry bounded failures; manual correction creates a new derived fact and retains original evidence. Unknown fields become generic facts rather than disappearing.

---
## 06 | Canonical data model and completeness guarantee

### Core entities
| Entity | Required attributes / relationships |
|---|---|
| Project / package / alignment | IDs, name, NH number if known, corridor bounds, reference systems, revision, jurisdiction, owner, lifecycle |
| SourceDocument / SourceVersion | ID, project, original path, MIME, bytes, SHA-256, source role, revision, upload time, parser status, supersession |
| EvidenceBlock | ID, source version, locator, bbox/polygon, raw content or media URI, type, extraction run, confidence |
| Asset / Segment | ID, type, external aliases, alignment, start/end chainage, direction/carriageway, geometry and geometry provenance |
| Fact / Claim | ID, asset or project scope, canonical field key, raw value, typed value, original/canonical unit, uncertainty, evidence IDs, source revision, status |
| FieldDefinition | Key, label, category, data type, unit dimension, applicable entity types, visualization type, synonyms, sensitivity, constraints |
| Relationship | From/to entity IDs, type, evidence, confidence, reviewer state; e.g. describes, supports, conflicts, depends_on, located_at |
| Rule / Clause / CheckRun | Version, official locator, applicability, required facts, operator, thresholds, exceptions, approval, input/output snapshot |
| Observation / Proof | Rule/check ID, compared fact IDs, evidence refs, result, trace, severity, action, workflow, reviewer decision |
| FieldTask / FieldEvidence | Assigned asset/observation, target geography, radius policy, uploader, capture location, timestamps, image hashes, notes, review status |
| Job / AuditEvent | Trace ID, actor, version, state, time, diagnostic, affected entity IDs, before/after values |

### Every data point must remain accessible
**FR-DATA-01:** recognized facts map to typed field definitions; unrecognized keys use an extensible namespace with source label, type and original value. Arrays, nested structures, images and attachments remain first-class records. Preserve conflicting claims separately; never overwrite one source with another. Track states Extracted / Verified / Ambiguous / Missing / Unreadable / Not applicable / Superseded.

**FR-DATA-02:** automatic coverage ledger counts accepted source items, pages/sheets, detected blocks/cells, recognized facts, generic facts, unresolved and omitted-with-reason items. Distinguish inventory coverage, extraction coverage, mandatory-field coverage and rule execution coverage. Do not equate registered source bytes with perfect extraction recall. Provide a drilldown to every unknown field and a schema-mapping editor.

**FR-DATA-03:** field-level visualization registry automatically renders numbers, ranges, categories, dates, tables, geometry, text and media with appropriate widgets. All fields appear in the searchable Data Explorer, even if no curated chart applies. No dashboard card may hide its denominator, units, source or revision.

---
## 07 | Engineering field catalogue: project and alignment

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
## 08 | Engineering field catalogue: assets, quantities and environment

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
## 09 | Highway graph, identity and GIS

### FR-GEO-01: linear referencing and identity
Normalize `Km 12.450`, `12+450` and explicit `12450 m` to metres only when their reference system and units are known. Preserve source representation. Design/existing chainage, station equations, multiple alignments and carriageways remain distinct until verified mapping exists. Asset identity includes project, alignment, reference system, structure type, external ID, station/range and direction; not chainage alone.

Candidate generation: exact external IDs, normalized alias, interval/range joins and structure type; then fuzzy names, dimensions and chainage proximity. Use RapidFuzz or probabilistic linkage if needed. Apply configurable weights and reviewed thresholds; ambiguous candidate sets enter an officer queue. Store match explanation and alternatives. Never merge cross-project entities. Undo/merge/split actions trigger revalidation and audit history.

### FR-GEO-02: geospatial data
Use imported KML/GeoJSON/GPX/shapefile/CAD alignment when supported. Store original CRS plus transformation to WGS84 for web map; distance/geofence calculation uses suitable metric geometry. Validate geometry and projection. Map chainage to coordinates only along verified alignment with calibration points or station equations; distinguish approximate interpolation from surveyed position. If route is missing, disable geographic geofencing until officer supplies verified target coordinates; show schematic corridor instead.

### FR-GEO-03: graph and relationships
Logical graph stored in relational tables initially: project → alignment → segment → asset → fact → evidence → source; rule requires fact; check evaluates rule; observation conflicts/supports; field photo verifies observation; downstream dependency edges. Graph traversal exposes conflicts and dependencies. Query SQL rather than LLM for typed facts, joins and range checks. Graph view is filtered to a selected asset/observation, not all nodes at once.

### FR-GEO-04: maps and analytics
MapLibre/deck.gl or equivalent, route chainage ruler, clusters, asset markers, inspection targets, land/utility/environment layers when supplied, issue heatmaps, georeferenced drawings where calibration is known. Map selection synchronizes with asset table, geometry chart and evidence drawer. Use an approved map provider or offline tiles; protect restricted coordinates. Provide list-only and chainage-only fallback.

---
## 10 | Clause knowledge base and rule compiler

### FR-RULE-01: standards registry
Ingest authorized IRC codes, MoRTH specifications, NHAI/Ministry circulars and project-specific contract provisions; store official title, edition, date, clause/page/table, original source, amendments and supersession. Build lexical search (FTS5/Postgres FTS), optional small embeddings and hybrid rank fusion. Use visual retrieval (e.g., ColPali-style only if benchmarked and justified) for scanned provisions that cannot be reliably text-parsed. Store clause relationships and applicability; do not assume latest edition applies to every project.

### FR-RULE-02: versioned executable rules
LLM proposes a constrained DSL, not arbitrary executable code. Domain expert verifies clause text, edition, required inputs, applicability, units, conditions, exceptions, threshold, tolerance, severity and action. Rule lifecycle Draft → Tested → Expert approved → Active → Superseded. Each run records version and inputs. Revisions to code or rule invalidate affected checks. Never apply unapproved technical code rules as official compliance findings.

### Example: internal consistency rule (not IRC)
```yaml
id: STR-SPAN-001
version: 1
scope: bridge
requires: [schedule.span_m, drawing.span_m]
operator: approximate_equal
threshold_ref: approved.span_tolerance_m
missing_input: insufficient_evidence
on_fail: Major_proposed
source_requirement: internal_schedule_drawing_consistency
review_required: true
```

### FR-RULE-03: safe execution and targeted retrieval
Allowlisted comparison, interval, existence, membership, arithmetic, unit conversion, uniqueness and conditional operators; typed schema and fixture validation, no eval or arbitrary code. Rule-driven retrieval first requests necessary facts and applicable clauses; LLM/NLI handles residual text ambiguity with quoted evidence and abstention. All numerical comparisons execute deterministically. Maintain a general extraction inventory to catch unexpected data. Rules with missing parameters, unclear applicability or unverified tolerances return insufficient evidence, not pass.

### FR-RULE-04: verification gate
Check rule applicability, fact identities/units, source locators, revision validity and reproducibility before publishing. Unsupported candidate observations go to a review queue. Technical limits must come from expert-approved sources, not generic examples or model memory.

---
## 11 | Validation catalogue and observation lifecycle

| Check family | Example checks (applicability and tolerance configurable) |
|---|---|
| VAL-01 Schedule / report | Structure ID/type, chainage, span, width, counts, dimensions, pavement/geometry parameters, missing rows |
| VAL-02 Schedule / drawings | Title block, revision, chainage, view/dimension references, span configuration, clearance and cross-section discrepancies |
| VAL-03 Chainage / intervals | Gaps, overlaps, reversed bounds, out-of-corridor assets, duplicate IDs, existing/design system ambiguity |
| VAL-04 Technical design | Approved rules for radius, gradient, superelevation, sight distance, lane/shoulder width, pavement, drainage and structure parameters |
| VAL-05 BOQ | Quantity × rate vs amount, subtotals/totals, duplicated items, unit consistency, approved rate comparison, schedule/drawing quantity reconciliation |
| VAL-06 Completeness | Expected files, chapters, mandatory fields, design/calculation evidence, required drawings and references; checklist applicability |
| VAL-07 Revision / sources | Stale drawing, conflicting revision, superseded clause, changed input, stale observation or duplicate evidence |
| VAL-08 GIS / field | Target mapping, accuracy/radius, time freshness, task scope, duplicate photo, asset association, pending review |
| VAL-09 Semantic | Conflicting descriptions/assumptions using blocked retrieval, NLI or selective LLM; human review on ambiguity |

### FR-OBS-01: proof-carrying observation
Observation fields: ID, project/revision, asset/chainage, check/rule version, category, source fact IDs, raw/normalized values, exact locators, clause/reference when applicable, comparison trace, severity proposal and rationale, extraction/identity confidence, suggested action, verification state, created time and officer history. Use deterministic templates for numerical findings; optional LLM paraphrase may not alter facts or add claims. Severity policy is expert-configured (Critical/Major/Minor/Advisory) and independent of extraction confidence.

### FR-OBS-02: statuses and downstream impact
Check states Pass / Fail / Insufficient evidence / Not applicable / Not yet checked. Observation states separate from check outcome. Group related findings using shared facts/rules/assets; show dependency paths and downstream checks to revisit, not asserted causal harm. Quantify financial impact only with compatible quantities and approved rates; separate flagged value, confirmed discrepancy, potential impact and savings. Avoid double counting.

### FR-OBS-03: officer workflow
Review side-by-side sources, inspect computation, accept/reject/request clarification, assign reviewer/field task, record comment and resolution reason. Preserve original machine output and officer override; closure requires authorized action and, where required, fresh evidence/recheck. Export unresolved findings and limitations.

---
## 12 | Web portal information architecture

**Design direction:** professional governance command centre, not a marketing dashboard. Calm light workspace with navy/teal accents, restrained severity colors, readable typography, official-style hierarchy without implying NHAI endorsement. Responsive desktop, tablet and mobile; optional dark map mode. Prototype branding must clearly indicate hackathon status.

| Route / module | Required screen content and actions |
|---|---|
| /login | Secure sign-in, role/project context, support, privacy and prototype notice |
| /projects | Portfolio, package cards, coverage, pending review, permissions, create/open project |
| /projects/:id/overview | Executive KPIs, animated corridor narrative, pipeline progress, risk and coverage summary, tasks and revision |
| /projects/:id/documents | Upload, manifest, file tree, page inventory, processing queue, parser status, unsupported and retry controls |
| /projects/:id/corridor | Map/schematic, chainage ruler, asset markers, layers, filters, linked selection and issue details |
| /projects/:id/data | All domains/fields, raw blocks, dynamic visualization, schema mapping, search, CSV export |
| /projects/:id/geometry | Horizontal/vertical profiles, cross sections, drainage, pavement, engineering rule overlays |
| /projects/:id/cost | BOQ drilldown, arithmetic, quantity/price conflicts, item hierarchy, reconciliation and impact |
| /projects/:id/observations | Filtered queue, bulk assign, severity/status, proof drawer, evidence comparison, decision actions |
| /projects/:id/evidence | Source browser, PDF/image/CAD preview, page/cell highlights, raw/normalized values, graph and audit replay |
| /projects/:id/rules | Standards library, clause reader, rule drafts, fixtures, applicability, approval and versions |
| /projects/:id/revisions | Version diff, changed pages/facts, affected checks, new/resolved/reopened findings |
| /projects/:id/field | Inspection task map/list, create assignment, image gallery, sync and geofence review |
| /projects/:id/reports | Export filter snapshot, review pack, evidence manifest, metrics and exceptions |
| /admin | Users, roles, access, adapter config, audit, model/job health, retention and policy |

### UX consistency
Persistent project header, left navigation, global search, breadcrumbs, filter chips, last processed/revision timestamp and status. Selecting any chart or asset opens a unified detail drawer with fact/evidence/observation tabs. URL encodes filters and selection for shareable authorized deep links. Include skeletons, empty/partial/error states and retry; never render missing data as zero. Tables use server pagination or virtualization with keyboard-accessible controls.

---
## 13 | Visualization specification: every field has a home

| View | Inputs → visual encoding / interaction |
|---|---|
| V01 Executive scorecard | Counts by severity/status, executed/applicable checks, source coverage; click opens filtered queue. |
| V02 Corridor intelligence | Chainage/geographic route, assets and issue segments; risk, coverage, geometry, cost, field overlays; click/brush cross-filters. |
| V03 Geometry X-ray | Chainage vs radius, speed, gradient, elevation, superelevation and width; verified conditional limit bands, raw point tooltip. |
| V04 Cross-section viewer | Lane/median/shoulder and pavement layer dimensions; compare sources with annotated differences; schematic label unless calibrated. |
| V05 Drawing X-ray | Original drawing + bounding polygons, title block and dimension lines; synchronized zoom, compare selected evidence. |
| V06 Evidence constellation | Asset–fact–source–clause–observation graph; focus neighborhood, conflict edges, source jump. |
| V07 Completeness matrix | Assets × expected evidence/checklist, pass/missing/conflict/unknown; click cell opens missing evidence reason. |
| V08 Contradiction matrix | Document pairs × conflicting comparable fields; normalize by comparisons; drill down to each pair. |
| V09 Financial explorer | BOQ hierarchy, waterfall/treemap of disjoint categories, rate/quantity scatter, potential exposure; show basis and no double counting. |
| V10 Revision timeline | Document/page/fact diff, changed checks and new/resolved/reopened observations; select version or compare two. |
| V11 Impact propagation | Dependency graph/Sankey where flows are quantitative, otherwise graph of affected checks; confirmed vs potential. |
| V12 Clause explorer | Clause hierarchy, applicability and rule status; sunburst or tree, exact clause viewer. |
| V13 Field map / gallery | Assigned targets, observed locations, accuracy circles, status and image thumbnails; match photo to source and task. |
| V14 Audit replay | Ordered provenance steps, parser/rule versions, calculation trace, officer decision and revision events. |
| V15 Data Explorer | Numeric histogram/scatter, categories bars, date timelines, intervals, text search, maps, media and tables via field registry. |

### Chart contract
Every widget accepts project, revision, domain, chainage interval, asset type, status, severity and source filters where relevant. Return values with unit, denominator, source IDs and coverage. Chart hover shows values; click opens source or filtered records; keyboard equivalents and downloadable tabular view. For large data, aggregate/decimate visually while preserving raw values on drilldown. No chart fabricates data or implies compliance beyond executed verified checks.

---
## 14 | Motion design, scroll experience and accessibility

### Design system
Use a 12-column desktop grid, 8-column tablet and 4-column mobile; consistent spacing, navy/slate typography, teal accent and semantic colors with icon/text alternatives. Light primary workspace, dark corridor presentation optional. Accessible typography with system font fallback and Unicode support for Indian languages. Use white space, dense-but-readable tables and consistent evidence cards. Align with GIGW 3.0 guidance and target WCAG 2.2 AA as a product goal; formal conformance requires testing. No official insignia or endorsement claims without authorization.

### Motion storyboard
| Scene / trigger | Motion specification | Reduced-motion alternative |
|---|---|---|
| Overview scroll chapter 1 | Corridor draws in on entry, KPI values transition once using real data | Static route and final values |
| Chapter 2: ingestion | Document blocks assemble into evidence nodes; job progress driven by actual states | Static pipeline status list |
| Chapter 3: corridor | Sticky visual panel while scrolling through assets/risk/coverage layers; smooth layer transition | Normal document flow, explicit layer controls |
| Chapter 4: geometry/cost | Profile and bars reveal on entry; selected points highlighted | Fully rendered static chart |
| Chapter 5: proof | Source → fact → rule → observation trace reveals on request | Ordered trace list |
| Chapter 6: field | Task marker and photo receipt appear upon actual server event | Status text and icon update |
| Operational interactions | Drawer, filter, row and tab transitions 120–250 ms; no scroll hijack | Immediate state change |

### FR-UX-01: motion implementation
Use Motion/Framer Motion or CSS for small transitions, GSAP/ScrollTrigger only for the presentation narrative if justified, SVG/canvas/WebGL for corridor/graphs, optional lightweight Lottie for nonessential illustrations. Lazy-load heavy visuals, pause offscreen animation, cap simultaneous effects, avoid layout thrashing and fixed large video backgrounds. Respect prefers-reduced-motion, offer an in-app motion toggle and pause controls; no flashing effects or essential information conveyed only by animation. Do not force the officer through a story to access work queues.

### FR-UX-02: accessibility and responsive behavior
Keyboard navigable menus/charts/dialogs, focus management, contrast, screen-reader names, visible focus, table alternatives, text scaling, accessible error messages and touch-friendly controls. Use motion only to clarify state and relationships. Test common browsers, low-bandwidth modes and mobile screen sizes. English-first with Hindi-ready localization keys; translated engineering content must be reviewed.

---
## 15 | Mobile field site and location evidence

**Product:** responsive installable PWA at `/field` or a dedicated mobile subdomain on the same authorized backend. Same project, asset, task, observation and identity records. No standalone duplicate database. Field evidence is a proposed enhancement, not an explicit hackathon requirement.

### FR-MOB-01: field screens
1. Sign in; assigned projects/tasks; cached offline task list and sync status.
2. Task details: asset, chainage, verified target coordinates if available, requested evidence angles/checklist, source drawing or observation preview, due date and contact.
3. Location check: explicit permission, current location, reported accuracy, target distance and status. Provide manual exception request if unavailable; never fake GPS.
4. Capture: camera/file input, preview, retake, multiple photos, notes, category, optional annotation; user confirms location consent and submission.
5. Offline outbox: queued/uploading/synced/failed states, retry, idempotency, visible storage limits and logout handling.
6. History: submitted task evidence, officer comments, requested recapture and status.

### FR-MOB-02: geofencing and authenticity
Officer sets an approved target and configurable radius (e.g. 100 m for demonstration only) plus acceptable accuracy and capture freshness (e.g. 30 m / 60 s, tunable). Server recalculates distance, validates project/task permissions and retains uncertainty. Suggested conservative classification: within when distance + reported accuracy ≤ radius; outside when distance − accuracy > radius; otherwise uncertain. Inaccurate/stale/missing/denied GPS → unverified/exception; outside capture → flag for review or block normal completion according to policy, while preserving exception workflow. Capture timestamp and GPS are device-reported, not fraud-proof. Browser geolocation needs HTTPS and permission [MDN Geolocation API]. No background location tracking by default. GPS spoofing and EXIF manipulation remain possible; visual inspection and officer attestation are required for formal verification.

### FR-MOB-03: shared evidence and sync
Store original photo bytes privately, SHA-256, MIME/dimensions, task/asset/project, capture/session ID, device timestamp, server receipt, lat/lon, accuracy, optional EXIF, distance and location status, user, notes, and review state. Generate thumbnails separately. Use client-generated UUID and checksum, resumable/retryable upload and server deduplication within authorized scope. IndexedDB outbox and service worker cache only approved minimum data; sync on reconnect while app is open with manual fallback (background sync not guaranteed). Keep sensitive files out of public caches. Desktop receives event and shows pending evidence immediately after commit. Never mark task verified on upload alone.

---
## 16 | API, storage and events

### API contract (REST / v1; authorization scoped to project)
| Endpoint | Purpose |
|---|---|
| POST /projects; GET /projects/{id} | Create/read project, package and alignment metadata |
| POST /projects/{id}/uploads | Initialize multipart/chunk upload, checksum and idempotency |
| POST /uploads/{id}/complete; GET /jobs/{id} | Finalize ingest, return job and progress/diagnostics |
| GET /projects/{id}/documents; GET /sources/{id}/evidence | Inventory and authorized source locator access |
| GET /projects/{id}/facts; GET /assets/{id} | Filtered fact/asset access, pagination, revisions and sources |
| POST /projects/{id}/validation-runs | Run approved rules with project revision; return job ID |
| GET /projects/{id}/observations; GET /observations/{id}/proof | Queue and reproducible proof |
| POST /observations/{id}/decisions | Officer action, reason, expected version (optimistic concurrency) |
| GET /projects/{id}/analytics; GET /projects/{id}/corridor | Filtered aggregations and geometry/chainage layers |
| POST /projects/{id}/revisions; GET /revisions/{id}/diff | Upload revision, changes and invalidations |
| GET /clauses; POST /rules; POST /rules/{id}/approve | Search and expert-controlled rule lifecycle |
| POST /projects/{id}/field-tasks; GET /field/tasks | Assign targets and retrieve user-scoped tasks |
| POST /field/tasks/{id}/evidence; POST /field/evidence/{id}/review | Capture metadata/photo upload, idempotent finalize, officer review |
| POST /projects/{id}/exports; GET /exports/{id} | Evidence-backed report generation and authorized download |
| GET /projects/{id}/events | SSE for committed job, observation and field updates; polling fallback |

### Storage and integration rules
Authoritative PostgreSQL/PostGIS tables for projects, roles, versions, facts, decisions and events; private object/file store for originals and derivatives; Parquet/DuckDB analytical read model refreshed by revision/event. SQLite local mode only for single-user demo; shared mobile uses one server. Use transaction + outbox for events `source.ingested`, `fact.updated`, `check.completed`, `observation.changed`, `field.evidence_committed`, `revision.changed`. Consumers idempotent. Use version IDs in all reads; do not mix snapshots. Errors return structured code, request ID, reason and retryability. Validate request schemas, file size, auth and concurrency; no raw SQL or arbitrary expressions from users.

---
## 17 | Performance, security and operational design

### FR-PERF-01: lightweight execution
Content-addressed originals and extraction cache keyed by file/page hash, extractor/version/config; revisions include changed dependencies and metadata, not just text. Page batches with bounded CPU workers, lazy-load models, selective crops, INT8 where accuracy verified, avoid rendering entire DPR to images, cache native tables and title-block patterns. SQL/interval joins and candidate blocking instead of all-pairs LLM reasoning. Use dependency invalidation for changed facts, rules, entity matches, coverage and revisions. Reuse only when source/version semantics permit; compare incremental result to full rerun.

| Metric | Proposed target / measurement |
|---|---|
| Hardware baseline | 8-core CPU, 16 GB RAM, optional GPU; document format mix and hardware disclosed |
| Heavy inference rate | ≤15% of eligible pages/regions on representative mixed corpus where accuracy retained |
| Adaptive extraction | ≥3× speedup vs defined heavy-all-pages baseline on same corpus, report recall trade-off |
| Peak memory | ≤12 GB for bounded CPU workflow; measure worker RSS and whole process |
| Dashboard latency | p95 ≤2 s for common filtered queries on reference 3,000-page project; cached warm/cold reported |
| Frontend | Target LCP ≤2.5 s on defined desktop profile; maintain responsive interactions and low-bandwidth fallback |
| Mobile sync | No duplicate committed evidence on retries; show pending state until server acknowledgement |

### FR-SEC-01: data protection and trust
Project-scoped RBAC on every endpoint/object; least privilege, secure cookies/tokens, HTTPS, password/SSO policy, signed short-lived file URLs, CSRF protection as appropriate, rate limits, MIME validation, archive limits, sandboxed legacy conversion and malware checks where available. Treat source text and images as untrusted data; prompt-injection defenses, schema-constrained output, no agent tool execution from documents. No sample documents sent to public AI services or published; sample usage restricted to hackathon per notice p.3. Protect location and personal/land data with access controls, retention, consent, redaction for exports and minimum logging. Audit log append-only with integrity controls and backups; define retention and deletion process with owner. Never present prototype as certified production system.

### FR-OPS-01
Job retries with backoff, dead-letter/error queue, health endpoints, metrics by stage, trace IDs, backup/restore test, storage quotas, recovery and dependency version pinning. Provide reproducible installation, sample config without secrets and licence inventory. Use approved local models or disable AI fallback where authorization absent.

---
## 18 | Acceptance criteria and evaluation

| Test ID / requirement | Given / when / then acceptance criterion |
|---|---|
| T01 DOC | Mixed input bundle including unknown/failed file → inventory includes every file and status; no silent drops. |
| T02 EXT | A table with merged header, repeated header and units → cells retain source coordinates and raw values; uncertain mappings flagged. |
| T03 DATA | Unrecognized DPR field → generic fact and raw block discoverable in Data Explorer with correct source locator. |
| T04 GEO | Same verified structure with different names → linked with trace; different design/existing chainage systems not merged without mapping. |
| T05 VAL | Schedule span 30 m and GAD 25 m in synthetic fixture → correct 5 m discrepancy with both locators; no invented clause. |
| T06 VAL | Missing GAD/required fact → insufficient evidence; no pass. Unapproved technical rule → cannot publish official-style compliance finding. |
| T07 OBS | Every published finding → reproducible calculation/logic, valid evidence, review label and version; unsupported candidate withheld. |
| T08 REV | Change one fact/drawing → dependent checks stale/recomputed; unchanged cache reused; incremental/full outcomes equivalent. |
| T09 UX | Select map asset → charts/table/evidence synchronize; unknown fields visible; reduced-motion mode disables nonessential movement. |
| T10 MOB | Assigned engineer captures inside/outside/uncertain GPS and offline photo → correct status; retries create one record; desktop receives pending evidence. |
| T11 SEC | Unauthorized cross-project requests and malicious file/ZIP → rejected; no sensitive data leaks or executed macros. |
| T12 REVIEW | Reviewer overrides severity or closes finding → reason and actor recorded; previous machine result retained. |
| T13 EXPORT | Filtered report → exact revision, evidence links, unresolved/unknown states and review status; authorized only. |

### Evaluation protocol
Label representative sample documents and fields; split by document/template or asset group to prevent leakage; seed controlled errors in separate copies (chainage, dimensions, units, duplicated BOQ, totals, missing evidence, revision, scan degradation). Report natural and injected errors separately; manually adjudicate ground truth. Compare native-only, heavy baseline and adaptive pipeline; measure precision/recall by format, category and severity, extraction exact/normalized accuracy, entity match precision/recall, citation accuracy, unsupported observation count, coverage, processing time, RAM and model invocation. Aspirational targets: ≥95% numerical field accuracy, ≥90% injected discrepancy recall, ≥95% observation precision, ≥98% citation precision, zero unsupported observations in evaluated published set, 100% deterministic repeatability on fixed inputs. Report denominators, confidence/abstention and failures; zero measured errors does not guarantee zero future errors.

---
## 19 | Implementation plan, demo and delivery gates

**Deadline from notice:** 7 December 2026 at 11:00 AM. Scoring: innovation 30, feasibility 30, scalability/sustainability 20, presentation/documentation 20. Full P1 is ambitious within the remaining window. Implement vertical slices in parallel and keep scope honest.

| Date | Engineering milestone / exit gate |
|---|---|
| Dec 2 | Inspect supplied sample manifest; agree field/schema and fixture, repo/contracts, UI tokens, local data policy; pick actual formats. |
| Dec 3 | Ingestion + native schedules/BOQ + evidence; canonical entities and basic cross-document check; shell, corridor and mobile auth/task skeleton. |
| Dec 4 | Rules/proofs/completeness, vector GAD subset, entity review; shared API and geofence/upload/outbox; end-to-end first working sample. |
| Dec 5 | Geometry/cost/evidence graph/coverage matrix, motion narrative, field map/gallery, revision diff and dependency slice. |
| Dec 6 | Held-out and injected tests, performance logs, mobile device test, security/accessibility checks; concept note and technical docs; freeze. |
| Dec 7 | Smoke tests and submission before 11 AM; retain offline demonstration and clearly labelled fallback fixtures. |

### Demo narrative (recommended 5–7 minutes)
1. Upload actual authorized sample schedule and DPR/GAD; show inventory and real extraction status.
2. Navigate animated overview to corridor; select asset with verified discrepancy. Open side-by-side evidence and reproducible proof; officer confirms or requests clarification.
3. Open geometry/BOQ and coverage matrix; show another actual check and unknown field in Data Explorer.
4. Create a field task at an authorized demonstration location (synthetic target clearly labelled if no verified site geometry). Open mobile, consent to GPS, capture image, sync; desktop shows pending photo and officer review. Demonstrate offline/out-of-range path if possible.
5. Upload revised document; show changed facts and affected rules, resolved/reopened status and export review pack. Close with measured baseline vs adaptive performance, limitations and scoring alignment.

### Submission checklist
Concept note; working technical schedule/cross-document prototype; evidence-linked sample findings; source code with installation/fixtures (no restricted sample redistribution); architecture, validation logic, accuracy/performance evaluation, limitations and next steps; demo recording optional; API/data dictionary and rule registry; supported format matrix, licence/security notes, user guide and mobile workflow. [Notice p.2]

---
## 20 | Risks, decisions and reference basis

| Risk / decision | Mitigation / owner |
|---|---|
| Unknown sample formats and schema | Inspect archive early; adapter matrix and manual import; mark untested formats. Data lead. |
| Universal extraction recall impossible to guarantee | Inventory every file/block detected, retain originals, generic fields and coverage; label failures. AI/QA. |
| Incorrect clause applicability or severity | Expert-reviewed registry; no invented limits; separate confidence/severity and decision. Domain expert. |
| Drawing misread / scale ambiguity | Vector-first, crops, consensus, calibration and abstention; manual verification. CV lead. |
| Entity merge or chainage mapping errors | Reference-system-aware matching and review, reversible links. GIS/data lead. |
| Inaccurate or spoofed mobile GPS | Accuracy/freshness, server distance, exception review, no fraud-proof claim. Mobile/security. |
| Overly animated governance portal | Separate presentation narrative from operational workspace; reduced motion, static fallback and performance budgets. UX lead. |
| Scope and deadlines | Mandatory vertical slice first; prioritize actual sample coverage, document deferred P1. Product lead. |
| Restricted sample and standards licences | Local processing, authorized access, no public sample redistribution; review licences and storage policy. Project owner. |

### Proposed stack and research mapping
React/TypeScript, CSS/Motion, ECharts, PDF.js, MapLibre/deck.gl, Cytoscape, optional Three.js; FastAPI/Pydantic, PostgreSQL/PostGIS, DuckDB/Parquet, OpenCV, Docling/TableFormer, openpyxl, OCR/ONNX, RapidFuzz, Pint and Decimal. Optional lexical/dense retrieval and local quantized LLM/VLM. Select actual versions after testing and licensing review. Research basis from team's notes: Docling/LayoutLMv3, TableFormer/PubTables-1M, vector/region drawing methods, hybrid RAG/ColPali/GraphRAG, LLM-FuncMapper/BuildThemis, FIND/ContraDoc/LegalWiz, ALCE/Self-RAG, provenance, linear referencing and incremental computation. Paper claims are not independently validated in this PRD; cite verified papers in final technical documentation.

### References and open approvals
- NHAI Public Notice (Hackathon 8.0), supplied PDF, pp. 1–3: mandatory requirements, deliverables, scoring, deadline and data restrictions.
- GIGW 3.0 official guidance: https://guidelines.india.gov.in/guidelines/ (design/accessibility reference, not certification claim).
- MDN Geolocation API: https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API (HTTPS and permission requirements).
- Open approvals: actual sample inventory; domain field list/required-document matrix; official code editions and tolerances; severity mapping; deployment/hosting, identity and retention; authorized field targets, geofence policy and media permissions; measured hardware and performance. No confirmed production approval or completed implementation is implied.
