# MARG implementation plan for large, mixed-volume DPRs

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Decision and baseline

Build one resumable extraction and validation pipeline inside the existing FastAPI, worker, PostgreSQL/SQLite and private object storage architecture. Keep the existing officer, field and crossing routes available during rollout. NH-999 is a disclosed development benchmark from now on. Preserve its original ZIP and input hash. Reserve a second unseen document or generator variant for an independent release score.

The frozen run recorded 453 of 1,614 pages inspected, a 40,000-block ceiling, zero structured table rows, zero linked assets, zero active engineering rules and zero observations. Its 7,919 review items are a workload measurement. Thirty-seven of the 103 keyed defects have all cited pages inside the nominal inspection boundary. A page counter alone cannot establish evidence retention. Measure the last committed page, emitted cells and completed rule instances independently.

## First acceptance case

### Local verification on 5 December 2026

The full NH-999 master PDF (SHA-256 `da06b398e5f884315c221fb4d2f92d3a61ae4b625be6ba9e4882ad404315b53b`) ran through the local upload API with SQLite, Poppler and OCR disabled. A fresh run took 95.2 seconds. It inspected all 1,614 pages in 68 batches and emitted 1,691 structured records. Extraction remained partial. The reader flagged 32,370 regions and exposed 3,228 grouped or individual review items.

The full-document cost check located RW-502 on master pages 955 and 1147 and reported a signed difference of −361 INR per cubic metre, with a tolerance of 0.01. The BOQ lacked a separate specification field. Its printed description and pay unit supported a candidate comparison pending specification review.

The native curve reader found 41 schedule radii and 41 plan radii. X04 compared printed radius, transition length and superelevation within the same uploaded document using curve ID, printed revision and PI station. Of 123 comparisons, 118 agreed and five differed at zero tolerance. These figures describe agreement between printed values. Defect recall still requires independent labels.

The regression suite includes a four-page excerpt through the upload API and separate fixtures for a differing radius, revision mismatch, station mismatch and duplicate plan annotations. The full run above used a temporary project.

### Acceptance target

Master page 955 contains BOQ line R0012, item RW-502, unit cum, rate 8,659. Master page 1147 gives the same item's final analysed unit rate as 9,020. Both pages already have readable native text. The vertical slice must find both sections inside one uploaded PDF, assign the two values to the correct fields, verify specification, currency, unit and pay basis, and show a signed BOQ-minus-analysis difference of -361 per cubic metre. Supply both source crops and the configured tolerance. The finding describes an internal discrepancy pending appraisal. Computing a financial adjustment requires a separate approved basis. Check an equal-rate negative fixture and a different-specification fixture alongside this positive case. Keep the item number, pages and rates exclusively in test data.

## Processing and storage contract

1. On receipt, hash the original, inventory every page/sheet and establish master page ↔ volume ↔ printed page mapping. Assign roles per section or table using headings, repeated headers, document numbers, bookmarks and layout. A master PDF can contribute both sides of a comparison. Preserve conflicting classifications and let the reviewer correct the scope.
2. Queue contiguous page ranges. Begin with a tunable 24-page batch; decrease batch size when memory or time budgets approach their limits. Commit each batch independently, with source hash, page number, extractor/config version and outcome. Keep an explicit frontier of pending work. A dense single page spills evidence to smaller chunks or goes to review with an exact reason. Never mark an entire document complete because a budget expired.
3. Use unique work keys, claim leases, heartbeats and bounded retries. A worker writes private, content-addressed artifacts, then commits their hashes and page results in one database transaction under its current lease token. A restarted worker verifies durable work and resumes only missing stages. Unreferenced temporary artifacts can be garbage-collected after a retention period. Publish a revision only when its manifest and the associated result references commit together.
4. Persist pages, evidence, typed claims, entities and check results in indexed, project-scoped tables or equivalent local SQLite tables. Suggested keys: project/source-version/page for pages; project/evidence-ID for blocks; project/entity/field/unit/revision for claims; project/rule/logical-subject for check identities. Keep originals and large crops in private storage; generate previews on demand. Store only summaries and pointers in workspace state. Existing workspace JSON is a compatibility reader during migration. Use additive tables and a feature flag; no need for a separate graph service or queue cluster.
5. Read native words and positions first. Reconstruct headers, column bands, merged cells, continued tables and repeated headers before mapping values. Track original token, normalized number, unit, row, column, header lineage, bounding box and extraction method. Recognize engineering headers such as Curve, PI Ch, R (m), Ls (m), Item, Ref and Rate (Rs). Distinguish an item's rate from the rates of its components. Infer Indian and international digit grouping using document-level evidence and explicit locale; retain ambiguous values.
6. Reconcile the extraction with a rendered-page inspection. Route raster text to OCR, hard tables to a second structure reader, and diagrams to label/geometry association. Read source-printed dimensions separately from graphical estimates. Overlapping OCR/native claims from one crop share one evidence origin. Aggregate related uncertain cells by table or region and let one reviewed header mapping apply to verified matching pages. Surface the count of affected cells.
7. Probe native renderer, OCR models and table reader on known fixtures at worker startup and record capabilities in every run. A failed dependency creates one operational alert, a list of affected pages and retryable work. Continue independent native stages. Exercise the actual production image offline with model weights already provisioned; mocked routing tests alone cannot certify OCR capability.
8. Link canonical subjects using verified IDs, class, alignment, station reference, side, revision and scope. Maintain separate entities for an asset, a BOQ pay item, a bill row and a drawing view. Use fuzzy aliases to propose matches; only verified identities enable automatic cross-source comparisons. Preserve disagreements between sources.
9. Schedule rule instances when their dependencies are available. Store rule version, scope, operands, source anchors, calculation, tolerance, outcome and officer disposition. Use pass/fail/insufficient evidence/not applicable, with execution failures recorded separately. A missing deliverable may become a defect only when its requirement is applicable and the search scope has been covered. A missing OCR worker is an operational issue.
10. Present per-volume counts for expected pages, committed pages, mapped rows, linked entities, applicable checks, checks executed and evidence still needed. A reviewer should be able to select a failed or blocked check and see either its proof or the precise missing operand. Exports must carry the run configuration and partial-coverage status.

## Rule configuration and governance

The accompanying CSV contains 41 proposed rule families. Each family can have multiple scoped instances. The CSV is a design catalogue; the current compiler supports only a subset of its operators. Implement allowlisted operators with typed operands and bounded joins before enabling their families.

Each rule package needs an ID and semantic version; owner and independent approver; rule kind; applicability predicate; source roles and fields; identity and unit constraints; comparison, tolerance and rounding stage; source basis, edition, locator and effective dates; exceptions with approval evidence; severity policy; positive, negative, missing-data and exception fixtures. A comparison template may ship enabled for internal consistency after fixture verification. Engineering thresholds need an approved requirement register. Load the synthetic simplified register only into an explicitly named benchmark profile. The answer-key defect rows never enter extraction, matching or rule execution.

For B02, bind the BOQ unit rate and the final analysed unit rate using the item, specification, currency, normalized unit and applicable revision. Accept exactly one compatible operand per side, or a verified allocation where configured. Compare Decimal values against the project tolerance. A mismatch emits a proof. Ambiguous candidates abstain. Prefixing an obligation with an asset type or jurisdiction changes applicability and therefore needs a versioned rule change.

## Execution sequence and exit tests

| Order | Owner / implementation area | Deliverable | Exit test |
|---|---|---|---|
| 1 | QA and backend | Freeze original artifact, hash, runtime versions, rule profile, model availability and timing. Add stage counters and a machine-readable result export. | Repeat the same run and reproduce its logical output; record any runtime variation. |
| 2 | Worker and data layer | Add page ledger, leases, incremental commits, artifact storage and volume routing. Replace document-wide truncation with continuation tasks. | All 1,614 pages reach a recorded terminal state; measure successful extraction separately. Kill the worker mid-run and recover without gaps, duplicated facts or changed logical results. |
| 3 | Extraction and domain modelling | Deliver native BOQ and rate-analysis adapters, header evidence, item linking, B01 and B02. | Produce the two-page RW-502 proof through the ordinary upload API. Equal values pass, incompatible units block and reordering pages preserves logical identity. |
| 4 | Extraction and operations | Add schedule/curve adapters, table continuation, mixed-page OCR, drawing dimensions and genuine worker capability tests. | Native and raster versions of the same fixture produce comparable claims or explicit region-level abstention; a dead OCR worker cannot mark a scan complete. |
| 5 | Highway reviewer and rules engineer | Configure cross-source and quantity families, then geometry, structure, completeness and documentation families with verified profiles. | Each enabled family passes its applicability, unit mismatch, missing-evidence, approved exception, positive and negative fixtures. Every published defect has reproducible evidence. |
| 6 | Portal and QA | Add progress, blocked-check drilldown, grouped review, proof exports and scoring by pipeline stage. | Officer can distinguish zero applicable checks, zero executed checks and zero failures. Findings survive source revisions and stale closures are rejected. |
| 7 | Release owner | Shadow-run the new pipeline against frozen uploads, then enable per project. | Compare old/new results and resource use, run the existing regression suite, exercise shared Postgres/storage in staging, and verify rollback to the existing read path. |

## Scoring and stress tests

Score each predicted observation against at most one labelled defect using subject, defect type, conflicting values or violated requirement, and evidence locations. Accept verified equivalent evidence pages under a documented matching policy. Multiple predictions for one defect cannot inflate recall. Adjudicate unmatched genuine defects separately from false alarms. Report per-category and severity recall, precision, duplicate findings and unresolved cases. Report undefined precision on runs with no findings.

For each miss record the earliest failed stage: page unavailable, region missed, cells misread, field mapping wrong, asset unresolved, rule absent/inactive, applicability blocked, comparison wrong, or finding not delivered. Score recall both across the full book and on fully evidenced applicable cases. Separately label representative clean pages so region recall, field precision and automatic field recall have trustworthy denominators.

Test reordered pages, changed asset IDs, same-named files, revised schedules, different grouping separators, percent/ratio conversion, repeated headers, image-only tables, rotated drawings, contradictory dimensions, OCR outages, storage failures, expired leases and duplicate job delivery. Include unchanged clean cases with every injected error. Benchmark cold and warm wall time, peak worker memory, bytes written per revision, OCR pages, backlog count, and reviewer minutes per confirmed finding.

Release gates proposed for the team: 100% page accounting and zero silent truncations; 100% reproducible proof for published findings; all mandatory rule-family fixtures pass; no duplicates or lost work on retries. Establish numerical quality and throughput targets on held-out labelled DPRs and named hardware before promising a production accuracy percentage. Compare native-only versus OCR-enabled runs on the same pages to isolate OCR's contribution.
