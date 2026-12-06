# Functionality (iii): Technical Schedule Validation — Functioning Documentation

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**Primary Backend Modules:** [`backend/marg/validation.py`](file:///d:/MARG.io/backend/marg/validation.py), [`backend/marg/crossings.py`](file:///d:/MARG.io/backend/marg/crossings.py), [`backend/marg/dimensions.py`](file:///d:/MARG.io/backend/marg/dimensions.py), [`backend/marg/curve_register.py`](file:///d:/MARG.io/backend/marg/curve_register.py), [`backend/marg/pdf_layout.py`](file:///d:/MARG.io/backend/marg/pdf_layout.py), [`backend/marg/extraction.py`](file:///d:/MARG.io/backend/marg/extraction.py), [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py)  
**Primary Frontend Modules:** [`frontend/src/visual/corridor3d-data.ts`](file:///d:/MARG.io/frontend/src/visual/corridor3d-data.ts), [`frontend/src/crossings.tsx`](file:///d:/MARG.io/frontend/src/crossings.tsx), [`frontend/src/review.tsx`](file:///d:/MARG.io/frontend/src/review.tsx)

---

## 1. Module Topology & Runtime Architecture

The Technical Schedule Validation subsystem executes as a deterministic, multi-stage pipeline transforming raw multi-format DPR uploads (`PDF`, `CSV`, `TSV`, `XLSX`, `XLSM`, `DOCX`, `PPTX`, `GeoJSON`, `DXF`, `TXT`, `ZIP`) into normalized `Decimal` facts, reference-system-isolated canonical assets, cross-source comparison proofs, horizontal curve reconciliations (`X04`), and 10-slot crossing commitment dossiers (`U-04`, `U-09`, `U-11`).

```mermaid
flowchart LR
    Upload["POST /projects/{id}/uploads<br/>(api.py)"] --> Extract["extraction.extract()<br/>identify(), safe_zip(), extract_pdf()"]
    Extract --> Layout["pdf_layout.py<br/>inspect_layout(), table_rows(), residuals()"]
    Extract --> Vector["dimensions.page_content()<br/>Witness lines + metric labels"]
    Extract --> Curves["curve_register.curve_records()<br/>curve_schedule & curve_plan"]
    Layout & Vector & Curves --> Facts["validation.source_facts()<br/>FIELDS / ALIAS / normalize()"]
    Facts --> Assets["validation.facts_and_assets()<br/>system:ASSET_ID, station & GPS consensus"]
    Assets --> Eval["validation.evaluate()<br/>SPAN, WIDTH, compare, X04"]
    Eval --> Rev["validation.revision()<br/>SHA-256 fingerprints, check_results"]
    Extract --> Index["crossings.EvidenceIndex<br/>schedule_keys & passages"]
    Index --> Desc["crossings.describe()<br/>10-slot SLOTS, questions[], quantities()"]
    Rev & Desc --> UI["Frontend SPA<br/>Proof Dialog, 3D Corridor Twin, Crossings"]
```

![Technical Schedule & Cross-Document Reconciliation Architecture](../../assets/diagrams/arch_10_schedule_reconciliation.png)

### 1.1 Responsibility Matrix Across Source Files

| Module | Lines | Core Functions / Classes | Responsibility in Technical Schedule Validation |
|---|---|---|---|
| `backend/marg/validation.py` | 521 | `normalize()`, `source_facts()`, `facts_and_assets()`, `make_fact()`, `evaluate()`, `curve_plan_checks()`, `numeric_check()`, `revision()`, `revision_checks()` | Canonical field mapping (`FIELDS`/`ALIAS`), exact `Decimal` unit/chainage conversion, `(system, asset_id)` assembly, cross-role comparison, `X04` curve checks, and incremental revision state machine |
| `backend/marg/crossings.py` | 205 | `EvidenceIndex`, `new_case()`, `edit()`, `quantities()`, `describe()`, `draft_impact()`, `suggestions()` | 10-slot crossing lifecycle (`SLOTS`), candidate schedule/village/road matching, duplicate passage detection, chainage-system mapping gates, and rectangular concrete cost previews |
| `backend/marg/dimensions.py` | 69 | `page_content()` | Low-level PDF content-stream geometry walker extracting horizontal vector dimension lines bounded by vertical witness lines |
| `backend/marg/curve_register.py` | 49 | `curve_records()` | Parses 12-column horizontal curve schedule tables and inline `PLAN` annotations (`R=`, `Ls=`, `e=`, `PI`) plus title-block revision tokens |
| `backend/marg/pdf_layout.py` | 134 | `previews()`, `inspect_layout()`, `residuals()`, `table_rows()` | Bounded Poppler page rendering, affine-transformed text runs and `/Image` XObjects, Y-clustered table reconstruction with continuation tracking, and `32×32` residual ink detection |
| `backend/marg/extraction.py` | 564 | `identify()`, `safe_zip()`, `geo_features()`, `unpack_rows()`, `text_rows()`, `ocr()`, `extract_pdf()`, `extract()` | Format sniffing, zip-bomb defense, GeoJSON alignment ingestion, mixed-page OCR cropping, and `ITEM_LIMIT = 40000` / `> 120` page batch delegation |
| `backend/marg/api.py` | 1,112 | `upload()`, `commit_upload()`, `overview()`, `get_facts()`, `review_region()`, `run_validation()`, `decision()`, `crossing_register()`, `review_crossing()`, `crossing_preview()` | RBAC (`EDITOR`, `READ`, `ROLES`), optimistic concurrency locks (`409`), officer verification gates, and audit event emission |
| `frontend/src/visual/corridor3d-data.ts` | 339 | `buildCorridorSceneData()`, `projectPoints()`, `resolveTone()`, `sampleAlongPolyline()`, `terrainHeightAt()` | Projects WGS84 alignments and located assets into local 3D world space, interpolates missing coordinates by chainage, and maps audit tones |

![MARG Innovation Proof-Carrying Validation Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

---

## 2. Canonical Schema Normalization & Unit Conversion (`validation.py`)

Before any cross-document comparison can execute, heterogeneous headers and mixed-unit literals must be mapped into a single canonical type system. `backend/marg/validation.py` defines `FIELDS`, `ALIAS`, `METRIC`, `STATIONS`, and `NUMERIC` (lines 10–37).

### 2.1 Field Dictionary (`FIELDS` & `ALIAS`)

`FIELDS` maps 31 canonical internal keys to accepted header aliases (after `re.sub(r'[^a-z0-9]+', '_', raw.lower()).strip('_')`):

```python
FIELDS = {
    'asset_id': ('asset_id', 'structure_id', 'bridge_id', 'item_id', 'item_code'),
    'span_m': ('span_m', 'span_ft', 'span', 'span_length_m'),
    'clear_span_m': ('clear_span_m', 'clear_span'),
    'overall_length_m': ('overall_length_m', 'overall_length'),
    'width_m': ('width_m', 'width_ft', 'width'),
    'chainage_m': ('chainage_m', 'chainage', 'station'),
    'chainage_system': ('chainage_system', 'station_system'),
    'asset_type': ('asset_type', 'structure_type'),
    'quantity': ('quantity', 'qty'),
    'rate': ('rate', 'unit_rate'),
    'analysis_rate': ('analysis_rate',),
    **{k: (k,) for k in ('component_quantity', 'component_rate', 'component_amount', 'direct_cost')},
    'amount': ('amount', 'total_amount'),
    'latitude': ('latitude', 'lat'),
    'longitude': ('longitude', 'lon', 'lng'),
    'radius_m': ('radius_m',),
    **{k: (k,) for k in ('transition_m', 'circular_length_m', 'superelevation_pct', 'deflection_deg',
                         'pi_station', 'ts_station', 'sc_station', 'cs_station', 'st_station')},
    'gradient_pct': ('gradient_pct',),
    'elevation_m': ('elevation_m',),
}
```

- **Metric Length Set (`METRIC`):** `{'span_m', 'clear_span_m', 'overall_length_m', 'width_m', 'chainage_m', 'radius_m', 'elevation_m', 'transition_m', 'circular_length_m'}`.
- **Station Set (`STATIONS`):** `{'pi_station', 'ts_station', 'sc_station', 'cs_station', 'st_station'}`.
- **Generic Pass-Through Keys:** Any column header not present in `ALIAS` is retained as `f'generic.{alias}'` (e.g., `generic.inspection_note`, `generic.printed_revision`, `generic.component_count`), preserving non-rule metadata for search (`/facts?q=...`) and specialized checks (`X04`, `B02`–`B04`).

### 2.2 Exact `Decimal` Guard & `normalize(key, alias, raw)` Rules

All numeric parsing avoids IEEE-754 binary floating-point rounding via Python's `decimal.Decimal` (`decimal()` enforces `number.is_finite() and abs(number) <= Decimal('1e15')`, returning `None` on `NaN`, `Infinity`, overflow, or `InvalidOperation`).

`normalize(key, alias, raw)` executes the following deterministic pipeline (`validation.py` lines 53–87):

1. **Non-Numeric Pass-Through:** If `key not in NUMERIC`, returns `(str(raw).strip(), None)`.
2. **Comma Disambiguation (Western vs. Indian `2,2,3` vs. Ambiguous Decimal):**
   When `',' in text`:
   - Western regex: `r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?'`
   - Indian `2,2,3` regex: `r'[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?'`
   - If neither matches, **or** if `text.count(',') == 1 and '.' not in text` (for example `'3,50'`, which is ambiguous between European decimal `3.50` and an abbreviated thousands group), `normalize()` returns `(None, None)`.
   - Otherwise, commas are stripped (`text = text.replace(',', '')`).
3. **Chainage & Station Conversion (`chainage_m` or `key in STATIONS`):**
   - Plus-notation regex: `r'(?:(?:ch\.?|km)\s*)?(\d+)\s*\+\s*(\d{1,3}(?:\.\d+)?)'` (`re.I`) → computes `Decimal(km_part) * 1000 + Decimal(m_part)`, unit `'m'`. Note that `\d{1,3}` strictly rejects malformed meters `>= 1000` such as `'CH 121 + 1058'`.
   - Kilometer regex: `r'km\s+(\d+(?:\.\d+)?)'` (`re.I`) → computes `Decimal(km_val) * 1000`, unit `'m'`.
   - For `key in STATIONS`, if neither station regex matches, returns `(None, None)` immediately (station columns cannot accept bare dimensionless floats without `+` or `km` notation).
4. **Metric Unit Scaling (`key in METRIC`):**
   - Matches `r'([+-]?[0-9]+(?:\.[0-9]+)?)\s*(m|mm|cm|km|ft)?'` (`re.I`).
   - Infers unit if omitted **only** when the column alias encodes it (`'m'` if `alias.endswith('_m')`, `'ft'` if `alias.endswith('_ft')`). If both explicit unit suffix and alias suffix are absent (e.g., bare `'span'` header with value `'30'` without `'m'`), `unit` is `None` and `normalize()` returns `(None, None)` to avoid silent unit assumptions.
   - Multiplies `value` by exact `Decimal` conversion factors:
     - `'m'` → `Decimal('1')`
     - `'mm'` → `Decimal('.001')`
     - `'cm'` → `Decimal('.01')`
     - `'km'` → `Decimal('1000')`
     - `'ft'` → `Decimal('.3048')`
   - Returns `(str(scaled_value), 'm')`.
5. **Dimensionless & Percentage/Degree Fields:**
   Assigns unit `'%'` for `gradient_pct` / `superelevation_pct` (stripping trailing `'%'`), `'deg'` for `deflection_deg`, or `None` for quantities/rates/amounts/lat/lon.

#### Worked Normalization Verification Table

| Input `(key, alias, raw)` | Regex / Branch Hit | Output `(value, unit)` | Rationale |
|---|---|---|---|
| `('chainage_m', 'chainage', 'CH. 121 + 058')` | Station `+` regex | `('121058', 'm')` | `121 * 1000 + 058 = 121058` |
| `('chainage_m', 'chainage', 'KM 121.058')` | `km` regex | `('121058.000', 'm')` | `121.058 * 1000` preserves Decimal scale |
| `('chainage_m', 'chainage', 'CH 121 + 1058')` | Station regex fails (`1058` is 4 digits); `METRIC` fails | `(None, None)` | Prevents silent chainage wrap-around error |
| `('chainage_m', 'chainage', 'KM 121O58')` | Letter `O` fails numeric regex | `(None, None)` | Rejects OCR `0`/`O` substitution |
| `('width_m', 'width_m', '3,50')` | `text.count(',') == 1 and '.' not in text` | `(None, None)` | Rejects ambiguous European comma decimal |
| `('span_m', 'span_ft', '100')` | `alias.endswith('_ft')` → `100 * 0.3048` | `('30.4800', 'm')` | Exact Imperial-to-SI conversion |
| `('quantity', 'quantity', '1,25,000')` | `indian` 2,2,3 regex | `('125000', None)` | Indian lakhs/crores grouping accepted |

---

## 3. Source Fact Materialization & Asset Assembly (`source_facts` & `facts_and_assets`)

### 3.1 Row-Level Identity & Formula Quarantine (`source_facts`)

`source_facts(source)` (`validation.py` lines 94–120) iterates over `source['records']` with row index `row = 0, 1, ...`:
1. Normalizes each record cell header via `re.sub(r'[^a-z0-9]+', '_', b['field'].lower()).strip('_')`. Note that `extraction.unpack_rows()` may suffix dictionary keys in `record['fields']` (e.g., `quantity_R2C3`) when duplicate headers occur on one sheet, while keeping the original `b['field']` on the physical cell so both columns still normalize to `key='quantity'` and trigger ambiguity protection.
2. Computes `identities` (unique non-empty uppercase `asset_id` values in the row) and `systems` (unique non-empty lowercase `chainage_system` values in the row).
3. Sets `identity = f'{next(iter(systems), "unspecified")}:{next(iter(identities))}'` **only** when `len(identities) == 1 and len(systems) <= 1` and neither `asset_id` nor `chainage_system` carries a `formula`.
4. Calls `normalize(key, alias, block.get('numeric_value', block['raw']))` — using `numeric_value` if pre-parsed by `cost_register.py`, else `block['raw']`.
5. Invokes `make_fact(block, source, key, value, unit, identity, row)`.
6. Propagates `section_role` (`curve_schedule`, `curve_plan`, `boq`, `rate_analysis`, `rate_component`) onto `fact['section_role']` and overrides `fact['role']`.
7. **Formula Quarantine:** If `block.get('formula')` is truthy (an Excel `<f>` element was present in OOXML), immediately applies `fact.update(usable=False, status='unresolved')`.
8. After all structured records, any standalone blocks in `source['blocks']` not already yielded are emitted as `generic.{field}` facts with `row=None`.

### 3.2 Fact Usability Contract (`make_fact`)

In `make_fact()` (`validation.py` lines 167–174), a fact is marked `usable=True` **if and only if**:
1. `value is not None` (normalization succeeded); **AND**
2. `not block.get('review_required')` (not an unverified OCR candidate, vector dimension candidate, embedded image, or unassigned residual region); **AND**
3. Either `source['status'] == 'parsed'`, **OR** all three partial-source exemptions hold:
   - `source['status'] == 'partial'`;
   - `block.get('method') in ('native_pdf', 'native_office', 'officer_verified')`;
   - `'coverage' in source or any('lack native text' in issue for issue in source['diagnostics'])`.

This exact boolean predicate is why mixed PDFs (`mixed-report.pdf`, `Mixed.pdf`, `Mixed GAD.pdf`) can safely expose their verified native vector table cells (`method='native_pdf'`) and officer-mapped regions (`method='officer_verified'`) to the validation engine while keeping unverified OCR candidates (`method='ocr'`, `review_required=True`) strictly quarantined (`usable=False`).

### 3.3 Canonical Asset Assembly (`facts_and_assets`)

```python
def facts_and_assets(sources, retained=()):
```
1. **Incremental Retention:** If `retained` facts are supplied (during a partial source replacement where `NORMALIZATION_VERSION` matches), `by_source.get(source['id'])` reuses already-normalized facts for unchanged sources instead of re-running `source_facts()`.
2. **Row Grouping & Asset Dictionary:** Facts for each source are grouped by `f['row']` via `itertools.groupby`. Rows with `identity is None` (e.g., `row=None` blocks or multi-ID rows) are appended to `facts` without creating an asset entry.
3. **Asset Metadata Accumulation:**
   - `asset = assets.setdefault(identity, {'id': identity, 'label': label, 'system': system, 'chainage': None, 'type': 'Asset', 'point': None})`
   - `asset['type']` updates from usable `asset_type` facts.
   - `stations[identity]` collects `Decimal(fact['value'])` from usable `chainage_m` facts (`source['role'] == 'schedule'`) and usable `pi_station` facts (`fact['role'] == 'curve_schedule'`).
   - `coordinates` on each `schedule` or `alignment` row collects `Decimal(fact['value']) if fact['usable'] else None` for `latitude` and `longitude`. Only if `len(lat) == len(lon) == 1` and `None not in lat` and `None not in lon` and `-90 <= y <= 90` and `-180 <= x <= 180` is `point = (x, y)` added to `points[identity]`; otherwise `None` is added to poison consensus.
4. **Consensus Resolution & Sorting:**
   - `assets[identity]['chainage'] = float(next(iter(values)))` iff `len(values) == 1`.
   - `assets[identity]['point'] = list(map(float, next(iter(candidates))))` iff `len(candidates) == 1 and None not in candidates`.
   - Returns `(facts, sorted(assets.values(), key=lambda a: (a['chainage'] is None, a['chainage'] or 0, a['label'])))`.

---

## 4. Cross-Source Comparison Engine & Curve Reconciliation (`evaluate` & `curve_plan_checks`)

### 4.1 Evaluation Indexing & Incremental Cache (`evaluate`)

`evaluate(project, facts, assets, previous=None)` (`validation.py` lines 195–260) builds two in-memory indexes in $O(|F|)$ time:
- `indexed[(fact['asset'], fact['role'], fact['key'])] -> list[fact]`
- `rows[(fact['source'], fact['row'])][fact['key']] -> list[fact]` (for `fact['role'] == 'boq'` and `fact['row'] is not None`)

For every check, the inner closure `calculate(rule, asset, category, inputs, count, unique=True, key=None)` verifies whether an existing check in `previous` can be reused verbatim without re-running `Decimal` arithmetic:

```python
if (old and old['rule_version'] == rule.get('version', 1) and old['category'] == category
        and [i['id'] for i in old['inputs']] == [i['id'] for i in inputs]
        and old.get('unique_inputs') == unique):
    return old.copy()
```

This guarantees that replacing a single drawing in a 1,600+ page DPR only re-computes checks whose input block IDs or uniqueness invariants actually changed.

### 4.2 Schedule vs. Drawing & Report Comparison Loop

For each active rule with `rule['operator'] == 'compare'` (`SPAN`, `WIDTH`, or officer-activated custom `compare` rules):
1. Iterates through every canonical `asset` in `assets`.
2. Checks `relevant = any(indexed[asset_id, role, key] for role in ('schedule', 'drawing', 'report') for key in (rule['field'], 'asset_id'))`. Assets completely unrelated to structure/alignment schedules (such as BOQ-only items `E-01`..`E-04`) are skipped rather than generating spurious `insufficient_evidence` noise.
3. For each counterpart `role in ('drawing', 'report')` present in `project['manifest']` or `source_roles`:
   - `left = indexed[asset_id, 'schedule', rule['field']]`
   - `right = indexed[asset_id, role, rule['field']]`
   - If `asset['system'] == 'unspecified' and left and right`: immediately emits `insufficient_evidence` (`'Verify asset identity: chainage reference system is unspecified.'`).
   - Otherwise calls `calculate(rule, asset_id, f'schedule vs {role}', left + right, 2, len(left) == 1 and len(right) == 1)`.

### 4.3 Pure Decimal Operator Semantics (`numeric_check`)

`numeric_check(rule, asset, comparison, facts, count, unique=True)` (`validation.py` lines 385–408) enforces strict pre-conditions before executing any arithmetic:

```python
inputs = [fact for fact in facts if fact['usable'] and fact['locator']]
values = [decimal(fact['value']) for fact in inputs]
if not unique or len(inputs) != count or len(inputs) != len(facts) or any(value is None for value in values):
    return make_check(rule, asset, comparison, 'insufficient_evidence', facts,
                      'Required comparable values are missing, ambiguous or unverified.')
```

Notice `len(inputs) != len(facts)`: if **any** input fact in `facts` is unusable (`usable=False`, e.g., an Excel formula or unverified OCR cell) or lacks a `locator`, the entire check abstains immediately. When all preconditions pass, `numeric_check()` branches by operator:
- **`compare`:** Computes `delta = abs(a - b)`, `fail = delta > Decimal(rule['tolerance'])`, and formats trace `f'|{a} − {b}| = {delta.normalize():f} {unit}. Tolerance {tolerance} {unit}.'`.
- **`product`:** Computes `expected = quantity * rate`, `delta = abs(expected - declared)`, `fail = delta > tolerance`.
- **`minimum`:** Evaluates `values[0] + tolerance < Decimal(rule['minimum'])`.

### 4.4 Curve Schedule vs. Plan Engine (`curve_register.py` & `curve_plan_checks`)

`curve_register.curve_records(runs, page)` (`curve_register.py` lines 16–49) detects two distinct sections on native PDF pages:
1. **12-Column Curve Schedule (`section_role='curve_schedule'`):**
   ```python
   COLUMNS = {
       'curve': 'asset_id', 'pi ch': 'pi_station', 'delta (deg)': 'deflection_deg',
       'r (m)': 'radius_m', 'ls (m)': 'transition_m', 'e (%)': 'superelevation_pct',
       'ts': 'ts_station', 'sc': 'sc_station', 'cs': 'cs_station', 'st': 'st_station',
       'lc (m)': 'circular_length_m', 'dir': 'direction'
   }
   ```
   Rows matching all 12 column X-bands (`x >= left - 3` and `x < next_left - 2`) with `asset_id` matching `[A-Z][A-Z0-9]*-\d+` emit `curve_schedule` records.
2. **Inline Plan Annotation (`section_role='curve_plan'`):**
   Matches `PLAN` regex on individual text runs:
   `(?P<asset_id>[A-Z][A-Z0-9]*-\d+)\s+R\s*=\s*(?P<radius_m>NUMBER)\s*m\s+Ls\s*=\s*(?P<transition_m>NUMBER)\s*m\s+e\s*=\s*(?P<superelevation_pct>NUMBER)\s*%\s+PI\s+(?P<pi_station>\d+\+\d{3}(?:\.\d+)?)\b`
3. **Title-Block Revision Tagging:** Captures `(?:\bDoc\.\s*No\..*?\bRev\s+|\bREV\s*:\s*)([\w.-]+)\s*$` as `printed_revision` when uniquely present (`len(revisions) == 1`) on the page.

`curve_plan_checks(facts, lineage)` (`validation.py` lines 263–291) groups records by `(source, asset)` and checks `asset_id`, `generic.printed_revision`, and `pi_station` for 1-to-1 usability and equality before emitting three `X04` checks (`radius_m`, `transition_m`, `superelevation_pct`) keyed deterministically by `json.dumps(['X04', lineage[source], asset, key], separators=(',', ':'))`.

---

## 5. Vector Dimension Extraction & PDF Layout Engine (`dimensions.py` & `pdf_layout.py`)

A major technical innovation in MARG is extracting measurable span/length dimensions directly from **vector PDF graphics operators** without relying on fragile raster OCR or guessing which CAD line a text label belongs to.

![Vector Dimension Extraction and Crossing Dossier Architecture](../../assets/diagrams/arch_03_vector_dimension_crossings.png)

### 5.1 Vector Witness-Line & Dimension Algorithm (`dimensions.page_content`)

In `backend/marg/dimensions.py` (lines 7–69), `page_content(page, number, drawing)` inspects vector drawings when `drawing=True`, `not page.rotation`, and the page does not contain `/XObject` blocks (`resources and '/XObject' in resources.get_object()`):

1. **Affine Coordinate Transform (`point(x, y, matrix)`):** Maps PDF user-space path coordinates through the Current Transformation Matrix `(a, b, c, d, e, f)` via $(x', y') = (ax + cy + e, bx + dy + f)$.
2. **Graphics Operator State Machine (`operand(op, args, cm, tm)`):**
   - `b'm'` (moveto): sets `cursor = point(*args, cm)`.
   - `b'l'` (lineto): appends `(*cursor, *end)` to `pending` when finite, updates `cursor`.
   - `b'S'`, `b's'`, `b'B'`, `b'B*'`, `b'b'`, `b'b*'` (stroke/fill-stroke): commits `pending` into `segments` and clears `pending`.
   - `b'n'`, `b'f'`, `b'F'`, `b'f*'` (no-op / fill-only): discards non-stroked `pending` paths.
   - `b'c'`, `b'v'`, `b'y'`, `b'h'`, `b're'`: resets `cursor = None` (curves/rectangles are excluded from simple straight witness lines).
   - **Complexity Circuit Breaker:** If `len(pending) + len(segments) > 3500`, sets `overflow = True` and returns `(text, [])` to guarantee bounded latency on dense CAD exports.
3. **Metric Label Collection (`label(text, cm, tm, font, size)`):** Captures up to `300` runs matching `r'\d+(?:\.\d+)?\s*(?:m|mm|cm)'` at `(tm[4], tm[5])` transformed by `cm`.
4. **Geometric Witness-Line Matching:**
   - Identifies vertical witness lines: `abs(u - x) < 0.5` and `abs(v - y) >= 4`, bucketed by `round(x)`.
   - Helper `witness(x, y)` verifies a vertical segment spans `[y - 1, y + 1]` within `x ± 1` pt (`range(round(x)-1, round(x)+2)`).
   - Identifies horizontal dimension lines: `abs(y - v) < 0.5` and `abs(x - u) >= 10` where **both endpoints** `(x, y)` and `(u, y)` touch vertical witness lines (`witness(x, y) and witness(u, y)`).
   - Pairs each metric label `(raw, x, y)` against horizontal dimension lines `(a, b, c)` where `a < x < c` and `0 <= y - b <= 16`.
   - **Strict Uniqueness:** Only emits a `dimension candidate` block when `len(matches) == 1`. Attaches up to `120` surrounding line segments (`context`) within `[a-16, c+16] × [b-20, y+20]` so the UI can render the vector geometry alongside the PDF crop.
5. **Quarantine Until Officer Verification:** In `extract_pdf()` (`extraction.py` lines 249–259), every extracted `dim` block is normalized to page `bbox`, tagged with `review_required=True` and `candidates=['clear_span_m', 'overall_length_m']`, ensuring officers explicitly confirm whether a vector line represents clear span or overall length (or link it directly to a crossing `drawing` slot, as in `Crossing GAD.pdf` where `'25 m'` has `line = [40, 115, 180, 115]` and `'30 m'` has `line = [180, 115, 340, 115]`).

### 5.2 Native PDF Layout, Table Continuation & Residual Ink (`pdf_layout.py`)

`backend/marg/pdf_layout.py` complements vector extraction with three bounded visual-accounting primitives:
- **`inspect_layout(page)`:** Walks text runs (`text_run`, capped at `40,000` cells) and painted images (`b'Do'` with `/Subtype == '/Image'` or `b'INLINE IMAGE'`, capped at `1,000` images), transforming coordinates into normalized top-left `[left, top, right, bottom]` bounding boxes in `[0, 1]`.
- **`table_rows(cells, prior, page_no)`:** Clusters cells into horizontal rows (`abs(lines[-1][0][1] - cell[1]) <= 2`), checks for explicit continuation markers (`\bcontinu(?:ed|ation)\b`, carrying forward `prior` header only when present), recognizes headers containing both an `asset_id` alias and a key numeric field (`span_m`, `width_m`, `quantity`, `rate`, `amount`, `chainage_m`), aligns cells within `±4 pt` of header X-positions, and flags any multi-cell numeric lines failing alignment as `unmapped columns` review regions.
- **`residuals(image, covered)`:** Renders a `768 px` grayscale preview via Poppler `pdftoppm`, masks out all covered native text and `/Image` bounding boxes (`fill=255` with `2 px` padding), thresholds ink (`p < 205`), downsamples to a `32×32` `BOX` grid (`grid.getpixel((x, y)) >= 3`), and runs 4-connected BFS to emit `unassigned visual region` bounding boxes. This guarantees **zero unflagged misses** on hybrid or scanned pages (`0` unflagged misses in `evaluate_parsing.py`).

---

## 6. Crossing Appraisal State Machine & `EvidenceIndex` (`crossings.py`)

### 6.1 The 10-Slot Dossier Contract & Validation Rules

`backend/marg/crossings.py` defines the immutable crossing dossier structure:
- **`SLOTS`:** `('request', 'decision', 'mapping', 'schedule', 'drawing', 'takeoff', 'boq', 'omission', 'exclusion', 'response')`
- **`DECISIONS`:** `('requested', 'conditional', 'approved', 'rejected')`
- **`ROLES`:** `{'schedule': {'schedule'}, 'drawing': {'drawing'}, 'boq': {'boq'}, 'omission': {'schedule'}}`

When `crossings.edit(case, edit, index, active, revision, actor)` applies an officer modification:
1. **Optimistic Concurrency Check:** Rejects with HTTP `409 Conflict` if `prev['version'] != edit.version or revision != edit.revision`.
2. **Slot & Active-Source Guard (`422`):** Rejects if `slot not in SLOTS`, if `slot == 'request'` is cleared, if the target `block` does not belong to an `active` source, if `slot in ROLES` and `source['role'] not in ROLES[slot]`, or if `slot == 'schedule'` points to a block without structured `index.rows`.
3. **Origin Provenance Guard (`422`):** When `edit.origin` is provided (linking a secondary mention back to its originating consultation document), `origin` must reside in a **different** active source (`origin[0]['id'] != entry[0]['id']`).
4. **Mutual Exclusion (`schedule` vs. `omission`):** Linking `schedule` automatically pops `omission` (and `origins['omission']`), and linking `omission` automatically pops `schedule` (and `origins['schedule']`).
5. **Decision Invariants:** Setting `slot == 'decision'` enforces `state in DECISIONS`, requires a non-empty `condition` when `state == 'conditional'`, and requires `authority` whenever a decision block is linked.
6. **Append-Only History:** Appends a new version entry (`version = prev['version'] + 1`) rather than mutating prior history, preserving point-in-time replay via `GET /crossings?revision=1`.

### 6.2 `EvidenceIndex` Candidate Matching & Repeat Detection

`EvidenceIndex(project, suggestions=False)` builds four in-memory indexes across all `project['sources']`:
- `self.blocks[block_id] = (source, block)` — O(1) resolution of any immutable block ID.
- `self.rows[block_id] = row['fields']` — maps any cell block back to its sibling cells in the same table row.
- `self.schedule_keys[(key, normalized_value)]` — when `suggestions=True` and `source['role'] == 'schedule'`, indexes `asset_id`, `village`, and `road_name` (casefolded) to the row's `asset_id` block ID.
- `self.passages[normalized_10plus_word_text]` — indexes whitespace-collapsed passages of `>= 10` words to detect copied/repeated text across independent active documents (`repeats[]` in `describe()`, e.g., `Minutes-report.csv` vs. `Annex-report.txt` for `Old name`).

In `describe(case, version, index, active)`:
- If `state in ('approved', 'conditional')` and neither `'schedule'` nor `'omission'` is currently valid, `describe()` queries `index.schedule_keys` using the request row's `crossing`/`asset_id`/`case['title']`, `village`, and `road_name`, returning `candidates = [{'evidence': index.ref(key, active), 'basis': fields}, ...]` without mutating `links`.
- `questions[]` synthesizes exact appraisal blockers:
  - Missing current `request` or `decision` (`state == 'requested'`);
  - Unresolved `condition` when `state == 'conditional'`;
  - Missing `schedule`, `drawing`, `takeoff`, or `boq` when `state == 'approved'` and `'exclusion' not in valid` (with `omission` emitting `'Confirmed schedule omission: request a revised structure schedule or a signed scope exclusion.'`);
  - Missing `mapping` when `requested_system and system and requested_system != system`;
  - Incompatible take-off/BOQ units or rates when both `takeoff` and `boq` are linked but `quantities()` returns `None`.

### 6.3 Rectangular Concrete Take-Off Cost Engine (`quantities` & `draft_impact`)

`quantities(index, takeoff, boq)` (`crossings.py` lines 99–114) verifies commercial compatibility across the `takeoff` (`other`) and `boq` (`boq`) slots:
1. Both sources must have `status == 'parsed'`.
2. `measure.get('item_id')` must be non-empty and equal to `price.get('item_id')` (e.g., `'12.3'`).
3. `price.get('unit')` must be `'m3'` or `'m³'` and `price.get('currency') == 'INR'`.
4. `length_m`, `width_m`, `depth_m` must all be strictly positive `Decimal` values (`> 0`), and `rate`/`unit_rate` must be non-negative `Decimal` (`>= 0`).
5. Computes `volume = length * width * depth` (exact `Decimal` string) and returns `{'item': ..., 'volume': ..., 'rate': ..., 'dimensions': ...}`.

`draft_impact(cost, dimensions)` validates `0 < v <= 100000` for all three dimensions in metres, computing:
$$\text{after} = d_0 \times d_1 \times d_2, \quad \Delta V = \text{after} - V_{\text{baseline}}, \quad \Delta \text{INR} = \Delta V \times \text{rate}$$
For `U-04` (`20 × 6 × 1 = 120 m³`, `rate = 8000 INR/m³`):
- Draft `['20', '6', '1.2']` → `volume='144'`, `delta='24'`, `amount='192000'`.
- Draft `['23', '6', '1']` → `volume='138'`, `delta='18'`, `amount='144000'`.

If a superseding BOQ changes the rate (e.g., replacing `Crossing BOQ.csv` `8000` with `7000` while the crossing `boq` slot still points to the superseded source ID), `valid` drops `'boq'`, `updated['links']['boq']['current']` becomes `False`, `updated['cost']` becomes `None`, and any stale preview call against the old `revision` fails with HTTP `409 Conflict`, while `GET /crossings?revision=1` still reproduces the historical `rate = '8000'` snapshot.

![U-04 Crossing Schedule Dossier & Commercial Preview](../../assets/screenshots/04-crossings-u04.png)

---

## 7. Revision Recheck & Observation Lifecycle Mechanics (`validation.py` & `api.py`)

`revision(project, changed)` (`validation.py` lines 457–521) executes an atomic workspace state transition inside `repo.change()` whenever sources are uploaded, replaced, officer-reviewed, or rules are activated:

1. **Policy & Compatibility Fingerprinting:**
   - Computes `policy = sha256(json.dumps([project['manifest'], active_rules], sort_keys=True).encode()).hexdigest()`.
   - Checks `compatible = prior.get('normalization_version') == 7` (`NORMALIZATION_VERSION`).
   - If `same_sources and prior.get('policy') == policy` (e.g., `POST /validation-runs` with no new sources or rule changes), MARG **skips** both `facts_and_assets()` and `evaluate()`, cloning `checks` with `changed=False` and pointing `metadata['result_set']` to the prior revision's result set (`test_recheck_reuses_normalized_snapshot`).
2. **Incremental Fact Rebuild:**
   - When `changed` is non-empty and `compatible` is `True`, facts belonging to unchanged sources (`f['source'] not in invalidated`) are retained verbatim, and `facts_and_assets()` only re-normalizes `changed` sources before reassembling `assets`.
3. **Proof Fingerprinting & Deduplicated Result Storage:**
   - Each check receives `proof = [rule_version, category, outcome, trace, [i['id'] for i in inputs]]` and `fingerprint = sha256(json.dumps(proof).encode()).hexdigest()`.
   - If `old is not None and old['fingerprint'] == check['fingerprint']` and `compatible`, `check['changed'] = False` and `check['id'] = old['id']` (reusing the stored `check_results[check['id']]` entry).
   - Otherwise `check['changed'] = True`, a fresh UUID is assigned, and `results[check['id']] = check.copy()` is persisted. Revision metadata stores `result_ids` rather than duplicating full check arrays on every revision.
4. **Observation Supersession & Revalidation:**
   - If `check['outcome'] == 'fail'`: if a current observation already exists for `check['key']` and `not check['changed']`, it remains untouched (`continue`). If it changed (e.g., span discrepancy widened or inputs moved), the old observation is marked `current=False, revalidation='superseded', revalidated_revision=number` and a new `machine_proposed` observation is appended.
   - If a previously failing `check['key']` is now `'pass'`, `'insufficient_evidence'`, or absent (`'not_checked'`), the current observation is updated to `current=False, revalidation=outcome, revalidated_revision=number`.
5. **Resolution Gate (`passing_recheck`):**
   `POST /observations/{id}/decisions` with `action='resolved'` verifies `passing_recheck(project, item)` returns a single check in `project['checks']` matching `observation.get('result_key', observation['check']['key'])` with `outcome == 'pass'` and `observation.get('revalidation') == 'pass'`. If not, it raises HTTP `409 Conflict`.

---

## 8. REST API Reference, JSON Contracts & UI Verification

### 8.1 Core Endpoints for Schedule Validation & Crossings

| Method & Endpoint | Auth Role | Purpose | Key Status Codes & Concurrency Guards |
|---|---|---|---|
| `GET /api/v1/projects/{id}` | `READ` (`field` gets tasks/photos only) | Full workspace state (`assets`, `checks`, `observations`, `sources`, `revisions`, `geojson`, `rules`, `boq_coverage`) or lightweight `?summary=true` | `200`, `404` (non-member) |
| `GET /api/v1/projects/{id}/facts` | `READ` | Paginated normalized facts (`?q=&asset=&source=&key=&role=&evidence_only=true&offset=0&limit=100`, max `200`) | `200`, `404` |
| `GET /api/v1/projects/{id}/sources/{sid}/evidence/{bid}/preview` | `READ` | Renders PDF page via `pdftoppm` (`scale=1400`) with `#e55517` bounding box overlay (`PNG`) | `200`, `404`, `503` (renderer unavailable) |
| `POST /api/v1/projects/{id}/sources/{sid}/evidence/{bid}/review` | `EDITOR` | Officer maps unresolved image/OCR/vector dimension region (`disposition`: `mapped` \| `decorative` \| `unreadable`) | `200`, `409` (stale revision / already reviewed), `422` |
| `POST /api/v1/projects/{id}/validation-runs` | `EDITOR` | Forces revalidation pass (`revision(project, [])`) | `200`, `403`, `404` |
| `GET /api/v1/projects/{id}/revisions/{number}` | `READ` | Reconstructs exact point-in-time checks for historical revision via `revision_checks()` | `200`, `404` |
| `POST /api/v1/projects/{id}/observations/{oid}/decisions` | `EDITOR` | Records `confirmed`, `rejected`, `needs_verification`, `clarification_requested`, `resolved`, `reopened` | `200`, `409` (stale `version` or missing passing recheck) |
| `GET /api/v1/projects/{id}/crossings` | `READ` | Returns sorted crossing dossiers (`?revision=&summary=&case_id=`) and `missing[]` report | `200`, `403` (`field` role), `404` |
| `GET /api/v1/projects/{id}/crossing-candidates` | `READ` | Paginated triage feed of unregistered report mentions matching `crossing` + `action` regexes | `200` (`10` items + `more` bool) |
| `POST /api/v1/projects/{id}/crossings` | `EDITOR` | Registers new crossing case from active source passage (`revision` lock) | `201`, `409`, `422` |
| `POST /api/v1/projects/{id}/crossings/{cid}/review` | `EDITOR` | Links/unlinks any of the 10 `SLOTS`, sets `decision` state/authority/condition, or attaches `origin` | `200`, `409` (`version`/`revision` mismatch), `422` |
| `POST /api/v1/projects/{id}/crossings/{cid}/preview` | `READ` | Computes commercial impact (`volume`, `delta`, `amount`) from `dimensions` tuple or `takeoff_csv` | `200`, `409` (`version`/`revision` mismatch), `422` |

### 8.2 Verified Request/Response Example: Crossing Review & Commercial Preview

```json
// POST /api/v1/projects/{id}/crossings/{u04_id}/preview
// Request:
{
  "revision": 1,
  "version": 1,
  "dimensions": ["20", "6", "1.2"]
}

// Response (200 OK):
{
  "volume": "144",
  "delta": "24",
  "amount": "192000"
}
```

```json
// POST /api/v1/projects/{id}/sources/{mixed_source_id}/evidence/{region_id}/review
// Request:
{
  "revision": 1,
  "disposition": "mapped",
  "reason": "Verified both cells against original.",
  "values": {
    "asset_id": "B-42",
    "chainage_system": "design",
    "span_m": "25"
  }
}
```

### 8.3 Officer UI Screens Grounded in Schedule & Geometry Proofs

| UI View | Purpose & Data Binding | Screenshot |
|---|---|---|
| **Proof Comparison Dialog (`/review`)** | Displays `check.inputs[]`, `check.trace`, `fingerprint`, and live PDF crop preview (`/evidence/{block}/preview`) with `#e55517` bbox | ![B-07 Proof Dialog](../../assets/screenshots/03-b07-proof-dialog-pdf.png) |
| **Geometry Profile Scatter (`/modules`)** | Plots normalized `schedule` vs. `drawing` dimensions (`span_m`, `width_m`) across asset chainage | ![Geometry Scatter](../../assets/screenshots/07-geometry-scatter.png) |
| **Corridor Map & Asset Graph (`/modules`)** | Renders `geojson` alignment in MapLibre GL and asset-to-source lineage graph in Cytoscape | ![Corridor Map and Graph](../../assets/screenshots/09-corridor-map-graph.png) |
| **Discrepancy & Cost Impact Summary** | Benchmark chart summarizing detected `SPAN`, `WIDTH`, `X04`, and BOQ cost impacts | ![Detected Discrepancies](../../assets/charts/04_discrepancy_and_cost_impact.png) |

---

## 9. Frontend 3D Corridor Twin & Persistence Architecture (`corridor3d-data.ts` & `repository.py`)

### 9.1 3D Digital Twin Projection (`frontend/src/visual/corridor3d-data.ts`)

`buildCorridorSceneData(project, facts, crossings)` transforms validated backend state into a deterministic Three.js scene without inventing geometry:

1. **Equirectangular Local Metric Projection (`projectPoints`):** Computes bounding-box centroid `(cLng, cLat)` and scales coordinates using `EARTH_R_LAT = 111320` and `cos(cLat * pi / 180)` into a normalized `±140` unit world span (`metersPerUnit = max(1, maxExtent / 140)`).
2. **Audit Tone Lattice (`resolveTone`):**
   - `fail` if any current observation exists or any check has `outcome === 'fail'`;
   - `field` if any assigned task has `state !== 'verified'`;
   - `partial` if any check has `outcome === 'insufficient_evidence'`;
   - `pass` if at least one check passed; else `neutral`.
3. **Structure Placement & Non-Spatial Filtering:**
   - Spatial structures (`Bridge`, `Culvert`, `Underpass`) with valid `asset.point` are placed at `toWorld(asset.point)` with `yaw` derived from the nearest alignment segment (`nearestYaw`).
   - Located assets lacking GPS `point` but possessing a validated `chainage` interpolate along the corridor centerline polyline via `sampleAlongPolyline(centerlineXZ, t)` using normalized chainage fraction $t \in [0, 1]$.
   - Unlocated non-spatial BOQ/take-off items (e.g., `E-01`..`12.3`) are bounded out of the 3D alignment clutter while remaining accessible in `/cost` and `/facts`.
4. **Terrain & Viaduct Elevation (`terrainHeightAt`):** Computes deterministic valley relief flanking the centerline (`valleyDrop` within `22` world units, `outerRise` beyond `24` units) so bridge piers sit naturally on valley slopes while maintaining `60 fps` performance with zero idle React re-renders (diffing rounded screen coordinates before calling `setCallouts` / `setMeasureScreen`).

![3D Corridor Twin & Asset Pinning (B-07)](../../assets/screenshots/05-3d-corridor-b07.png)

### 9.2 Dual-Mode Persistence & Security Boundaries (`repository.py` & `202612020001_marg.sql`)

All state mutations in `validation.py` and `crossings.py` execute inside `Repository.change(project_id, actor, action, job=None)`:
- **Local Mode (`MARG_MODE=local`):** SQLite `BEGIN IMMEDIATE` write lock (`workspace.sqlite3`) + atomic temp-file blob writes under `config.ROOT / 'objects'`.
- **Shared Cloud Mode (`MARG_MODE=shared`):** PostgreSQL `SELECT state FROM workspaces WHERE id=%s FOR UPDATE` inside `marg` schema, append-only `marg.audit` protected by `audit_append_only` trigger, `public.marg_events` Realtime broadcast, `public.marg_members` RLS isolation across all 7 tables, `marg.marg_locations` (`geography(Point, 4326)` GiST) for PostGIS geofencing, and `marg.marg_clause_index` (`tsvector` GIN + `vector(768)` Ollama embeddings) for hybrid clause lookup.

### 9.3 Verified Spatial & Clause-Index SQL Contracts (`202612020001_marg.sql`)

```sql
create table marg.marg_locations (
  project_id text not null references marg.workspaces(id),
  task_id text not null,
  point extensions.geography(Point, 4326) not null,
  primary key (project_id, task_id)
);
create index marg_locations_geo on marg.marg_locations using gist (point);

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

When `GET /clauses?q=...&semantic=true` executes in shared mode (`repository.py` lines 112–129), `Repository.clauses()` runs a single-session hybrid query: first ordering up to 25 results by cosine distance (`embedding OPERATOR(extensions.<=>) %s::extensions.vector`), then backfilling remaining slots up to 25 using `ts_rank(fts, plainto_tsquery('simple', %s))` so partial or offline embedding pipelines never degrade keyword clause retrieval.

### 9.4 Geofenced Field Task Verification (`api.py:location_status`)

When a schedule discrepancy (`observation`) or unlinked `crossing` triggers a site inspection task (`POST /field-tasks`), `assign()` binds `task['target']` from explicit `[longitude, latitude]` or `asset['point']` (e.g., `[73.792, 18.612]` for `design:B-07`). Upon photo upload (`POST /field-tasks/{task_id}/evidence`), `location_status()` evaluates spatial compliance using PostGIS `ST_Distance` in shared mode (or Earth radius $R = 6,371,008.8\text{ m}$ Haversine in local mode):
- **`unverified`:** Missing target/coordinates/timestamps, `accuracy < 0` or `accuracy > max_accuracy` (`30 m` default), or $|\text{captured} - \text{located}| > 60\text{ s}$.
- **`within`:** $\text{distance} + \text{accuracy} \le \text{radius}$ (`100 m` default).
- **`outside`:** $\text{distance} - \text{accuracy} > \text{radius}$.
- **`uncertain`:** Boundary overlap where $\text{distance} - \text{accuracy} \le \text{radius} < \text{distance} + \text{accuracy}$ (e.g., `distance = 95 m, accuracy = 10 m, radius = 100 m` yields `uncertain`, whereas `111 m` yields `outside`).

Idempotency is enforced via `capture_id` (`UUID`) and `request_signature` SHA-256 (`[digest, captured, located, lat, lon, accuracy, notes]`): identical offline retries return `201` with the existing photo record, whereas reusing a `capture_id` for a modified payload returns `409 Conflict`.



---

## 10. Appendix: Complete `B-07` & `U-04` Proof Payloads and Schedule Test Matrix

### 10.1 Worked `B-07` Schedule-vs-GAD Proof & Revision 2 Resolution Trace

Across Revision 1 (`GAD Bridge Register.pdf` = `25 m`) and Revision 2 (`03_revised_gad_register.csv` = `30 m`), `validation.py` produces deterministic, auditable JSON payloads:

```json
// Revision 1 Check Snapshot (SPAN:design:B-07:schedule vs drawing)
{
  "rule": "SPAN",
  "rule_version": 1,
  "category": "schedule vs drawing",
  "outcome": "fail",
  "severity": "Major",
  "tolerance": "0.10",
  "asset": "design:B-07",
  "trace": "|30 − 25| = 5 m. Tolerance 0.10 m.",
  "fingerprint": "sha256(<rule_ver, category, outcome, trace, [fact_sched_id, fact_draw_id]>)",
  "inputs": [
    {"id": "fact_sched_id", "source_name": "Structure Schedule.csv", "role": "schedule", "locator": "CSV · R2C5", "raw": "30", "value": "30", "unit": "m"},
    {"id": "fact_draw_id", "source_name": "GAD Bridge Register.pdf", "role": "drawing", "locator": "Page 1", "raw": "25 m", "value": "25", "unit": "m", "bbox": [0.18, 0.42, 0.27, 0.46]}
  ]
}
```

When `03_revised_gad_register.csv` (`supersedes = gad_r1_id`) is uploaded:
1. `commit_upload()` marks `GAD Bridge Register.pdf` inactive in `project['active']` and adds `03_revised_gad_register.csv`.
2. `revision()` retains all unchanged `schedule` and `boq` facts, extracts `span_m = 30 m` for `design:B-07`, and re-runs `evaluate()` in `0.173 s`.
3. `SPAN:design:B-07` transitions to `outcome = "pass"` (`|30 − 30| = 0 m. Tolerance 0.10 m.`), while the Revision 1 observation (`obs_b07_span_r1`) transitions to `current = False`, `revalidation = "pass"`, `revalidated_revision = 2`, unlocking `can_resolve = True` for explicit officer sign-off.

### 10.2 `crossings.describe()` State Rules & Schedule Validation Test Coverage

| Test Function (`backend/tests/test_workflow.py`) | Schedule / Crossing Invariant Tested | Verified Assertion |
|---|---|---|
| `test_comparison_proof_revision_and_review` | `B-07` (`30` vs `25`), `B-14` missing counterpart, Rev 2 replacement | `B-07` emits `5 m` fail; `B-14` emits `insufficient_evidence`; Rev 2 sets `revalidation='pass'` |
| `test_ambiguous_operands_and_stations` | Duplicate `chainage_m` & `station` columns on one row | `asset['chainage']` set to `None` rather than picking first column arbitrarily |
| `test_crossing_review_and_draft_estimate` | `U-04` vector GAD dimension, `120 m3 -> 144 m3` preview, superseded BOQ `409` | Draft `20×6×1.2` yields `delta='24'`, `amount='192000'`; stale revision preview returns `409` |
| `test_crossing_decision_and_evidence_links` | Candidate schedule discovery, `chainage_system` mismatch, `omission` vs `schedule` | Mismatched system triggers `mapping` question; `omission` clears `schedule` slot atomically |
| `test_crossing_comparison_with_unspecified_identity` | `unspecified:X-07` cross-role comparison | Emits `insufficient_evidence` with `'identity'` abstention trace |
| `test_suggest_renamed_crossing_and_do_not_infer_copied_evidence` | Village-key suggestion & `>= 10`-word repeated passage check | Suggests matching schedule row by `village='Mill'` and flags `repeats[]` without auto-linking |
| `test_officer_pdf_review_acceptance` | Multi-PDF `B-81` (`30` vs `25`) & duplicate `29 m` schedule row | `5 m` fail on unique operands; abstains with all 3 inputs preserved when ambiguous |


### 10.3 Vector Witness-Line Geometry Pairing & `crossings.py` Slot Invariants

To prevent false geometric dimension bindings on complex General Arrangement Drawings, `backend/marg/dimensions.py` (`69` lines) enforces strict coordinate invariants before emitting a candidate drawing dimension:

1. **Unrotated Vector Guard (`L9–L10`):** Pages with `page.rotation != 0` or embedded raster `/XObject` resources are skipped by `page_content()` so vector heuristics never misread scanned or rotated sheets.
2. **CTM Transform & Line Collection (`L11–L37`):** Hooks `visitor_operand_before` for PDF graphics operators `m` (`moveto`), `l` (`lineto`), `re` (`rectangle`), `S`/`s`/`B`/`b`/`f` (`stroke`/`fill`), transforming endpoints through the active transformation matrix `cm` (`_xform`) up to `3,500` segments per page.
3. **Witness-Span Geometry (`L44–L68`):**
   - Vertical witness ticks satisfy `|x1 - x2| < 0.5` and `|y1 - y2| >= 4`.
   - Horizontal dimension spans satisfy `|y1 - y2| < 0.5` and `|x1 - x2| >= 10`.
   - Each horizontal span `[a, c]` at height `b` must have both endpoints within `1.0 pt` horizontally and vertically of two distinct witness ticks, and enclose **exactly one** metric text label (`\d+(?:\.\d+)?\s*(?:m|mm|cm)`) positioned `0 <= y_label - b <= 16`.
   - Up to `120` nearby vector segments (`[a - 24, b - 24, c + 24, b + 36]`) are persisted in `block['dimension']['context']` so `frontend/src/crossings.tsx:Drawing()` renders an exact zoomable SVG proof crop in the officer UI.

### 10.4 Crossing `SLOTS` Completeness & Transition Matrix (`crossings.py`)

| Slot Name | Allowed Source Roles (`ROLES`) | Mutual Exclusion / Prerequisite Rules | Triggered `questions[]` When Absent (`approved`) |
|---|---|---|---|
| `request` | Any active (`parsed`) | Mandatory seed slot; cannot be cleared via `edit()` (`HTTP 422`) | `'Link the crossing consultation request.'` |
| `decision` | Any active (`parsed`) | Sets `state` in `{'requested','conditional','approved','rejected'}`; requires `authority` & (`condition` if `conditional`) | `'Link the consultation decision.'` |
| `mapping` | Any active (`parsed`) | Required whenever `request` and `schedule` cite different `chainage_system` frames | `'Link the chainage equation reconciling X and Y.'` |
| `schedule` | `'schedule'` | Must point to a structured row (`index.rows`); automatically pops `omission` slot | `'Link the structure schedule entry.'` |
| `drawing` | `'drawing'` | Prefers vector GAD dimension blocks (`block['dimension']`) | `'Link the GAD or crossing drawing.'` |
| `takeoff` | Any active (`parsed`) | Requires `item_id`, `length_m > 0`, `width_m > 0`, `depth_m > 0` for cost simulator | `'Link the concrete take-off measurement.'` |
| `boq` | `'boq'` | Requires matching `item_id`, `unit in {'m3','m³'}`, `currency == 'INR'` | `'Link the BOQ item rate.'` |
| `omission` | `'schedule'` | Mutually exclusive with `schedule`; documents confirmed schedule absence | `'Confirmed schedule omission: request a revised structure schedule or a signed scope exclusion.'` |
| `exclusion` | Any active (`parsed`) | Signed scope exclusion suppresses missing `schedule`/`drawing`/`takeoff`/`boq` blockers | Suppresses downstream work-slot questions |
| `response` | Any active (`parsed`) | Tracks consultant clarification response against open appraisal questions | Informational / audit lineage |
