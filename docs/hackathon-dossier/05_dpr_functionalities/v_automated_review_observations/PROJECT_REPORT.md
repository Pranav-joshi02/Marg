# Functionality (v): Automated Generation of Review Observations — Project Report

> **NHAI Problem Statement Area (v):** *"Generation of structured observations identifying potential deficiencies, supporting evidence, source-document references and applicable technical requirements, wherever relevant."*  
> **Primary Modules:** [`backend/marg/validation.py`](file:///d:/MARG.io/backend/marg/validation.py), [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py), [`frontend/src/review.tsx`](file:///d:/MARG.io/frontend/src/review.tsx), [`supabase/migrations/202612020001_marg.sql`](file:///d:/MARG.io/supabase/migrations/202612020001_marg.sql)  
> **Live Reference Deployment:** [https://marg.24070579.workers.dev/](https://marg.24070579.workers.dev/)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. Executive Summary

Across National Highways Authority of India (NHAI) Detailed Project Report (DPR) appraisals, technical reviewers contend with multi-volume submissions routinely exceeding 1,500 pages—spanning design reports, horizontal/vertical alignment schedules, General Arrangement Drawings (GADs), CAD files, Bills of Quantities (BOQs), unit-rate analyses, and geospatial alignments. Under conventional manual workflows, review observations suffer from structural inconsistency: some remarks cite exact page numbers and IRC clauses while others state informal prose without source anchors, severity classifications vary arbitrarily across reviewing officers, and consultant resubmissions frequently leave stale observations unresolved or prematurely closed without verifying the underlying arithmetic or drawing change.

Conversely, naive generative AI chatbots or Retrieval-Augmented Generation (RAG) summarizers introduce an equally severe failure mode for statutory infrastructure governance: **probabilistic hallucination**. An unconstrained Large Language Model (LLM) cannot be relied upon to perform exact `Decimal` BOQ extensions, enforce millimetre-level dimensional tolerances, distinguish between missing data and a compliant structure, or maintain an immutable, non-repudiable adjudication ledger suitable for Technical Appraisal Committee (TAC) and Vigilance scrutiny.

**MARG (Multi-source Audit & Road Governance)** resolves this tension by re-architecting DPR observation generation as a **deterministic, proof-carrying state machine**. Rather than prompting a language model to invent prose critiques, MARG executes exact `Decimal` and set-theoretic validation rules against normalized, provenance-tagged facts and transforms every failing check (`outcome == "fail"`) into a standardized, evidence-bound observation. Every observation begins in `state: "machine_proposed"` and satisfies all four *"Expected characteristics of the solution"* defined in the NHAI Innovation Hackathon 8.0 Public Notice:

1. **Evidence-Linked Provenance:** Every observation embeds the full `inputs[]` array of participating `Fact` objects—each carrying an immutable `source` UUID, `source_name`, physical `locator` (`CSV · R2C5`, `Page 1`, `Page 955 / rate_analysis / R0012 / analysis_rate`, or `Sheet1 / C4`), `raw` unparsed text, normalized SI `value` and `unit`, extraction `method`, and optional PDF bounding box (`bbox`).
2. **Deterministic Calculation Trace & Standards Basis:** Every finding includes a human-readable, mathematically reproducible `trace` (for example, `|30 − 25| = 5 m. Tolerance 0.10 m.` or `130 × 4500 = 585000. Declared 570000. Absolute difference 15000, tolerance 0.01.`), together with the governing `rule`, `rule_version`, `tolerance`, and registered standard `clause` ID where applicable.
3. **Zero Unsupported Assertions (Explicit Abstention):** When counterpart evidence is missing (e.g., Bridge `B-14` present in the schedule at `36 m` but omitted from the GAD register), when an Excel cell contains an unevaluated `<f>` formula, when an asset lacks a verified chainage reference system (`unspecified`), or when scanned imagery awaits human transcription (`review_required=True`), MARG explicitly emits `outcome: "insufficient_evidence"` rather than synthesizing an observation or emitting a false `pass`.
4. **Human-in-the-Loop Governance with Optimistic Concurrency:** Machine-generated findings never auto-close or silently mutate. Authenticated reviewing officers and domain experts adjudicate observations through six controlled transition actions (`confirmed`, `rejected`, `needs_verification`, `clarification_requested`, `resolved`, `reopened`) protected by optimistic `version` locking, mandatory written rationale, a separate non-destructive `severity_override` field, a server-enforced `can_resolve` passing-recheck gate (`HTTP 409`), and an append-only PostgreSQL audit trigger (`marg.audit`).

### Verified Quantitative Performance Summary

| Verification Dimension | Observed Benchmark / Test Result | Reference Source |
|---|---|---|
| **Backend Automated Regression** | **47 / 47 tests passed** in `45.80 s` (`39` workflow/observation/security tests + `8` AI provider resilience tests) | [`docs/audit/15_REGRESSION_TEST_REPORT.md`](file:///d:/MARG.io/docs/audit/15_REGRESSION_TEST_REPORT.md) |
| **1,614-Page NH999 Stress Run** | `173.446 s` full extraction (`68` batches, `80.94 MiB` peak heap, `27,874` blocks); **`0.987 s`** validation across `2,897` checks and `90` assets yielding **`16` structured observations** | [`test/Synthetic_DPR_NH999_Master.pdf`](file:///d:/MARG.io/test/Synthetic_DPR_NH999_Master.pdf) |
| **NH999 Native Structure Run** | `95.2 s` extraction (`0.059 s/page`), `1,691` structured records; caught `RW-502` rate mismatch (`8,659` vs `9,020` = `-361 INR/cum` across pages `955` & `1147`) and `5` `X04` curve plan/schedule diffs | [`docs/audit/00_EXECUTIVE_SUMMARY.md`](file:///d:/MARG.io/docs/audit/00_EXECUTIVE_SUMMARY.md) |
| **1,608-Page NH-48E Evaluator Corpus** | **103 seeded ground-truth defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory) across 7 volumes with `0` unmatched page locators | [`expected_nh48e_summary.json`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/sample_data_large/expected_nh48e_summary.json) |
| **Incremental Revision Recheck** | `0.173 s` for Revision 2 corrected-drawing recheck (`1/5` checks changed; unchanged proof fingerprints reused via `check_results`) | [`docs/audit/17_OFFICER_ACCEPTANCE_UPDATE.md`](file:///d:/MARG.io/docs/audit/17_OFFICER_ACCEPTANCE_UPDATE.md) |
| **Turnkey Evaluator Smoke Test** | Verified `B-07` (`|30 − 25| = 5 m`), `C-12` (`|8 − 7.6| = 0.4 m`), `E-02` (`15,000 INR` BOQ delta), `B-14` abstention, and Revision 2 `can_resolve=True` transition | [`run_evaluator_smoke_test.py`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py) |

---

## 2. Design Philosophy: Proof-Carrying Findings vs. Narrative Chatbots

### 2.1 Why Generative Prose Alone Fails Highway Governance

During DPR appraisal, an observation is not merely informational text—it is an **auditable administrative instrument** that triggers consultant rework, geometric realignment, structural redesign, or financial revision worth crores of rupees. When teams deploy standard LLM document chatbots for DPR review, four systemic failures emerge:

1. **Silent Arithmetic & Rounding Drift:** Binary IEEE-754 floating-point math (`float`) and token-based LLM arithmetic introduce representation errors on large Indian BOQ extensions (`1,25,000 × 10 = 12,50,000` or `0.10 m` tolerances). MARG eliminates floating-point drift entirely by executing all quantity, rate, dimension, and tolerance computations in Python `decimal.Decimal` (`validation.py`), reserving `float` solely for final GIS coordinates.
2. **Unverifiable Claims ("Black-Box Critique"):** A paragraph stating *"Bridge B-07 span appears inconsistent with the drawing"* forces the NHAI Project Director or Appraisal Committee to manually hunt through 1,600 pages to confirm whether the claim is real. MARG reverses this burden: an observation **cannot exist** without its exact input fact IDs, raw tokens, normalized SI values, physical cell/page locators, and deterministic calculation trace.
3. **Silent Omissions Treated as Compliance:** When a drawing sheet for `B-14` is missing from a submission, a RAG search finds no contradiction and often reports no issue—creating a dangerous false negative. In MARG, missing or ambiguous counterpart facts deterministically produce `outcome: "insufficient_evidence"`, surfacing the gap in the project check register (`checks[]`) and `boq_coverage` telemetry without fabricating a failure or a pass.
4. **Destructive Re-Review on Resubmission:** In multi-month DPR reviews, consultants submit Revision 2, Revision 3, and addenda. If observations are stored as flat text notes, every revision either wipes out officer comments or leaves obsolete defects active. MARG separates immutable check proofs (`check_results`) from mutable officer adjudication records (`observations[]`), linking them via stable `result_key` identifiers and SHA-256 proof `fingerprint` hashes.

![Proof-Carrying Observation Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

### 2.2 Comparative Engineering Matrix: Conventional AI vs. MARG

| Evaluation Dimension | Conventional LLM / RAG Chatbot | MARG Proof-Carrying Observation Engine |
|---|---|---|
| **Finding Trigger Mechanism** | Probabilistic prompt completion over chunked embeddings | Deterministic rule evaluation (`compare`, `product`, `minimum`, `B01`–`B04`, `X04`, `COVERAGE`) in `validation.py` |
| **Numerical Precision** | Token prediction / IEEE-754 float | Exact `decimal.Decimal` arithmetic with display-rounding tolerance bounds (`B03`, `B04`) |
| **Missing / Scanned Evidence** | Often ignored or hallucinated | Explicit `insufficient_evidence` abstention + flagged `review_required` region queue |
| **Chainage Collision Risk** | Confuses existing-road vs. design-centerline stations | Strict `(chainage_system, asset_id)` isolation; flags `unspecified` systems for verification |
| **Source Verification** | Approximate text snippet or page guess | Exact `source_id`, `locator`, `raw`, SI `value`, and live Poppler `pdftoppm` crop with `#e55517` bbox |
| **Severity Governance** | Unconstrained LLM label | Rule-defined `severity` preserved alongside separate officer `severity_override` |
| **Revision Resubmission** | Re-prompts entire document; loses prior review | SHA-256 `fingerprint` comparison; `superseded` / `pass` / `not_checked` tracking; manual `resolved` gate |
| **Audit & Compliance** | Mutable chat log | Append-only `marg.audit` DB table (`audit_append_only` trigger) + deterministic JSON/CSV exports |

### 2.3 Alignment with NHAI Hackathon 8.0 Expected Characteristics

| NHAI Public Notice Requirement | MARG Implementation Artifact | Verification Anchor |
|---|---|---|
| *"Identify potential deficiencies"* | Emits observations solely on `check['outcome'] == 'fail'` across schedule-vs-drawing, schedule-vs-report, BOQ product (`B01`), rate-analysis (`B02`–`B04`), and curve plan (`X04`) checks | `backend/marg/validation.py` (`evaluate`, `revision`) |
| *"Supporting evidence"* | Embeds complete `inputs[]` fact snapshots inside `observation['check']` and renders visual crops via `/sources/{sid}/evidence/{bid}/preview` | `backend/marg/api.py` (`evidence_preview`, `observation_detail`) |
| *"Source-document references"* | Preserves immutable `source` UUID, `source_name`, `locator`, `raw`, `method`, and `derived_from` lineage even after a source is superseded | `fixtures/sample-review-r1.json` |
| *"Applicable technical requirements"* | Links checks to `rule`, `rule_version`, `tolerance`, and registered `clause` UUIDs (indexed in `marg.marg_clause_index` via GIN FTS + 768-d `pgvector`) | `backend/marg/api.py` (`add_clause`, `approve_rule`) |
| *"Assist rather than replace appraisal experts"* | Enforces `state = 'machine_proposed'` initial state, manual decision endpoints, `can_resolve` verification gate, and `409` stale-version guard | `frontend/src/review.tsx` (`Observations`), `api.py` (`decision`) |

---

## 3. Structured Observation Anatomy & Proof Contract

### 3.1 Canonical Observation Data Model

In MARG's transactional project workspace (`marg.workspaces.state` in PostgreSQL, or `workspaces.state` in local SQLite), observations live in `project['observations']` as structured JSON documents. Every observation wraps an immutable point-in-time `check` proof inside a stateful governance envelope:

| Field | Type | Mutability | Engineering Purpose |
|---|---|---|---|
| `id` | `UUID v4` (`str`) | Immutable | Globally unique observation identifier across revisions, UI deep links (`?finding=...`), and field tasks |
| `check` | `Check` object | Immutable snapshot | Exact failing check proof captured at the revision when the observation was opened |
| `state` | `enum` (7 states) | Officer-controlled | Current governance state: starts as `machine_proposed`; transitions via `/decisions` |
| `current` | `bool` | Engine-controlled | `True` while the underlying `result_key` remains failing with the same proof in the latest revision; `False` once `superseded`, `pass`, or `not_checked` |
| `version` | `int` (`>= 1`) | Incremented on decision | Optimistic concurrency token checked against `Review.version` on every `POST /decisions` (`HTTP 409` on mismatch) |
| `history` | `list[DecisionEvent]` | Append-only | Chronological audit array inside the observation recording `actor`, `at`, `prior`, `action`, `reason`, `severity`, and optional `check_id` / `checked_revision` |
| `severity_override` | `Critical \| Major \| Minor \| Advisory \| null` | Officer-controlled | Preserves human escalation/downgrade without overwriting `check['severity']` |
| `at` | ISO-8601 UTC timestamp | Immutable | Timestamp when the machine observation was first emitted |
| `result_key` | `str` (optional) | Engine-migrated | Canonical key used for cross-revision matching when BOQ rows shift or `NORMALIZATION_VERSION` upgrades (`boq_key`) |
| `revalidation` | `'pass' \| 'superseded' \| 'not_checked'` | Engine-controlled | Populated when `current` flips to `False` during a subsequent `revision()` run |
| `revalidated_revision` | `int` | Engine-controlled | Project revision number in which `revalidation` occurred |
| `can_resolve` | `bool` (computed on read) | Computed dynamically | Returned by `GET /observations/{oid}`; `True` **only** if `passing_recheck(project, observation)` finds a matching `outcome == 'pass'` check in the current revision |

### 3.2 Embedded Check Proof & Fact Provenance Structure

The nested `check` object carries the complete mathematical and documentary proof required for independent verification without querying external systems:

- **`key` (`str`)**: Deterministic identity string, e.g., `SPAN:design:B-07:schedule vs drawing` for asset-level comparisons, `["B01","boq","<lineage_id>","unspecified:E-02"]` for uniquely identified BOQ items, or `["X04","<lineage_id>","design:HC-03","radius_m"]` for horizontal curve plan-vs-schedule comparisons.
- **`fingerprint` (`sha256` hex)**: Cryptographic digest computed over `[check['rule_version'], check['category'], check['outcome'], check['trace'], [i['id'] for i in check['inputs']]]`. If a subsequent revision produces the exact same fingerprint, MARG neither duplicates the observation nor resets its officer decision state.
- **`inputs[]` (`list[Fact]`)**: Ordered array of normalized `Fact` dictionaries, each containing `id`, `key`, `raw`, `value`, `unit`, `formula`, `asset`, `row`, `role`, `source`, `source_name`, `locator`, `status`, `usable`, and optional `method` / `derived_from`.

### 3.3 Verified Production Example (`fixtures/sample-review-r1.json`)

The following excerpt from [`fixtures/sample-review-r1.json`](file:///d:/MARG.io/fixtures/sample-review-r1.json#L78-L137) illustrates an actual Revision 1 observation emitted by MARG for Bridge `B-07` in the **Western Bypass Corridor** (`NH 48 · PKG-07`) workspace:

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
  "version": 1,
  "history": [],
  "severity_override": null,
  "at": "2026-12-02T15:58:20.296181+00:00"
}
```

Notice three critical engineering properties directly visible in this payload:
- **Raw vs. Normalized Fidelity:** `GAD Bridge Register.pdf` holds `"25 m"` while `Structure Schedule.csv` holds `"30"`; both normalize cleanly to `"value": "25"`, `"unit": "m"` and `"value": "30"`, `"unit": "m"` without losing the original printed token.
- **Exact Locator Binding:** `CSV · R2C5` identifies the exact row and column in the CSV, while `Page 1` binds to the PDF page and block UUID `49cf7841-35be-476a-94d8-bdbdace15230` for on-demand Poppler rendering.
- **Non-Repudiable Trace:** `|30 − 25| = 5 m. Tolerance 0.10 m.` states the exact arithmetic evaluation and threshold, while `version: 1` and `state: "machine_proposed"` indicate that no officer has yet adjudicated the finding.

---

## 4. Seven-State Officer Governance Lifecycle & Concurrency Controls

### 4.1 Observation State Machine

MARG models observation adjudication as a strict seven-state lifecycle governed jointly by the deterministic validation engine (`revision()` in `validation.py`) and authenticated human reviewers (`decision()` in `api.py`).

![Observation Lifecycle & Officer Adjudication State Machine](../../assets/diagrams/arch_12_observation_lifecycle.png)

| State | Entry Condition | Operational Meaning in NHAI DPR Appraisal | Allowed Next Transitions |
|---|---|---|---|
| `machine_proposed` | Automatically assigned when `check['outcome'] == 'fail'` creates a new observation | Unreviewed machine finding awaiting initial officer triage | `confirmed`, `rejected`, `needs_verification`, `clarification_requested`, `reopened`, or `resolved` (only if `can_resolve=True`) |
| `confirmed` | Officer submits `action='confirmed'` with rationale (`>= 3` non-whitespace chars) | Reviewing officer formally endorses the technical or commercial deficiency | `clarification_requested`, `needs_verification`, `resolved` (if `can_resolve=True`), `reopened`, `rejected` |
| `clarification_requested` | Officer submits `action='clarification_requested'` | Deficiency forwarded to DPR consultant for formal explanation or revised submission | `confirmed`, `needs_verification`, `rejected`, `resolved` (if `can_resolve=True`), `reopened` |
| `needs_verification` | Officer submits `action='needs_verification'` (often paired with `POST /field-tasks`) | Site inspection, borehole check, or physical measurement required before final determination | `confirmed`, `rejected`, `clarification_requested`, `resolved` (if `can_resolve=True`), `reopened` |
| `rejected` | Officer submits `action='rejected'` with justification | Officer documents why the machine finding is an approved exception or non-issue | `reopened`, `confirmed`, `needs_verification`, `clarification_requested` |
| `resolved` | Officer submits `action='resolved'` **AND** `passing_recheck()` returns a current `pass` | Deficiency verified corrected in a newer revision and formally signed off by an officer | `reopened` (if subsequent audit or site evidence disputes closure) |
| `reopened` | Officer submits `action='reopened'` | Previously closed or rejected observation returned to active scrutiny | `confirmed`, `clarification_requested`, `needs_verification`, `rejected`, `resolved` (if `can_resolve=True`) |

### 4.2 The `can_resolve` Hard Gate (`HTTP 409`)

A core governance vulnerability in manual issue trackers is premature closure: an officer accidentally—or under schedule pressure—marks a defect as `resolved` before the DPR consultant has actually corrected the underlying schedule, drawing, or BOQ. MARG eliminates premature closure at both the UI and API layers:

- **Backend Gate (`passing_recheck` in `backend/marg/api.py#L641-L646`):**
  ```python
  def passing_recheck(project, observation):
      if observation.get('revalidation') != 'pass':
          return None
      key = observation.get('result_key', observation['check']['key'])
      matches = [c for c in project['checks'] if c['key'] == key]
      return matches[0] if len(matches) == 1 and matches[0]['outcome'] == 'pass' else None
  ```
- **API Enforcement (`decision()` in `api.py#L673-L677`):** When a client submits `action == 'resolved'`, the server calls `passing_recheck(project, item)`. If `passing is None`, FastAPI raises `HTTPException(409, 'Resolution requires a passing check in the current revision.')`. When it succeeds, the audit event records both `check_id=passing['id']` and `checked_revision=project['revision']`, cryptographically tying closure to the exact passing check in the newer revision.
- **UI Enforcement (`frontend/src/review.tsx#L380`):** The action `<select>` in the Observations Proof Drawer dynamically filters out `resolved` unless `selected.can_resolve` is `true`, preventing invalid form submissions while keeping the rule transparent to the reviewer.

### 4.3 Optimistic Concurrency (`version`) & Separate `severity_override`

In multi-officer appraisal teams, two reviewers may open the same observation concurrently. MARG prevents silent "last-writer-wins" overwrites using strict optimistic locking:

1. Every observation initializes with `'version': 1`.
2. Any decision payload (`class Review`) requires `version: int = Field(ge=1)`, `reason: str = Field(min_length=3, max_length=2000, pattern=r'\S')`, `action`, and optional `severity`.
3. Inside an atomic database transaction (`SELECT ... FOR UPDATE` in PostgreSQL or `BEGIN IMMEDIATE` in SQLite via `repo.change()`), `api.py` checks `if item['version'] != review.version: raise HTTPException(409, 'The observation has changed. Refresh and retry.')`.
4. Upon validation, `version` increments (`item['version'] + 1`), and `severity_override` is updated independently of `item['check']['severity']`. Thus, an audit committee can always distinguish the deterministic machine severity (`Major`) from a Principal Expert's contextual escalation (`Critical`) or downgrade (`Minor`).

### 4.4 Observations Queue & Proof Adjudication Interface

![Structured Observations Queue in MARG UI](../../assets/screenshots/14-observations-list.png)

In the workspace `/observations` route ([`frontend/src/review.tsx`](file:///d:/MARG.io/frontend/src/review.tsx#L309-L387)), reviewers can filter across `severity`, `state`, and `asset` with server-side pagination (`50` observations per page). List responses intentionally strip heavy `inputs[]` and `history[]` arrays to keep table navigation instantaneous; clicking any finding opens the animated modal `<dialog className="proof-dialog">` (implemented with `motion/react` and full `reduced-motion` support), fetching the complete proof payload including `can_resolve` and decision timeline.

---

## 5. Visual Evidence Localization & Poppler Source-Page Previews

### 5.1 Multi-Format Locator Taxonomy

For an automated observation to be actionable by an NHAI officer, its source reference must pinpoint the exact coordinate within heterogeneous engineering files. MARG standardizes locators across all supported adapters:

| Source Format | Adapter Module | Example `locator` String | Visual / Coordinate Metadata |
|---|---|---|---|
| **CSV / TSV** | `extraction.py` | `CSV · R2C5` | Row `2`, Column `5` (1-indexed physical grid coordinate) |
| **XLSX / XLSM** | `workbook.py`, `extraction.py` | `BOQ_Earthwork / E14` | Sheet name + cell reference + `header_locator` + `formula` string if present |
| **Native PDF (Key/Value)** | `extraction.py`, `pdf_layout.py` | `Page 1` | Normalized `[left, top, right, bottom]` `bbox` (`0..1`) for unique page lines |
| **Native PDF (Cost Register)** | `cost_register.py` | `Page 955 / rate_analysis / R0012 / analysis_rate` | Section role (`boq`, `rate_analysis`, `rate_component`), item ID, field, and `bbox` |
| **Native PDF (Curve Register)** | `curve_register.py` | `Page 74 / curve_schedule / HC-03 / radius_m` | Role (`curve_schedule`, `curve_plan`), curve ID, field, and `bbox` |
| **Vector GAD PDF** | `dimensions.py` | `Page 1 · dimension at (312.4, 488.0)` | Vector dimension line endpoints `[a, b, c, b]`, label `[x, y]`, and up to 120 context strokes |
| **DXF CAD** | `extraction.py` | `Layer DIMENSIONS · entity 1A4` | DXF layer name and entity handle |
| **OCR / Flagged Visual Region** | `pdf_layout.py`, `extraction.py` | `Page 2 · region 1` or `Page 1 · OCR line 4` | Normalized `bbox` + `review_required: True` for officer verification |

### 5.2 On-Demand Poppler Rendering & `#e55517` Highlighting

Storing pre-rendered PNG images of every page of a 1,600-page DPR would inflate storage costs by gigabytes. Instead, MARG renders source pages **strictly on demand** when an officer clicks **Show source page** inside the Observation Proof Drawer (`ProofPage` component in `review.tsx`) or **View source page** inside the Evidence Inspector (`RegionDetails` component):

1. The frontend calls `GET /api/v1/projects/{project_id}/sources/{source_id}/evidence/{block_id}/preview` via `raw()` with the user's Bearer JWT (ensuring private access control and `Cache-Control: private, no-store`).
2. `evidence_preview()` in `backend/marg/api.py#L539-L564` verifies `READ` role access, parses the integer page number from `block['locator']` (`^Page (\d+)\b`), fetches the immutable PDF bytes from private storage (`marg-private` or `.marg/objects/`), and invokes `pdf_layout.previews(bytes, number, first=number, scale=1400)`.
3. Poppler `pdftoppm -f <N> -l <N> -scale-to 1400 -gray` rasterizes only that single target page inside a temporary directory and immediately deletes the temporary `.pgm` file.
4. If the evidence block carries a normalized bounding box (`block.get('bbox')`), Pillow draws a crisp 3-pixel orange rectangle (`outline='#e55517', width=3`) over the exact region `(x*width, y*height, r*width, b*height)` and streams the PNG bytes back to the browser.

| B-07 Proof Drawer with Poppler Highlight (`/observations`) | Evidence Inspector & Region Review (`/evidence`) |
| :---: | :---: |
| ![B-07 Proof Dialog with Poppler PDF Highlight](../../assets/screenshots/03-b07-proof-dialog-pdf.png) | ![Evidence Inspector with Highlighted Region](../../assets/screenshots/11-evidence-inspector.png) |

### 5.3 Officer Evidence Transcription into Verified Observations

When an extracted PDF region is flagged (`unassigned visual region`, `unmapped columns`, or `OCR candidate`), MARG refuses to auto-promote uncertain text into observations. Instead, an officer inspects the `#e55517` crop in `/evidence` and invokes `POST /api/v1/projects/{id}/sources/{sid}/evidence/{bid}/review` with `disposition: "mapped"`, supplying verified `field=value` lines (e.g., `asset_id=B-42`, `chainage_system=design`, `span_m=25`) and a written `reason`. The backend validates each pair through `ALIAS` and `normalize()`, marks generated blocks with `method='officer_verified'` and `derived_from=block_id`, decrements the source `coverage.unresolved` counter, and automatically runs `revision(project, [source_id])`. Any newly revealed discrepancy immediately surfaces as a `machine_proposed` observation backed by the officer's verified transcription.

---

## 6. Multi-Revision Lineage, Supersession & Non-Destructive History

### 6.1 Revision Execution Pipeline (`validation.revision`)

In real NHAI projects, DPR consultants submit multiple revisions to rectify review comments. Replacing `GAD Bridge Register.pdf` (Revision 1) with `03_revised_gad_register.csv` (Revision 2) must satisfy four strict invariants:
- Previously verified observations whose discrepancies are fixed must surface as resolvable (`can_resolve=True`), **without** deleting Revision 1's mathematical trace or officer decision history.
- Unrelated observations whose inputs did not change must retain their exact check IDs, observation IDs, and officer decisions (`changed=False`).
- Observations whose discrepancy persists with *modified* numbers (e.g., span changed from `25 m` to `27 m` against a `30 m` schedule) must supersede the stale observation (`revalidation='superseded'`) and open a fresh `machine_proposed` observation reflecting the new proof.
- Unchanged project snapshots (e.g., clicking **Run validation** when neither active sources nor active rules changed) must short-circuit without duplicating `check_results`.

MARG implements these invariants in `revision(project, changed)` (`backend/marg/validation.py#L457-L521`):

1. **Policy & Snapshot Short-Circuit:** Computes `policy = sha256(json.dumps([project['manifest'], active_rules], sort_keys=True))`. If `NORMALIZATION_VERSION == 7` matches the prior revision, `changed` is empty, `active` sources are identical, and `policy` matches, `revision()` reuses the prior `result_set` with `changed_checks=0` in milliseconds.
2. **Lineage-Stable Keys (`source_lineages` & `boq_key`):** For BOQ rows that move row index when a revised spreadsheet inserts or deletes lines, `boq_key(rule, source, row, asset, count, lineage)` keys uniquely identified items by `[lineage[source], asset]`—tracing `supersedes` pointers back to the original source ID—so Revision 2's corrected BOQ row cleanly matches Revision 1's observation.
3. **Proof Fingerprinting:** Every check computes `fingerprint = sha256(json.dumps([rule_version, category, outcome, trace, input_ids]))`. If `old` exists with the same fingerprint, `check['changed'] = False` and `check['id'] = old['id']`; otherwise a new `uid()` is minted and stored in `project['check_results'][check['id']]`.
4. **Observation Reconciliation:**
   - If `check['outcome'] == 'fail'` and an active observation exists for `check['key']` with `not check['changed']`: **skip** (preserve existing observation and officer state untouched).
   - If `check['outcome'] == 'fail'` and `check['changed']` is `True`: mark the old observation `current=False, revalidation='superseded', revalidated_revision=number`, and append a new `machine_proposed` observation.
   - For every prior `current=True` observation whose key is no longer failing in `lookup`: update `current=False, revalidation=item['outcome'] if item else 'not_checked', revalidated_revision=number`.

### 6.2 Worked Revision 1 → Revision 2 Walkthrough (`B-07`)

| Stage | Action / API Call | `B-07` Check Outcome | `B-07` Observation State (`fcf789f4...`) |
|---|---|---|---|
| **Revision 1** | Upload `01_structure_schedule.csv` (`30 m`) + `02_gad_bridge_register.csv` (`25 m`) | `fail` (`\|30 − 25\| = 5 m. Tolerance 0.10 m.`) | `state="machine_proposed"`, `current=True`, `version=1`, `can_resolve=False` |
| **Officer Review** | `POST /observations/{oid}/decisions` (`action="confirmed"`, `version=1`) | `fail` (unchanged) | `state="confirmed"`, `current=True`, `version=2`, `history=[{prior:"machine_proposed", action:"confirmed", ...}]` |
| **Revision 2** | Upload `03_revised_gad_register.csv` (`30 m`) with `supersedes=<GAD_R1_ID>` | `pass` (`\|30 − 30\| = 0 m. Tolerance 0.10 m.`) | `state="confirmed"`, `current=False`, `revalidation="pass"`, `revalidated_revision=2`, `can_resolve=True` |
| **Attempted Premature Resolve (if R1)** | `POST /decisions` (`action="resolved"`) before Rev 2 | `fail` | **Rejected `HTTP 409`**: `"Resolution requires a passing check in the current revision."` |
| **Final Closure (in R2)** | `POST /observations/{oid}/decisions` (`action="resolved"`, `version=2`) | `pass` | `state="resolved"`, `version=3`, `history` appends `check_id` & `checked_revision=2` |

![Revision Lineage and Changed Check Outcomes](../../assets/screenshots/10-revisions-lineage.png)

---

## 7. Closing the Loop: Observation-to-Field Verification & Commercial Impact

### 7.1 Dispatching Geofenced Field Tasks from Observations

Certain DPR deficiencies—such as bridge approach settlement noted on `B-07` at Ch. `12+400`, missing drainage outlet confirmation on `C-12`, or disputed site clearances—cannot be resolved solely from desk documents. In `frontend/src/review.tsx#L379`, any editor viewing a `current` observation can click **Assign field verification**, which deep-links to `/field?finding={observation.id}&asset={check.asset}&title={check.title}`.

When the officer submits the assignment (`POST /api/v1/projects/{id}/field-tasks`), `assign()` in `api.py#L803-L825`:
- Validates that `payload.observation` exists in `project['observations']` and that any specified `asset` matches `finding['check']['asset']`.
- Automatically resolves target `[longitude, latitude]` coordinates from the linked asset's `point` (`[73.792, 18.612]` for `design:B-07`) if explicit coordinates are omitted, inserting a `geography(Point, 4326)` row into `marg.marg_locations` (in shared PostgreSQL mode).
- Records `observation_id` in the `field.assigned` audit event, establishing bidirectional traceability between the observation drawer and the field engineer's mobile queue.

![Field Operations Desktop Assignment and Photo Verification](../../assets/screenshots/15-field-desktop.png)

### 7.2 PostGIS Geofencing, Offline Deduplication & Officer Photo Review

On-site engineers access `/field` on mobile browsers (installable PWA backed by `sw.js` and IndexedDB in `frontend/src/lib/offline.ts`). When capturing a geotagged photo (`POST /field-tasks/{tid}/evidence`):
1. **Consent & Temporal Integrity:** Requires explicit `consent=true`, timezone-aware `captured` and `located` timestamps (`utcoffset() is not None`), and rejects future timestamps (`> 300 s` skew) or non-image payloads (`JPEG`, `PNG`, `WebP` verified via `PIL.Image.verify()`).
2. **Idempotent Offline Replay (`capture_id`):** Computes `request_signature = sha256([digest, captured, located, latitude, longitude, accuracy, notes])`. Retrying the same `capture_id` with identical payload after a flaky highway cellular drop returns the already-committed record (`201` idempotent); reusing a `capture_id` with altered payload raises `HTTP 409`.
3. **Uncertainty-Aware Geofence (`location_status`):** Uses PostGIS `ST_Distance` (in shared mode) or Haversine (`R = 6,371,008.8 m` in local mode) to classify distance $d$ and GPS accuracy $\sigma$ against task radius $R$ and max uncertainty $\sigma_{\max}$:
   - `unverified`: missing target/coords, $\sigma > \sigma_{\max}$, or $|\text{captured} - \text{located}| > 60\text{ s}$.
   - `within`: $d + \sigma \le R$.
   - `outside`: $d - \sigma > R$.
   - `uncertain`: geofence boundary intersects the GPS uncertainty circle.
4. **Officer Review:** Desktop officers review submitted photos (`POST /field-evidence/{pid}/review`), marking them `verified` or `rejected` (requesting recapture) before transitioning the linked observation from `needs_verification` to `confirmed` or `rejected`.

### 7.3 Commercial & Engineering Discrepancy Impact Visualization

![Detected Engineering and Commercial Discrepancies](../../assets/charts/04_discrepancy_and_cost_impact.png)

MARG's observation engine aggregates both physical geometry discrepancies (`B-07` `5.0 m` span error, `C-12` `0.4 m` width error) and commercial anomalies (`E-02` `₹15,000` BOQ line under-declaration, `RW-502` `-361 INR/m³` rate-analysis mismatch, and `U-04` `+₹1,92,000` crossing concrete delta preview) so Appraisal Committees can prioritize high-impact findings first.

---

## 8. Immutable Audit Trail, Role-Based Access & Export Integrity

### 8.1 Database Security & Append-Only Audit Architecture

![MARG Database ERD and Security Architecture](../../assets/diagrams/arch_06_database_erd_security.png)

In shared multi-user deployments (`MARG_MODE=shared`), MARG isolates internal governance tables inside the non-exposed `marg` PostgreSQL schema (`REVOKE ALL ON SCHEMA marg FROM public, anon, authenticated` in [`supabase/migrations/202612020001_marg.sql`](file:///d:/MARG.io/supabase/migrations/202612020001_marg.sql#L5)) and enforces three database-level integrity guarantees:

1. **Row-Level Security (RLS) on All 7 Tables:** Verified live in PostgreSQL (`rowsecurity = true` on `marg.workspaces`, `marg.audit`, `marg.ingestion_jobs`, `marg.marg_locations`, `marg.marg_clause_index`, `public.marg_members`, and `public.marg_events`). `anon` has zero table grants; `authenticated` holds `SELECT`-only policies restricted to `public.marg_members` and `public.marg_events` where `user_id = (select auth.uid())`.
2. **Unbreakable Append-Only Audit Trigger (`audit_append_only`):**
   ```sql
   create function marg.keep_audit() returns trigger
   language plpgsql set search_path = '' as $$
   begin
     raise exception 'Audit events are append-only';
   end;
   $$;
   create trigger audit_append_only before update or delete or truncate on marg.audit
   for each statement execute function marg.keep_audit();
   ```
   Every observation decision (`review.changed`), source upload (`revision.changed`), rule activation (`rule.activated`), and field verification (`field.reviewed`) writes an immutable JSON event to `marg.audit` inside the exact same transaction as the workspace state mutation, while pushing a lightweight notification (`project_id`, `revision`, `event_type`) to `public.marg_events` over Supabase Realtime.
3. **Role-Based Access Control (RBAC):**

| Role | View Observations & Proofs | Submit Officer Decisions (`POST /decisions`) | Draft / Activate Rules | Assign & Review Field Tasks | Upload Field Photos | Export Audit Packs |
|---|---|---|---|---|---|---|
| `owner` | Yes | Yes | Yes | Yes | Yes | Yes |
| `officer` | Yes | Yes | No (`owner`/`expert`) | Yes | Yes | Yes |
| `expert` | Yes | No (`403`) | Yes (non-`minimum`) | No (`403`) | No | Yes |
| `uploader` | Yes | No (`403`) | No (`403`) | No (`403`) | No | Yes |
| `committee` | Yes | No (`403`) | No (`403`) | No (`403`) | No | Yes |
| `auditor` | Yes + `/events` | No (`403`) | No (`403`) | No (`403`) | No | Yes |
| `field` | **No (`403`)** | **No (`403`)** | **No (`403`)** | Assigned tasks only | Yes | **No (`403`)** |

### 8.2 Filtered Appraisal Pack Exports & CSV Formula-Injection Protection

In `/reports` (`frontend/src/modules.tsx#L173-L186`) and `/data` (`review.tsx#L190`), authorized `READ` users can export two deterministic artifacts via `GET /api/v1/projects/{id}/exports/{kind}` (`api.py#L948-L970`):

- **Filtered Audit Review Pack (`review-r{N}.json`):** Filters `project['observations']` by `state`, effective severity (`severity_override or check.severity`), and `asset`, bundling `project` metadata, `generated_at`, `revision`, `filters`, `sources[]` (sanitized via `public_source()`), `observations[]` (including full `inputs[]` and `history[]`), and `checks[]`.
- **Normalized Facts Register (`facts-r{N}.csv`):** Streams UTF-8 with BOM (`utf-8-sig`) CSV rows containing `[revision, key, raw, value, unit, status, asset, source_name, source, locator]`. Every cell passes through `csv_safe()`:
  ```python
  def csv_safe(value):
      text = str(value if value is not None else '')
      return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text
  ```
  This neutralizes spreadsheet formula injection attacks (such as `=CMD(...)` or `+1+1` embedded in untrusted DPR tables) before the file is opened in Microsoft Excel or LibreOffice Calc.

---

## 9. Worked End-to-End Case Studies & Benchmark Verification

### 9.1 Case Study A: Western Bypass Corridor & `sample_data/` Verification

Running [`docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py`](file:///d:/MARG.io/docs/hackathon-dossier/06_evaluator_testing_kit/run_evaluator_smoke_test.py) against the 9-file `sample_data/` package exercises the complete observation pipeline in ~2 seconds:

| Asset / Check | Rule | Revision 1 Inputs | Deterministic Trace | Revision 1 Observation | Revision 2 Outcome (after `03_revised_gad_register.csv`) |
|---|---|---|---|---|---|
| `design:B-07` | `SPAN` (`tol 0.10`) | Schedule `30 m` vs GAD `25 m` | `\|30 − 25\| = 5 m. Tolerance 0.10 m.` | **Observation emitted** (`Major`, `machine_proposed` -> `confirmed`) | `current=False`, `revalidation="pass"`, `can_resolve=True` |
| `design:C-12` | `WIDTH` (`tol 0.10`) | Schedule `8.0 m` vs GAD `7.6 m` | `\|8 − 7.6\| = 0.4 m. Tolerance 0.10 m.` | **Observation emitted** (`Major`, `machine_proposed`) | Remains active (`7.6 m` unchanged in R2 GAD) |
| `unspecified:E-02` | `BOQ` (`tol 0.01`) | Qty `130 × 4500` vs `570000` | `130 × 4500 = 585000. Declared 570000. Absolute difference 15000, tolerance 0.01.` | **Observation emitted** (`Major`, `machine_proposed`) | Remains active (`B01` product discrepancy) |
| `design:B-14` | `SPAN` (`tol 0.10`) | Schedule `36 m`; omitted from GAD | `Required comparable values are missing, ambiguous or unverified.` | **No observation** (`outcome="insufficient_evidence"`) | Remains `insufficient_evidence` |
| `design:B-08` | `SPAN` (`tol 0.10`) | Schedule `24 m` vs GAD `24 m` | `\|24 − 24\| = 0 m. Tolerance 0.10 m.` | **No observation** (`outcome="pass"`) | Remains `pass` |

### 9.2 Case Study B: 1,614-Page NH999 Stress Test (`test/Synthetic_DPR_NH999_Master.pdf`)

To validate behavior at real NHAI DPR scale, `Synthetic_DPR_NH999_Master.pdf` (`1,614` pages, `4,183,151` bytes) was ingested across `68` checkpointed `24`-page batches (`page_batches.py`):
- **Full Extract + Validation:** `173.446 s` extraction (`0.107 s/page`, `80.94 MiB` Python `tracemalloc` peak heap), `27,874` blocks/facts, `3,305` structured records, `90` resolved assets, `2,897` checks evaluated in **`0.987 s`**, producing **`16` traceable observations**.
- **Cross-Volume Rate-Analysis Finding (`B02`):** Automatically linked BOQ row `RW-502` on master page `955` (`8,659 INR/cum`) against its detailed rate analysis on master page `1147` (`9,020 INR/cum`), generating a `Major` observation with exact difference `-361 INR/cum` at `0.01` tolerance and appending the verification advisory (`Matched on printed description and unit. Verify specification against the BOQ before appraisal.`).
- **Curve Plan vs. Schedule Agreement (`X04`):** Evaluated `41` schedule curves and `41` plan annotations (`123` parameter checks: `118` pass, `5` exact zero-tolerance differences) with dual page locators and printed revision matching.

### 9.3 Case Study C: 1,608-Page NH-48E Ground-Truth Corpus (`Sample_DPR_NH48E_Master.pdf`)

The 7-volume NH-48E (Khed–Shirur Section, Km `120+000` to Km `168+500`, `seed=20261206`) evaluator benchmark embeds **103 verifiable defects** across `1,608` pages (`0` sparse pages `< 120` body chars), catalogued in `Ground_Truth_Answer_Key_NH48E.xlsx` and `expected_nh48e_summary.json`:
- `19` **Critical**, `69` **Major**, `11` **Minor**, `4` **Advisory**.
- Spanning all five defect families: Technical validation (`19` defects, e.g., `D001` `HC-03` `R = 300 m < 360 m`), Cross-document consistency (`39` defects, e.g., `D020` `MJB-03` chainage mismatch across Vol III & drawings), Completeness (`13` defects, e.g., `D060` `ROB-02` missing borehole log), BOQ / cost estimate (`27` defects, e.g., `D073` duplicate `RW-302`), and Advisory / documentation (`5` defects, e.g., `D072` unsigned certification page, `D100` superseded `IRC:37-2012`).

### 9.4 Failure-Mode & Edge-Case Verification Matrix

| Failure Mode / Edge Case | Guardrail Implemented | Expected System Behaviour | Verification Test (`backend/tests/`) |
|---|---|---|---|
| Stale observation `version` on concurrent officer decision | `item['version'] != review.version` | Rejects mutation with `HTTP 409`; no partial history write | `test_comparison_proof_revision_and_review` |
| Attempt to `resolved` an observation while check is still `fail` | `passing_recheck(project, item) is None` | Rejects with `HTTP 409`; `can_resolve=False` in UI | `test_comparison_proof_revision_and_review` |
| Duplicate or conflicting values in same source (`29 m` and `30 m` for `B-81`) | `len(left) == 1` uniqueness check | Abstains with `insufficient_evidence`; preserves all inputs | `test_officer_pdf_review_acceptance` |
| Missing `chainage_system` on drawing (`unspecified`) | `asset['system'] == 'unspecified'` | Emits `insufficient_evidence`: `"Verify asset identity: chainage reference system is unspecified."` | `test_ambiguous_inputs_and_unspecified_chainage_abstain` |
| Unchanged revalidation click (`POST /validation-runs`) | `policy` + `snapshot` + `NORMALIZATION_VERSION` check | Reuses `result_set`; `changed_checks=0`; preserves all observations | `test_unchanged_snapshot_reuses_check_results` |
| Activation of `minimum` technical rule via API | `rule['operator'] == 'minimum'` check in `approve_rule` | Returns `HTTP 409` requiring independent applicability fixture | `test_inventory_then_gate_unapproved_technical_rule` |
| Formula-bearing `.xlsx` cell (`<f>SUM(...)</f>`) | `if block.get('formula'): usable=False, status='unresolved'` | Abstains rather than trusting potentially stale cached `<v>` | `test_workbook_hidden_sheets_formulas_and_merges` |
| CSV formula injection payload (`=CMD()`) in source cell | `csv_safe()` leading-character quoting | Prefixes `'=CMD()` in `facts-r{N}.csv` export | `test_indian_number_formatting_and_security_edge_cases` |
| `field` role user attempting `GET /observations` | `authorize(project, user, READ)` (`field` excluded) | Returns `HTTP 403` | `test_crossing_permissions_and_drawing_candidates` |
| Missing `pdftoppm` binary during `/preview` | `if image is None:` in `evidence_preview` | Returns `HTTP 503` with instruction to open original PDF | `evidence_preview` (`api.py#L555`) |

---

## 10. Limitations, Engineering Trade-offs & Phase-2 Roadmap

An objective technical summary of MARG's current prototype boundaries (aligned with [`docs/audit/14_HACKATHON_EVALUATION.md`](file:///d:/MARG.io/docs/audit/14_HACKATHON_EVALUATION.md)):

1. **Snapshot JSON Persistence vs. Normalized Relational Observation Tables:** Storing `observations[]` inside `marg.workspaces.state` guarantees single-transaction atomicity across facts, checks, observations, and audit events, and scales cleanly with `page_batches.py` + `check_results` deduplication (`0.987 s` for `2,897` checks). However, ultra-large multi-package corridors (`> 50,000` observations across dozens of packages) would benefit from migrating `observations` and `check_results` into first-class PostgreSQL tables with cursor pagination.
2. **Gated Technical `minimum` Rules & Official IRC/MoRTH Corpus:** MARG intentionally blocks activation of `minimum` technical rules (`HTTP 409`) until domain experts supply a verified applicability model (terrain, design speed, carriageway class) and an authorized IRC/MoRTH standards corpus (`S07`/`S08`). This prevents false-positive code citations (`IRC:SP:84`, `IRC:73`) when document context is incomplete.
3. **Scanned Image Table Auto-Recall:** On pure image-only scans (`scanned-drawing.pdf`), MARG flags `3` review items (`0` unflagged misses) but intentionally achieves `0%` automatic fact assignment—routing tables to officer verification via `/evidence` rather than guessing cell alignment from noisy OCR.
4. **Phase-2 Governance Enhancements:** Planned next steps include PDF Appraisal Pack compilation (alongside the current JSON/CSV exports), consultant-portal response threads (`clarification_requested` -> `response_received` attachment linking), and formal NHAI Regional Office / HQ escalation SLAs.

By binding every observation to immutable source coordinates, exact `Decimal` math, explicit abstention on missing evidence, and an append-only officer adjudication ledger, MARG transforms automated DPR review from an untrusted text summary into a rigorous engineering governance system.
