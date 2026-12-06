# MARG — Criterion 1: Innovation Level

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Functioning Documentation: Canonical Schemas, Deterministic Algorithms, Vector & Crossing Mechanics, and Execution Walkthroughs

**System:** MARG (*Multi-source Audit & Road Governance*)  
**Document Role:** Complete engineering functioning specification for Criterion 1 (Innovation Level)  
**Primary Source Modules Covered:** `backend/marg/validation.py` (`521` L), `backend/marg/dimensions.py` (`69` L), `backend/marg/crossings.py` (`205` L), `backend/marg/cost_register.py` (`84` L), `backend/marg/curve_register.py` (`49` L), `backend/marg/api.py` (`1,112` L), `frontend/src/visual/corridor3d.tsx` (`1,009` L), `frontend/src/visual/corridor3d-data.ts` (`339` L), `frontend/src/landing.tsx` (`716` L)

---

## 1. Scope, Grounded Module Inventory & System Invariants

This document specifies the exact internal mechanics, data contracts, mathematical formulas, state transitions, and API/UI execution traces that implement MARG's Criterion 1 innovations: proof-carrying deterministic verification, epistemic abstention (`insufficient_evidence`), chainage reference-system isolation, vector PDF witness-line dimension extraction, crossing commercial appraisal, incremental revision fingerprinting, and the interactive 3D/2D spatial corridor twin.

### 1.1 Grounded Module Map

| Module Path | Line Count | Deterministic Responsibility | Key Symbols Verified |
| --- | --- | --- | --- |
| `backend/marg/validation.py` | `521` | `Decimal` normalization, Indian `2,2,3` & unit parsing, identity minting, `B01`–`B04`/`X04`/compare checks, SHA-256 revision fingerprinting | `FIELDS`, `ALIAS`, `NUMERIC`, `NORMALIZATION_VERSION = 7`, `decimal()`, `normalize()`, `source_facts()`, `facts_and_assets()`, `evaluate()`, `numeric_check()`, `embedded_cost_checks()`, `curve_plan_checks()`, `boq_key()`, `revision()`, `revision_checks()` |
| `backend/marg/dimensions.py` | `69` | Vector PDF graphics stream CTM pairing of horizontal dimension lines with vertical witness lines and text labels | `page_content()` |
| `backend/marg/crossings.py` | `205` | 10-slot crossing appraisal dossiers, origin-aware provenance, candidate matching, `Decimal` concrete quantity & cost delta simulator | `SLOTS`, `DECISIONS`, `ROLES`, `EvidenceIndex`, `new_case()`, `edit()`, `quantities()`, `describe()`, `draft_impact()`, `suggestions()` |
| `backend/marg/cost_register.py` | `84` | Native PDF BOQ and Rate Analysis column-band extraction with `MONEY` regex and revision stamp binding | `LABELS`, `MONEY`, `cost_records()` |
| `backend/marg/curve_register.py` | `49` | Native PDF horizontal curve schedule (`12` columns) and plan callout extraction (`R=`, `Ls=`, `e=`, `PI`) | `COLUMNS`, `PLAN`, `curve_records()` |
| `backend/marg/api.py` | `1,112` | FastAPI governance endpoints, observation state transitions, crossing endpoints, rule compiler gate, DuckDB analytics | `NewProject`, `RegionReview`, `Review`, `Rule`, `CrossingCreate`, `CrossingEdit`, `CrossingPreview`, `passing_recheck()`, `decision()`, `crossing_preview()` |
| `frontend/src/visual/corridor3d.tsx` & `corridor3d-data.ts` | `1,009` + `339` | WebGL Three.js 3D corridor twin, terrain/ribbon geometry, raycast distance/area measurement, idle diffing | `buildCorridorSceneData()`, `terrainHeightAt()`, `buildRoadRibbon()`, `createStructureGroup()`, `Corridor3D` |
| `frontend/src/landing.tsx` | `716` | 121-frame progressive WebP isometric diorama scroll controller with stride preloading and reduced-motion guard | `TOTAL_FRAMES = 121`, `MAX_CONCURRENT_LOADS = 6`, `PRELOAD_ORDER`, `frameSrc()` |

---

## 2. End-to-End Innovation Architecture & Execution Flow

MARG separates immutable extraction evidence (`Source` blocks and records) from derived canonical assertions (`Fact` and `Asset`), deterministic rule evaluations (`Check` and `check_results`), and human-adjudicated governance records (`Observation` and `CrossingCase`).

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

### 2.1 Deterministic Data Flow (`arch_02_innovation_proof_pipeline.png`)

![MARG Proof-Carrying Validation Pipeline](../assets/diagrams/arch_02_innovation_proof_pipeline.png)

1. **Extraction produces immutable `blocks` and `records`:** Every table cell, key-value line, vector dimension candidate, or coverage warning receives a UUID `block['id']`, exact `locator`, optional normalized `bbox` `[left, top, right, bottom]`, `method` (`native_pdf`, `native_office`, `officer_verified`, `ocr`, `coverage`), and optional `section_role` (`boq`, `rate_analysis`, `rate_component`, `curve_schedule`, `curve_plan`).
2. **Normalization projects `records` into typed `facts` and `assets`:** `source_facts()` (`validation.py:94–120`) maps raw header strings via `ALIAS` (`validation.py:32`), executes `normalize()`, suppresses Excel formula cells (`usable=False`), and emits `identity = "{system}:{ASSET_ID}"` only on unambiguous rows. `facts_and_assets()` (`validation.py:122–164`) aggregates verified schedule/curve chainages and WGS84 coordinates onto canonical `Asset` objects.
3. **Evaluation executes pure `Decimal` comparisons:** `evaluate()` (`validation.py:195–260`) indexes facts by `(asset, role, key)`, validates manifest completeness (`COVERAGE`), runs `product`, `minimum`, and `compare` rules, then appends `embedded_cost_checks()` (`B01`–`B04`) and `curve_plan_checks()` (`X04`).
4. **Revision diffing deduplicates checks and updates observations:** `revision()` (`validation.py:457–521`) hashes policy and proof tuples with SHA-256, stores changed checks in `project['check_results']`, opens `machine_proposed` observations for `fail` outcomes, marks fixed observations as `current=False, revalidation='pass'`, and recomputes `boq_coverage`.
5. **Vector drawings & crossing dossiers close the geometric-commercial loop:** `dimensions.py` extracts horizontal vector dimensions with witness ticks and 120-segment SVG context (`arch_03_vector_dimension_crossings.png`), while `crossings.py` links those immutable block IDs to consultation approvals, schedules, take-offs, and BOQ rates to compute `Decimal` cost impacts.

![Vector Dimension Extraction and Crossing Appraisal Simulator](../assets/diagrams/arch_03_vector_dimension_crossings.png)

---

## 3. Canonical Data Schemas & Code/SQL/JSON Contracts

### 3.1 Canonical Backend Project & Entity Contracts (`validation.py`, `crossings.py`, `api.py`)

Inside `marg.workspaces.state` (PostgreSQL) or `workspaces.state` (SQLite), a project workspace conforms to the following structured JSON document schema (note that `blocks` and `records` for >120-page PDFs are additionally checkpointed into gzipped blobs via `page_batches.py` and omitted from public source list responses by `public_source()` in `api.py:320–324`):

```json
{
  "id": "00000000-0000-4000-8000-000000000001",
  "name": "Western Bypass Corridor",
  "highway": "NH 48",
  "package": "PKG-07",
  "manifest": ["schedule", "drawing", "boq"],
  "members": { "<user-uuid>": "owner" },
  "demo": true,
  "revision": 1,
  "active": ["<source-uuid-1>", "..."],
  "sources": [
    {
      "id": "<source-uuid>",
      "name": "GAD Bridge Register.pdf",
      "role": "drawing",
      "sha256": "<64-hex>",
      "bytes": 18432,
      "mime": "application/pdf",
      "key": "<project_id>/sources/<sha256>",
      "status": "parsed",
      "adapter": ".pdf",
      "diagnostics": [],
      "parent": null,
      "supersedes": null,
      "coverage": { "pages": 3, "inspected": 3, "regions": 0, "unresolved": 0, "table_rows": 0 },
      "blocks": [
        {
          "id": "<block-uuid>",
          "locator": "Page 1",
          "field": "Span",
          "raw": "25 m",
          "method": "native_pdf",
          "bbox": [0.112, 0.341, 0.248, 0.365]
        }
      ],
      "records": [ { "locator": "Page 1", "fields": { "span": { "...": "..." } } } ],
      "geometry": []
    }
  ],
  "assets": [
    {
      "id": "design:B-07",
      "label": "B-07",
      "system": "design",
      "chainage": 12400.0,
      "type": "Bridge",
      "point": [73.792, 18.612]
    }
  ],
  "facts": [
    {
      "id": "<block-uuid>",
      "key": "span_m",
      "raw": "25 m",
      "value": "25",
      "unit": "m",
      "formula": null,
      "asset": "design:B-07",
      "row": 0,
      "role": "drawing",
      "source": "<source-uuid>",
      "source_name": "GAD Bridge Register.pdf",
      "locator": "Page 1",
      "status": "extracted",
      "method": "native_pdf",
      "usable": true
    }
  ],
  "check_results": {
    "<check-uuid>": {
      "id": "<check-uuid>",
      "key": "SPAN:design:B-07:schedule vs drawing",
      "rule": "SPAN",
      "rule_version": 1,
      "title": "Schedule span reconciliation",
      "asset": "design:B-07",
      "category": "schedule vs drawing",
      "outcome": "fail",
      "severity": "Major",
      "clause": null,
      "tolerance": "0.10",
      "trace": "|30 − 25| = 5 m. Tolerance 0.10 m.",
      "inputs": [ "<schedule-fact>", "<drawing-fact>" ],
      "unique_inputs": true,
      "fingerprint": "<64-hex>",
      "revision": 1,
      "changed": true
    }
  },
  "observations": [
    {
      "id": "<obs-uuid>",
      "check": { "...": "snapshot of failing check at creation revision" },
      "state": "machine_proposed",
      "current": true,
      "version": 1,
      "severity_override": null,
      "revalidation": "pass",
      "revalidated_revision": 2,
      "result_key": "SPAN:design:B-07:schedule vs drawing",
      "history": []
    }
  ],
  "revisions": [
    {
      "id": 1,
      "at": "2026-12-06T09:00:00+00:00",
      "changed_sources": ["<source-uuid>"],
      "snapshot": ["<source-uuid>"],
      "normalization_version": 7,
      "policy": "<64-hex>",
      "result_ids": ["<check-uuid>"],
      "changed_checks": 27
    }
  ],
  "crossings": [
    {
      "id": "<case-uuid>",
      "title": "U-04",
      "history": [
        {
          "revision": 1,
          "at": "2026-12-06T09:00:00+00:00",
          "actor": "synthetic fixture",
          "state": "approved",
          "condition": "",
          "authority": "Demo review committee",
          "links": {
            "request": "<block-uuid>",
            "decision": "<block-uuid>",
            "schedule": "<block-uuid>",
            "drawing": "<vector-dim-block-uuid>",
            "takeoff": "<block-uuid>",
            "boq": "<block-uuid>"
          },
          "origins": {},
          "reason": "Synthetic consultation review",
          "version": 1
        }
      ]
    }
  ]
}
```

### 3.2 Canonical Vector Dimension Block Contract (`dimensions.py:67–68`)

When `dimensions.page_content()` identifies a horizontal dimension string paired with vertical witness lines, it emits a candidate block containing full vector geometry for frontend SVG rendering:

```json
{
  "id": "<block-uuid>",
  "raw": "25 m",
  "field": "dimension candidate",
  "locator": "Page 1 · dimension at (210.4, 412.8)",
  "method": "native_pdf",
  "review_required": true,
  "candidates": ["clear_span_m", "overall_length_m"],
  "bbox": [0.184, 0.452, 0.412, 0.491],
  "dimension": {
    "line": [110.0, 405.0, 310.0, 405.0],
    "label": [210.4, 412.8],
    "context": [
      [110.0, 390.0, 110.0, 415.0],
      [310.0, 390.0, 310.0, 415.0],
      [110.0, 405.0, 310.0, 405.0]
    ]
  }
}
```

### 3.3 Canonical SQL Schema & Immutability Contract (`supabase/migrations/202612020001_marg.sql`)

Although MARG runs identically on SQLite in local mode, shared governance relies on PostgreSQL constraints, triggers, and PostGIS/pgvector indexes to enforce immutability and spatial integrity:

```sql
create schema if not exists marg;
revoke all on schema marg from public, anon, authenticated;

create table marg.workspaces (
  id text primary key,
  state text not null check ((state::jsonb->>'id') = id)
);

create table marg.audit (
  seq bigint generated always as identity primary key,
  project_id text not null references marg.workspaces(id),
  payload text not null
);

create function marg.keep_audit() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'Audit events are append-only';
end;
$$;
create trigger audit_append_only before update or delete or truncate on marg.audit
for each statement execute function marg.keep_audit();

create table marg.marg_clause_index (
  project_id text not null references marg.workspaces(id),
  id text not null,
  content text not null,
  fts tsvector generated always as (to_tsvector('simple', content)) stored,
  embedding extensions.vector(768),
  primary key (project_id, id)
);
create index marg_clause_fts on marg.marg_clause_index using gin (fts);
```

---

## 4. Line-by-Line Algorithm & Formula Specifications

### 4.1 Fixed-Point `Decimal` & Multi-Locale Normalization (`validation.py:10–87`)

`FIELDS` (`validation.py:10–31`) maps 24 canonical domain keys across physical aliases via `ALIAS` (`validation.py:32`). `NUMERIC` (`validation.py:36–37`) defines the exact closed set of fields eligible for quantitative rules (`span_m`, `clear_span_m`, `overall_length_m`, `width_m`, `chainage_m`, `radius_m`, `elevation_m`, `transition_m`, `circular_length_m`, `pi_station`..`st_station`, `quantity`, `rate`, `analysis_rate`, `amount`, `latitude`, `longitude`, `gradient_pct`, `superelevation_pct`, `deflection_deg`, `component_quantity`, `component_rate`, `component_amount`, `direct_cost`).

1. **`decimal(value)` (`validation.py:45–50`):**
   - Strips whitespace and parses `Decimal(str(value).strip())`.
   - Enforces finiteness and magnitude bound: returns `number` iff `number.is_finite() and abs(number) <= Decimal('1e15')`, else `None`.
2. **Comma Disambiguation (`validation.py:59–65`):**
   - If `','` is present in `text`, MARG evaluates:
     - `western`: `^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?$`
     - `indian`: `^[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?$`
   - Rejects (`return None, None`) if neither regex matches **OR** if `text.count(',') == 1 and '.' not in text` (preventing European decimal comma `3,50` from silently becoming `350` or `1,250` ambiguity without a decimal anchor, whereas Indian `1,25,000` has $\ge 2$ commas and matches `indian`).
   - Once validated, strips `','` before stationing or unit conversion.
3. **Highway Chainage Parsing (`validation.py:66–74`):**
   - For `chainage_m` and `STATIONS` (`pi_station`, `ts_station`, `sc_station`, `cs_station`, `st_station`):
     - Pattern 1: `(?:(?:ch\.?|km)\s*)?(\d+)\s*\+\s*(\d{1,3}(?:\.\d+)?)` → $\text{metres} = \text{Decimal}(km) \times 1000 + \text{Decimal}(offset)$. Notice `(\d{1,3}(?:\.\d+)?)` strictly rejects invalid 4-digit sub-kilometre offsets like `CH 121 + 1058` (`test_chainage_notation`).
     - Pattern 2: `km\s+(\d+(?:\.\d+)?)` → $\text{Decimal}(km) \times 1000$.
   - Notice `STATIONS` returns `(None, None)` if neither station pattern matches (`validation.py:73–74`), enforcing strict station notation on curve sheets.
4. **Metric & Imperial Unit Conversion (`validation.py:75–83`):**
   - Matches `([+-]?[0-9]+(?:\.[0-9]+)?)\s*(m|mm|cm|km|ft)?`.
   - Unit resolution priority: explicit regex suffix `match[2].lower()` → `'m'` if `alias.endswith('_m')` → `'ft'` if `alias.endswith('_ft')` → else `None` (abstains if unitless!).
   - Multiplies `value` by exact `Decimal` factor: `{'m': 1, 'mm': 0.001, 'cm': 0.01, 'km': 1000, 'ft': 0.3048}` and emits `(str(converted), 'm')`.

| Raw Input String | Field & Alias | Regex / Rule Path | Canonical Output `(value, unit)` | Rationale |
| --- | --- | --- | --- | --- |
| `"1,25,000"` | `quantity` (`quantity`) | Matches `indian` regex ($\ge 2$ commas) | `("125000", None)` | Valid Indian `2,2,3` lakhs grouping |
| `"12,50,000.50"` | `amount` (`amount`) | Matches `indian` regex with `.50` | `("1250000.50", None)` | Valid Indian crores/lakhs decimal |
| `"3,50"` | `span_m` (`span_m`) | Fails `western`/`indian` + single-comma guard | `(None, None)` | Ambiguous decimal comma rejected (`unresolved`) |
| `"CH. 121 + 058"` | `chainage_m` (`chainage`) | `station` regex: $121 \times 1000 + 58$ | `("121058", "m")` | Canonical stationing in metres |
| `"CH 121 + 1058"` | `chainage_m` (`chainage`) | Fails `\d{1,3}` offset group | `(None, None)` | Invalid station offset $> 999\text{ m}$ |
| `"82.02 ft"` | `span_m` (`span`) | `ft` factor `Decimal('.3048')` | `("24.999696", "m")` | Exact `Decimal` imperial-to-metric conversion |
| `"25"` | `span_m` (`span`) | No suffix and alias does not end in `_m`/`_ft` | `(None, None)` | Unitless ambiguous column abstains |

### 4.2 Row Identity Minting & Asset Aggregation (`validation.py:94–174`)

- **`source_facts(source)` (`validation.py:94–120`):**
  1. Iterates `source['records']`, normalizing each cell header via `re.sub(r'[^a-z0-9]+', '_', b['field'].lower()).strip('_')`.
  2. Collects `identities = {str(b['raw']).strip().upper() ...}` for `asset_id` cells and `systems = {str(b['raw']).strip().lower() ...}` for `chainage_system` cells.
  3. Mints `identity = f'{next(iter(systems), "unspecified")}:{next(iter(identities))}'` **iff** `len(identities) == 1`, `len(systems) <= 1`, and neither identity nor system cell contains an Excel `formula`.
  4. If `block.get('formula')` is truthy on any cell, `fact.update(usable=False, status='unresolved')` prevents unverified formulas from entering checks.
  5. `make_fact()` (`validation.py:167–174`) marks `usable = True` only when `value is not None`, `not block.get('review_required')`, and either `source['status'] == 'parsed'` or `source['status'] == 'partial'` with `method in ('native_pdf', 'native_office', 'officer_verified')` when coverage diagnostics explicitly isolate unparsed regions.
- **`facts_and_assets(sources, retained)` (`validation.py:122–164`):**
  - Groups materialized facts by `row`, builds unique asset entries keyed by `identity`, assigns `chainage` only if **exactly one** distinct usable `chainage_m` (from `schedule`) or `pi_station` (from `curve_schedule`) exists, and assigns WGS84 `point = [lon, lat]` only if `len(lat) == len(lon) == 1`, neither is `None`, `-90 <= y <= 90`, and `-180 <= x <= 180`.

### 4.3 Evaluation Operators, Cost Joins (`B01`–`B04`), & Curve Checks (`X04`) (`validation.py:195–408`)

1. **`numeric_check(rule, asset, comparison, facts, count, unique=True)` (`validation.py:385–408`):**
   - Filters `inputs = [f for f in facts if f['usable'] and f['locator']]` and parses `values = [decimal(f['value']) for f in inputs]`.
   - **Abstention Guard:** If `not unique or len(inputs) != count or len(inputs) != len(facts) or any(v is None for v in values)`, immediately returns `outcome='insufficient_evidence'`.
   - **`product` (`B01` / `BOQ` / `B03`):** `expected = quantity * rate`, `delta = abs(expected - declared)`, `fail = delta > Decimal(rule['tolerance'])`.
   - **`minimum`:** `fail = values[0] + tolerance < Decimal(rule['minimum'])`.
   - **`compare` (`SPAN`, `WIDTH`, `B02`, `X04`):** `delta = abs(a - b)`, `fail = delta > tolerance`.
2. **`embedded_cost_checks()` (`validation.py:294–382`) & `cost_register.py`:**
   - `cost_register.py` parses native PDF BOQ tables (`LABELS`: `Row`, `Item`, `Description`, `Ref`, `Unit`, `Quantity`, `Rate (Rs)`, `Amount (Rs)`, optional `Specification`) and `Rate analysis <item_id>` blocks with `Component | Type | Quantity | Basic rate (Rs) | Amount (Rs)` rows terminated by `Direct cost (Rs) : <total>`.
   - **`B03` (Component Extension):** For every resource line on the same page as its `Direct cost` footer, computes the exact display-rounding bound $\text{tol} = |r|\delta_q + |q|\delta_r + \delta_q\delta_r + \delta_a$ where $\delta_v = \frac{10^{\text{exp}(v)}}{2}$ (`validation.py:332–333`). Requires parenthesized resource unit suffix (`\([^()]+\)$`) for `unique=True`.
   - **`B04` (Direct Cost Subtotal):** Verifies `len(amounts) == expected_count`, sums component amounts against `direct_cost` with $\text{tol} = \sum \delta_{v_i}$ (`validation.py:345–349`).
   - **`B02` (BOQ vs Analysed Rate):** Joins each `boq` row against `rate_analysis` rows on `(source, asset)` requiring casefold/whitespace-normalized equality across `['generic.description', 'generic.pay_unit']`, plus `'generic.specification'` if present on the BOQ row, and `'generic.document_revision'` if present on either (`validation.py:362–370`). Compares `boq.rate` vs `analysis_rate` at `tolerance='0.01'`.
3. **`curve_plan_checks()` (`validation.py:263–291`) & `curve_register.py`:**
   - `curve_register.py` extracts 12-column `curve_schedule` tables (`COLUMNS`) and `curve_plan` callouts matching `(?P<asset_id>[A-Z][A-Z0-9]*-\d+)\s+R\s*=\s*(?P<radius_m>...)\s*m\s+Ls\s*=\s*(?P<transition_m>...)\s*m\s+e\s*=\s*(?P<superelevation_pct>...)\s*%\s+PI\s+(?P<pi_station>\d+\+\d{3}(?:\.\d+)?)\b`.
   - Before evaluating `X04` on `radius_m`, `transition_m`, and `superelevation_pct` (`tolerance='0'`), `curve_plan_checks()` asserts **exact 1-to-1 agreement** across `asset_id`, `generic.printed_revision`, and `pi_station` (`validation.py:272–280`). Any revision mismatch (`Rev A` vs `Rev B`), PI station shift (`1+200` vs `1+201`), or duplicate plan sheet (`copies=2`) forces `insufficient_evidence` (`test_curve_plan_comparison_scope`).

### 4.4 Incremental Revision Fingerprinting & Resolution Gating (`validation.py:183–193, 410–521`)

```python
# validation.py:183-193 & 463-496 (abbreviated operational invariants)
policy = sha256(json.dumps([project['manifest'], [r for r in project['rules'] if r['state'] == 'active']],
                           sort_keys=True).encode()).hexdigest()

# If compatible (normalization_version == 7) & no source changes & same policy:
#   reuse result_set, set changed_checks = 0, return in O(len(checks))

# Otherwise for each evaluated check:
proof = [check['rule_version'], check['category'], check['outcome'], check['trace'], [i['id'] for i in check['inputs']]]
check['fingerprint'] = sha256(json.dumps(proof).encode()).hexdigest()
check['changed'] = not compatible or old is None or old['fingerprint'] != check['fingerprint']
check['id'] = uid() if check['changed'] else old['id']
if check['changed']:
    results[check['id']] = check.copy()
```

- **Observation Migration (`migrate_observation_keys()`, `validation.py:442–455`):** When `NORMALIZATION_VERSION` increments (currently `7`), legacy observations bound to row indices migrate cleanly to lineage-stable `boq_key(rule, source, row, asset, count, lineage)` keys without losing officer decisions (`validation.py:502–508`).
- **Resolution Gate (`passing_recheck()`, `api.py:641–646, 673–677`):**
  - When a superseding upload causes a previously failing check to emit `outcome == 'pass'`, `revision()` updates the active observation (`validation.py:513–517`): `observation.update(current=False, revalidation='pass', revalidated_revision=number)`.
  - `GET /observations/{id}` computes `can_resolve = passing_recheck(project, observation) is not None`.
  - `POST /observations/{id}/decisions` with `action='resolved'` rejects (`HTTP 409`) unless `passing_recheck()` returns the unique passing check in the current revision, and logs `check_id` and `checked_revision` into the immutable `marg.audit` event.

### 4.5 Vector PDF Witness-Line Dimension Extraction (`dimensions.py:7–69`)

`page_content(page, number, drawing)` executes a purely geometric 4-step pipeline on PDF graphics streams:

1. **Eligibility & Overflow Guard (lines 8–13, 39–40):** Returns immediately if `not drawing`, `page.rotation != 0`, `/XObject` is present in `/Resources`, or `len(pending) + len(segments) > 3500`.
2. **CTM Affine Projection & Path State Machine (lines 15–46):**
   - `point(x, y, matrix)` computes $(x', y') = (ax + cy + e,\; bx + dy + f)$ using the 6-element PDF `cm` matrix.
   - `b'm'` sets `cursor`; `b'l'` appends `(cursor_x, cursor_y, end_x, end_y)` to `pending` when finite; stroking operators (`b'S'`, `b's'`, `b'B'`, `b'B*'`, `b'b'`, `b'b*'`) flush `pending` into `segments`; non-stroking (`b'n'`, `b'f'`, `b'F'`, `b'f*'`) discard `pending`.
   - `label()` captures up to 300 text runs matching `^\d+(?:\.\d+)?\s*(?:m|mm|cm)$` at `(tm[4], tm[5])` transformed by `cm`.
3. **Witness-Tick & Dimension-Line Pairing (lines 50–58):**
   - Vertical witness segments: $|u - x| < 0.5\text{ pt}$ and $|v - y| \ge 4\text{ pt}$, bucketed by `round(x)`.
   - `witness(x, y)` returns `True` if any vertical segment in bucket $k \in [\text{round}(x)-1, \text{round}(x)+1]$ spans $y$ within $\pm 1\text{ pt}$ ($\text{low} \le y + 1$ and $\text{high} \ge y - 1$).
   - Qualified horizontal dimension lines: $|y - v| < 0.5\text{ pt}$, $|x - u| \ge 10\text{ pt}$, `witness(x, y)` is `True`, and `witness(u, y)` is `True`.
4. **Unique Label Binding & Context Extraction (lines 59–69):**
   - For each label $(x_L, y_L)$, finds all horizontal lines $(a, b, c)$ satisfying $a < x_L < c$ and $0 \le y_L - b \le 16\text{ pt}$.
   - Emits a dimension candidate **only if `len(matches) == 1`** (abstaining on ambiguous stacked labels), clipping up to `120` surrounding line segments within $[a-16, c+16] \times [b-20, y_L+20]$.

### 4.6 Crossing Appraisal State Machine & Commercial Simulator (`crossings.py:10–205`)

- **10 Evidence Slots (`SLOTS`):** `request`, `decision`, `mapping`, `schedule`, `drawing`, `takeoff`, `boq`, `omission`, `exclusion`, `response`.
- **Mutual Exclusion & Role Enforcement (`edit()`, lines 57–96):**
  - Optimistic concurrency checks `prev['version'] == edit.version` and `revision == edit.revision` (`409` on mismatch).
  - Enforces source role restrictions (`ROLES = {'schedule': {'schedule'}, 'drawing': {'drawing'}, 'boq': {'boq'}, 'omission': {'schedule'}}`).
  - Linking `schedule` automatically clears `omission` (and vice versa).
  - Linking `decision` validates `state in ('requested', 'conditional', 'approved', 'rejected')`, requiring non-empty `authority` and non-empty `condition` when `state == 'conditional'`.
  - Optional `origin` pointers require the root passage to belong to a *different* active source (`origin[0]['id'] != entry[0]['id']`), building the deduplicated `derivations` provenance map in `describe()`.
- **Commercial Draft Simulator (`quantities()` & `draft_impact()`, lines 99–114, 183–191):**
  - `quantities()` validates `takeoff` and `boq` sources are `'parsed'`, `measure['item_id'] == price['item_id']`, `unit in ('m3', 'm³')`, `currency == 'INR'`, $L, W, D > 0$, and $\text{rate} \ge 0$.
  - `draft_impact(cost, dimensions)` validates $0 < d_i \le 100000$, computes $V_{\text{after}} = d_0 \cdot d_1 \cdot d_2$, $\Delta V = V_{\text{after}} - V_{\text{before}}$, and $\Delta \text{Amount} = \Delta V \cdot \text{rate}$ in `Decimal`.

### 4.7 3D Corridor Digital Twin & 121-Frame Progressive Landing (`corridor3d.tsx`, `landing.tsx`)

- **Equirectangular Metric Projection (`corridor3d-data.ts:47–78`):** Centers all GeoJSON alignment vertices and located assets around `(cLng, cLat)`, scales longitudinal displacement by $\cos(\text{cLat} \cdot \pi/180) \cdot 111320$, and normalizes `metersPerUnit = max(1, maxExtent / 140)` so arbitrary corridor lengths fit a 280-unit WebGL stage while preserving true metric distances for interactive raycast measurement.
- **Zero-Idle-Render Optimization (`corridor3d.tsx:598–664`):** Inside the `requestAnimationFrame` loop, 3D-to-2D projected callout pins (capped to top 10 filtered structures, updated every 2nd frame) and measurement polygon area pills (`polygonAreaMeters()` shoelace formula × `metersPerUnit²`) compute compact signature strings (`lastCalloutSig`, `lastMeasureSig`) and call React `setState` **only on actual pixel/label changes**, eliminating ~30 idle React re-renders/sec.
- **No Fabricated Dimensions (`corridor3d.tsx:727–729`, `DATA-01` fix):** The Properties drawer queries actual `span_m` and `width_m` facts (`corridor3d.tsx:727–728`) and displays `Not recorded` when absent (verified for `U-04`), while `buildCorridorSceneData()` (`corridor3d-data.ts:238–244`) filters unlocated `boq`/`other` items (`E-01`..`12.3`) from physical alignment structures.
- **121-Frame Progressive Scroll Diorama (`landing.tsx:10–28`):** Renders `frame_0001.webp`..`frame_0121.webp` (`TOTAL_FRAMES = 121`) via `PRELOAD_ORDER` (endpoints `[0, 120]` followed by strides `16, 8, 4, 2, 1`), capping concurrent fetches at `MAX_CONCURRENT_LOADS = 6` and honoring `prefers-reduced-motion` + manual motion toggle.

### 4.8 Native PDF Cost & Curve Register Column-Band Alignment (`cost_register.py`, `curve_register.py`)

In large DPRs like `Synthetic_DPR_NH999_Master.pdf` (`1,614` pages), BOQ schedules, Rate Analyses, and Horizontal Curve Tables are printed as positioned native PDF text runs rather than explicit grid lines. `cost_records(runs, number)` (`cost_register.py:11–84`) and `curve_records(runs, page)` (`curve_register.py:16–49`) reconstruct row-by-column structure purely from `(x, y)` coordinates:

1. **Top-to-Bottom Line Clustering:** Both modules quantize vertical baselines by `round(y)` and iterate `sorted(lines.items(), reverse=True)` (descending PDF Y-coordinate = top-to-bottom reading order), sorting cells left-to-right within each baseline.
2. **Column-Band Interval Condition:** Once a header row matches all required columns (`LABELS` for BOQ: `Row, Item, Description, Ref, Unit, Quantity, Rate (Rs), Amount (Rs)` + optional `Specification`; `component_columns` for Rate Analysis; `COLUMNS` for Curve Schedule), each column $i$ records its left anchor $L_i$. A subsequent line belongs to that table **iff** `len(line) == len(bands)` and every cell $x_i$ satisfies:
   $$L_i - 3 \le x_i \quad \text{and} \quad (i = N - 1 \;\lor\; x_i < L_{i+1} - 2)$$
   The $-3\text{ pt}$ left slack accommodates right-aligned Indian currency cells without bleeding across adjacent column boundaries (`cost_register.py:66–67`, `curve_register.py:40–41`).
3. **Revision Stamp Binding:** Both modules scan page runs for `Doc. No. ... Rev <rev>` (or `REV: <rev>`). Only when `len(revisions) == 1` is `document_revision` / `printed_revision` attached to emitted records, preventing cross-revision pollution on multi-stamp sheets.
4. **Rate-Analysis State Machine (`cost_register.py:43–83`):** Matches `Rate analysis <item_id>`, collects `Item:`, `Unit:`, `Specification:`, `Rate per unit (Rs):`, streams `rate_component` rows bounded by `Direct cost (Rs) : <total>`, sets `component_count` only if `complete == True` (no unmapped intervening rows), and validates numeric tokens against `MONEY` (`^[+-]?(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?$`).

### 4.9 Complete Canonical Field Alias Map & Observation State Machine (`validation.py`, `api.py`)

| Canonical Key (`FIELDS`) | Accepted Header Aliases (`ALIAS`) | Category | Normalization Path |
| --- | --- | --- | --- |
| `asset_id` | `asset_id`, `structure_id`, `bridge_id`, `item_id`, `item_code` | Identity | Uppercase string; exact cardinality 1 per row |
| `chainage_system` | `chainage_system`, `station_system` | Identity | Lowercase string (`design`, `existing`, default `unspecified`) |
| `asset_type` | `asset_type`, `structure_type` | Metadata | Preserved string (`Bridge`, `Culvert`, `Underpass`, etc.) |
| `span_m`, `clear_span_m`, `overall_length_m`, `width_m`, `radius_m`, `elevation_m`, `transition_m`, `circular_length_m` | `*_m`, `span_ft`, `span`, `clear_span`, `overall_length`, `width_ft`, `width` | `METRIC` | Unit suffix or `_m`/`_ft` fallback → metres (`m`) |
| `chainage_m`, `pi_station`, `ts_station`, `sc_station`, `cs_station`, `st_station` | `chainage_m`, `chainage`, `station`, `*_station` | `STATIONS` / `METRIC` | `km+mmm.ddd` or `km ddd.ddd` → metres (`m`) |
| `gradient_pct`, `superelevation_pct`, `deflection_deg` | Same | `NUMERIC` | `%` stripped → `%` or `deg` |
| `quantity`, `rate`, `analysis_rate`, `amount`, `component_quantity`, `component_rate`, `component_amount`, `direct_cost`, `latitude`, `longitude` | `quantity`, `qty`, `rate`, `unit_rate`, `amount`, `total_amount`, `latitude`, `lat`, `longitude`, `lon`, `lng`, etc. | `NUMERIC` | Western / Indian `2,2,3` comma stripping → `Decimal` string |

#### Observation & Crossing Adjudication State Transitions

- **Observation (`Review.action`, `api.py:635`):** Initial `machine_proposed` (`version=1`) → `confirmed` \| `rejected` \| `needs_verification` \| `clarification_requested` \| `reopened` → `resolved` (**gated** by `passing_recheck(project, item) is not None`, returning `HTTP 409` otherwise). Every transition increments `version`, appends to `observation['history']`, and writes a permanent row to `marg.audit`.
- **Crossing (`DECISIONS`, `crossings.py:11`):** Initial `requested` (`version=1`) → `conditional` (requires non-empty `condition` + `authority`) \| `approved` (requires `authority`, triggers `describe()` checks for `schedule`/`drawing`/`takeoff`/`boq`) \| `rejected`.

### 4.10 3D WebGL Geometry & Raycast Picking Equations (`corridor3d.tsx`, `corridor3d-data.ts`)

1. **Procedural Corridor Valley Relief (`terrainHeightAt`, `corridor3d-data.ts:151–166`):** Evaluates height $h(x, z)$ on a `72 × 56` plane (`360 × 280` world units):
   $$w(x, z) = 5.2\sin(0.032x)\cos(0.028z) + 3.4\sin(0.017(x+z))$$
   $$h(x, z) = \max\Big(-4,\; y_{\text{road}} - 4.2 - 5.5\max\big(0, 1 - \tfrac{d_{\min}}{22}\big) + 0.45\,w(x,z) + \min\big(18, \max(0, (d_{\min} - 24)\cdot 0.16)\big)\Big)$$
   where $d_{\min}$ is the planar Euclidean distance to the nearest centerline vertex and $y_{\text{road}}$ is its elevation, carving natural drainage valleys beneath bridge piers while raising outer embankments.
2. **Multi-Layer Catmull-Rom Road Ribbon (`buildRoadRibbon`, `corridor3d.tsx:116–167`):** Samples `110` uniform parameter steps $t \in [0, 1]$ along `THREE.CatmullRomCurve3`, computes planar unit side normal $\vec{s} = \frac{\hat{j} \times \vec{T}_{xz}}{\|\hat{j} \times \vec{T}_{xz}\|}$, and extrudes indexed triangle strips for shoulders (`halfWidth=5.4`), carriageway (`3.6`), and median (`0.55`).
3. **Interactive Raycast Distance & Shoelace Area (`corridor3d.tsx:66–83, 684–690`):** In Measure mode, clicks project Normalized Device Coordinates onto `surfacePickablesRef` (`terrain`, `road`, `structures`), storing up to 12 `THREE.Vector3` points. For 2 points, displays $\text{metersPerUnit}\cdot\sum \|\vec{p}_i - \vec{p}_{i-1}\|$; for $\ge 3$ points, computes planar area via the shoelace theorem:
   $$A = \frac{1}{2}\left|\sum_{i=0}^{n-1}(x_i z_{i+1} - x_{i+1} z_i)\right| \cdot \text{metersPerUnit}^2$$

---

## 5. Complete Criterion 1 API Endpoint & Wire Reference

| Method & Route | Roles Allowed | Request / Query Contract | Key Response / Error Codes | Operational Purpose |
| --- | --- | --- | --- | --- |
| `POST /api/v1/projects/{id}/rules` | `owner`, `expert` | `Rule` JSON (`operator`: `compare`\|`minimum`\|`product`, `field in NUMERIC`, `tolerance >= 0`) | `201` (draft rule), `422` (invalid field/tolerance) | Draft declarative validation rule without `eval()`. |
| `POST /api/v1/projects/{id}/rules/{rid}/approve` | `owner`, `expert` | `Approval` JSON (`reason` $\ge 6$ chars) | `200` (active + re-evaluates), `409` (`minimum` rule gated or non-draft) | Activate rule and incrementally re-run `revision(project, [])`. |
| `POST /api/v1/projects/{id}/validation-runs` | `owner`, `officer` | Empty body | `200` (`{'revision', ...}`) | Force policy/recheck run; reuses `result_set` if unchanged. |
| `GET /api/v1/projects/{id}/revisions/{number}` | `READ` | Path `number: int` | `200` (snapshot + reconstructed `checks`), `404` | Reconstruct historical revision checks from `check_results`. |
| `GET /api/v1/projects/{id}/observations` | `READ` (excl. `field`) | `severity`, `state`, `asset`, `offset` | `200` (`total`, paged 50 items), `403` (`field`) | List observations with compact check metadata. |
| `GET /api/v1/projects/{id}/observations/{oid}` | `READ` | Path `oid: str` | `200` (`{...obs, can_resolve: bool}`), `404` | Full proof dialog payload: trace, inputs, history, `can_resolve`. |
| `POST /api/v1/projects/{id}/observations/{oid}/decisions` | `owner`, `officer` | `Review` JSON (`action`, `reason`, `version`, `severity`) | `200`, `409` (stale `version` or `resolved` without `passing_recheck`) | Record human adjudication and append to `marg.audit`. |
| `GET /api/v1/projects/{id}/sources/{sid}/evidence/{bid}/preview` | `READ` | Path `sid`, `bid` | `200` (`image/png`), `404`, `503` (Poppler missing) | Render original PDF page with `#e55517` 3 px bounding box. |
| `POST /api/v1/projects/{id}/sources/{sid}/evidence/{bid}/review` | `owner`, `officer` | `RegionReview` (`revision`, `disposition`, `reason`, `values`, `more_rows`) | `200`, `409` (stale revision/already reviewed), `422` | Map OCR/residual/dimension region into `officer_verified` facts. |
| `GET /api/v1/projects/{id}/crossings` | `READ` | `revision`, `summary`, `case_id` | `200` (`revision`, `rows`, `missing`) | Retrieve sorted crossing register (supports time-travel by revision). |
| `GET /api/v1/projects/{id}/crossing-candidates` | `READ` | `offset` | `200` (`data` up to 10, `more: bool`) | Surface unregistered prose crossing mentions for triage. |
| `POST /api/v1/projects/{id}/crossings` | `owner`, `officer` | `CrossingCreate` (`title`, `passage`, `revision`) | `201` (`{'id'}`), `409`, `422` | Register crossing dossier bound to active passage block ID. |
| `POST /api/v1/projects/{id}/crossings/{cid}/review` | `owner`, `officer` | `CrossingEdit` (`revision`, `version`, `slot`, `block`, `origin`, `state`, `authority`, `condition`, `reason`) | `200` (`{'version'}`), `409`, `422` | Update one crossing slot with optimistic concurrency & role checks. |
| `POST /api/v1/projects/{id}/crossings/{cid}/preview` | `READ` | `CrossingPreview` (`dimensions` XOR `takeoff_csv`) | `200` (`volume`, `delta`, `amount`), `409`, `422` | Simulate `Decimal` concrete volume and INR cost delta. |
| `GET /api/v1/projects/{id}/analytics` | `READ` | None | `200` (`{'revision', 'engine': 'duckdb', 'counts', 'total'}`) | In-memory DuckDB outcome aggregation across project checks. |

### 5.1 Example Wire Payload — Crossing Commercial Preview (`POST /crossings/{cid}/preview`)

```json
// Request
{
  "revision": 1,
  "version": 1,
  "dimensions": ["23", "6", "1"]
}

// Response (HTTP 200 OK)
{
  "volume": "138",
  "delta": "18",
  "amount": "144000"
}
```

---

## 6. Step-by-Step Operational Execution Walkthroughs

### 6.1 Walkthrough 1: `B-07` Proof Dialog, Revision Replacement & Resolution (`03-b07-proof-dialog-pdf.png`, `10-revisions-lineage.png`)

1. **Detection (Revision 1):** `Western Bypass Corridor` activates `SPAN`, `WIDTH`, and `BOQ`. `Structure Schedule.csv` records `B-07` at `12+400` (`design:B-07`, `span_m = 30`). `GAD Bridge Register.pdf` Page 1 (`GAD-007`) records `Span: 25 m`. `numeric_check()` generates `|30 − 25| = 5 m. Tolerance 0.10 m.` (`outcome='fail'`).
2. **Visual Proof Inspection (`/observations`):** Clicking the `B-07` observation opens the Proof `<dialog>`, fetching `GET /observations/{oid}` and `GET /sources/{gad_id}/evidence/{block_id}/preview`. Poppler renders Page 1 with an orange `#e55517` bounding box around the `25 m` claim alongside both raw locators.
3. **Human Confirmation & Optimistic Lock:** The officer clicks `Confirmed` (`version=1`), writing an append-only `review.changed` event and incrementing observation `version` to `2`. A stale second submission with `version=1` is rejected with `HTTP 409`.
4. **Superseding Upload (Revision 2):** Uploading `revised-gad.csv` (`B-07,design,30,12.5`) with `supersedes={gad_id}` invokes `commit_upload()` and `revision()`. `B-07` flips to `pass`, `boq_coverage` and `check_results` update incrementally (`7` changed checks out of `27`), and the prior `B-07` observation transitions to `Historical · Pass` (`can_resolve=True`).

| B-07 Proof Dialog & PDF Bounding Box (`/observations`) | Revision 1 vs Revision 2 Lineage (`/revisions`) |
| --- | --- |
| ![B-07 Proof Dialog with Original PDF Page Highlight](../assets/screenshots/03-b07-proof-dialog-pdf.png) | ![Revision Lineage Comparing Rev 1 and Rev 2](../assets/screenshots/10-revisions-lineage.png) |

### 6.2 Walkthrough 2: `U-04` Vector Dimension Pairing & Commercial Simulation (`04-crossings-u04.png`)

1. **Consultation & Candidate Linking:** `Crossing consultation.csv` registers `U-04` (`Approved for inclusion` by `Demo review committee`). `EvidenceIndex` matches `U-04` at `18+910` (`design`) in `Crossing schedule.csv`.
2. **Vector Dimension Extraction (`sample_crossing.pdf`):** `dimensions.page_content()` pairs two horizontal dimension lines (`25 m` and `30 m`) with their vertical witness ticks and extracts up to 120 nearby vector segments. The `25 m` dimension block is linked to `U-04`'s `drawing` slot, rendering a crisp inline SVG vector diagram in `/crossings`.
3. **Commercial Draft Impact:** Baseline `Crossing takeoff.csv` (`20 × 6 × 1 m = 120 m³`, item `12.3`) and `Crossing BOQ.csv` (`₹8,000/m³`) pass `quantities()`. Entering `[23, 6, 1]` invokes `POST /crossings/{cid}/preview`, immediately returning `+18 m³` / `+144000 INR` without mutating baseline DPR records.

### 6.3 Walkthrough 3: 3D Corridor Twin, Fact Explorer & Landing Diorama (`05-3d-corridor-b07.png`, `13-data-explorer.png`, `01-landing-diorama-scroll.png`)

1. **3D Corridor Inspection (`/model`):** `Corridor3D` paginates `/facts?limit=200` and `/crossings?summary=true`, projects the `NH 48` GeoJSON polyline and 5 physical structures (`B-07`, `B-08`, `U-04`, `C-12`, `B-14`), highlights `B-07` in red (`Discrepancy / Fail`), and lists its verified Schedule vs Drawing facts (`Not recorded` for `U-04`'s absent span/width).
2. **Fact & Evidence Explorer (`/data`):** Displays paginated normalized facts (`159` facts in the live 9-source browser run, searchable by `B-07`, `span_m`, or `role`), exposing exact `raw`, `value`, `unit`, `asset`, and `locator` columns.

| U-04 Vector Dimension & Commercial Preview (`/crossings`) | 3D Corridor Twin Focusing on B-07 (`/model`) |
| --- | --- |
| ![U-04 Crossing Vector Dimension Extraction](../assets/screenshots/04-crossings-u04.png) | ![3D Corridor Twin Highlighting B-07](../assets/screenshots/05-3d-corridor-b07.png) |

| Scroll-Driven 121-Frame Landing Diorama (`/`) | Normalized Fact & Evidence Explorer (`/data`) |
| --- | --- |
| ![MARG Scroll-Driven Isometric Diorama](../assets/screenshots/01-landing-diorama-scroll.png) | ![Fact and Evidence Explorer](../assets/screenshots/13-data-explorer.png) |

### 6.4 Walkthrough 4: `NH-999` (`RW-502`, `HC-01`) & `NH-48E` (`HC-03`, `HC-16`) Multi-Volume Execution Traces

1. **Native Cost-Register Join (`RW-502` across Pages `955` and `1147` of `Synthetic_DPR_NH999_Master.pdf`):**
   - `extract_pdf()` traverses 1,614 pages via `page_batches.py` (`68` batches × `24` pages). On master page `955`, `cost_records()` detects the BOQ column bands (`Row`, `Item`, `Description`, `Ref`, `Unit`, `Quantity`, `Rate (Rs)`, `Amount (Rs)`), extracts line `R0012` for `RW-502` (`unit='cum'`, `rate='8,659'`, `numeric_value='8659'`, `section_role='boq'`).
   - On master page `1147`, `cost_records()` matches `Rate analysis RW-502`, collects `Item:`, `Unit: cum`, `Rate per unit (Rs): 9,020` (`numeric_value='9020'`, `section_role='rate_analysis'`).
   - `embedded_cost_checks()` joins `(source, 'unspecified:RW-502')` on normalized `description` and `pay_unit` (omitting `specification` because the BOQ lacks a `Specification` header), invokes `numeric_check()` with `tolerance='0.01'`, and records: `Printed BOQ minus analysed rate: -361 INR/cum. Tolerance 0.01 INR/cum. Matched on printed description and unit. Verify specification against the BOQ before appraisal.`
2. **Horizontal Curve Plan vs Schedule Reconciliation (`HC-01` & `X04`):**
   - On page `74`, `curve_records()` aligns the 12-column `curve_schedule` table (`HC-01`, `PI Ch = 121+058`, `R = 2000 m`), while on page `1203` it extracts the matching `curve_plan` annotation (`HC-01 R=2000 m ... PI 121+058`).
   - `curve_plan_checks()` verifies identical `asset_id`, `printed_revision`, and `pi_station` (`121058 m`) before passing `radius_m`, `transition_m`, and `superelevation_pct` (`3` checks, all `pass` for `HC-01`). Across all `41` schedule curves and `41` plan curves in `NH-999`, `123` parameter checks run (`118` pass, `5` fail at zero tolerance).
3. **Evaluator Ground-Truth Corpus (`Sample_DPR_NH48E_Master.pdf`):**
   - Generated deterministically (`seed=20261206`) across `7` volumes (`1,608` pages, `0` sparse pages), seeding `103` cross-volume defects (`19` Critical, `69` Major, `11` Minor, `4` Advisory) including `D001` (`HC-03`, `PI 123+520`, `R=300 m` vs `360 m` min) and `D002` (`HC-16`, `PI 138+823`, `R=190 m` vs `230 m` min) indexed in `expected_nh48e_summary.json`.

---

## 7. Verification Coverage & Failure-Mode Matrix

![MARG Parsing Precision, Recall and Zero Silent Misses](../assets/charts/03_parsing_precision_recall.png)

### 7.1 Criterion 1 Automated Test Traceability (`backend/tests/test_workflow.py`)

| Test Function | Verified Criterion 1 Mechanism | Key Assertion / Numeric Proof |
| --- | --- | --- |
| `test_comparison_proof_revision_and_review` | `B-07` `5 m` span proof, `B-14` abstention, `409` stale review, Rev 2 recheck & resolution | `= 5 m` trace, `B-14` `insufficient_evidence`, `resolved` exports `revision == 2` |
| `test_ambiguous_operands_and_stations` | Duplicate values & `unspecified` chainage isolation | Conflicting spans yield `insufficient_evidence` retaining all 3 inputs |
| `test_recheck_reuses_normalized_snapshot` | No-op `validation-runs` snapshot reuse | `result_set` reused with `0` changed checks |
| `test_inventory_then_gate_unapproved_technical_rule` | `minimum` rule `409` compiler gate | `approve_rule` rejects `minimum` rule with `HTTP 409` |
| `test_geometry_claims_across_pages` | Multi-page PDF positioned `bbox` extraction | Unique labels preserve exact normalized `[l, t, r, b]` bounds |
| `test_crossing_review_and_draft_estimate` | `U-04` crossing register & `Decimal` commercial simulator | `[23, 6, 1]` computes `delta='18'`, `amount='144000'`; duplicate CSV rows `422` |
| `test_crossing_decision_and_evidence_links` | 10-slot crossing state machine, `omission` vs `schedule` toggle, `origin` provenance | Enforces `condition`/`authority`, role restrictions, and revision time-travel |
| `test_boq_file_lineage_reordering_and_resolution` | `boq_key()` lineage tracking across row reordering | Observation identity survives row moves when BOQ file is superseded |
| `test_embedded_cost_join` | `B01` & `B02` BOQ vs Rate Analysis join | `T-1` `10` vs `12` (`-2 INR/each`); mismatched unit/spec → `insufficient_evidence` |
| `test_analysis_components` | `B03` & `B04` component extension & direct-cost subtotal | `2.00 × 3.00 = 6.00` pass/fail; unmapped resource forces `B04` `insufficient_evidence` |
| `test_nh999_native_curve_and_rate_excerpt` | `NH-999` pages `74, 955, 1147, 1203` (`HC-01` + `RW-502`) | `HC-01` `121058 m`, `R=2000 m` (`X04` pass); `RW-502` `B02` `-361 INR/cum` fail |
| `test_curve_plan_comparison_scope` | `X04` printed revision, PI station, and copy count guards | `Rev A` vs `Rev B`, `1+200` vs `1+201`, or `2` plan copies → `insufficient_evidence` |
| `test_indian_number_formatting_and_security_edge_cases` | Indian `2,2,3` lakhs (`1,25,000`) vs single-comma guard | `IND-1` (`1,25,000 × 10 = 12,50,000`) `pass`; `IND-2` (`12,00,000`) `fail` |
| `test_chainage_notation` | Stationing regex bounds | `CH. 121 + 058` → `121058`; `CH 121 + 1058` → `None`; `KM 121O58` → `None` |

### 7.2 Operational Failure Modes & Diagnostic Responses

| Failure Condition | Module & Line | Exact System Behavior | Operator Remediation |
| --- | --- | --- | --- |
| Dimension line has $> 3,500$ vector segments on dense CAD sheet | `dimensions.py:39–40, 48–49` | `overflow = True`; skips vector pairing cleanly without OOM | Inspect page via `/evidence/{bid}/preview` or crop sheet into vector sub-drawings |
| Dimension text overlaps two horizontal lines within $16\text{ pt}$ | `dimensions.py:62–63` | `len(matches) != 1` → skips ambiguous pairing | Officer maps exact value manually via `RegionReview` (`mapped`) |
| Crossing preview submitted after underlying BOQ/take-off changed | `api.py:1091–1092` | Raises `HTTP 409` (`'The reviewed inputs changed. Reload the crossing.'`) | Reload `/crossings` to obtain current `(revision, version)` before previewing |
| WebGL context unavailable on low-spec browser | `corridor3d.tsx:420–424, 722–724` | Catches constructor error and renders explicit fallback prompt | Switch to Schematic (`overview.tsx`) or MapLibre (`visual/map.tsx`) corridor view |
| OCR / Poppler absent during PDF preview | `api.py:555–556` | Returns `HTTP 503` (`'The page renderer is unavailable...'`) | Download exact original PDF via `GET /sources/{sid}/original` |
