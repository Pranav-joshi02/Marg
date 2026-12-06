# Functionality (ii): Technical Validation — Functioning Documentation & Technical Reference

> **System:** `MARG` (Multi-source Audit & Road Governance) · **Subsystem:** Geometric & Engineering Normalization, `X04` Curve Reconciliation, Hybrid Clause Library, Declarative Rule Compiler & Geometry Visualization  
> **Primary Backend Modules:** [`validation.py`](file:///d:/MARG.io/backend/marg/validation.py) (`521 L`), [`curve_register.py`](file:///d:/MARG.io/backend/marg/curve_register.py) (`49 L`), [`api.py`](file:///d:/MARG.io/backend/marg/api.py) (`L617-L782`), [`repository.py`](file:///d:/MARG.io/backend/marg/repository.py) (`L112-L133`), [`providers.py`](file:///d:/MARG.io/backend/marg/providers.py) (`L10-L25`)  
> **Database Schema:** [`supabase/migrations/202612020001_marg.sql`](file:///d:/MARG.io/supabase/migrations/202612020001_marg.sql) (`marg.marg_clause_index`, `marg.workspaces`, `marg.audit`, `public.marg_events`)  
> **Primary Frontend Modules:** [`modules.tsx`](file:///d:/MARG.io/frontend/src/modules.tsx) (`Geometry`, `Rules`, `Revisions`), [`chart.tsx`](file:///d:/MARG.io/frontend/src/visual/chart.tsx), [`section.tsx`](file:///d:/MARG.io/frontend/src/visual/section.tsx), [`corridor3d.tsx`](file:///d:/MARG.io/frontend/src/visual/corridor3d.tsx), [`corridor3d-data.ts`](file:///d:/MARG.io/frontend/src/visual/corridor3d-data.ts)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. Execution Pipeline & Module Responsibilities

MARG executes technical validation deterministically inside `validation.py` whenever sources change (`commit_upload`, `review_region`), an expert activates a rule (`approve_rule`), or an officer triggers `POST /api/v1/projects/{project_id}/validation-runs`. Unlike opaque heuristic pipelines, every numeric transformation, unit conversion, clause lookup, rule compilation check, and proof hash is explicitly typed and reproducible.

![Technical Validation & Rule Compiler Architecture](../../assets/diagrams/arch_09_technical_validation_rules.png)

### 1.1 Module & Endpoint Map

| Component | Exact File & Lines | Public Symbols / Endpoints | Core Operational Role |
|---|---|---|---|
| **Normalization & Evaluation** | `backend/marg/validation.py` (`L1-L521`) | `FIELDS`, `ALIAS`, `METRIC`, `STATIONS`, `NUMERIC`, `DEMO_RULES`, `decimal`, `normalize`, `source_facts`, `facts_and_assets`, `evaluate`, `curve_plan_checks`, `numeric_check`, `revision`, `revision_checks` | Exact `Decimal` normalization (`NORMALIZATION_VERSION = 7`), composite `{system}:{asset}` linking, `compare`/`minimum`/`product` execution, `X04` curve checks, `sha256` proof fingerprinting |
| **Curve Register Parser** | `backend/marg/curve_register.py` (`L1-L49`) | `COLUMNS`, `PLAN`, `NUMBER`, `curve_records` | Extracts 12-column horizontal curve schedule rows (`curve_schedule`), drawing plan regex callouts (`curve_plan`), and unique `Doc. No. ... Rev` / `REV:` stamps |
| **Clause & Rule API** | `backend/marg/api.py` (`L617-L782`) | `POST /validation-runs`, `GET /revisions/{number}`, `POST /clauses`, `GET /clauses`, `POST /rules`, `POST /rules/{rid}/approve` | Validation triggers, revision diff queries, `Clause` & `Rule` Pydantic compilers, `HTTP 409` `minimum` safety gate |
| **Hybrid Vector/FTS Repository** | `backend/marg/repository.py` (`L112-L133`) | `clauses(project_id, query, embedding)`, `index_clause(db, project_id, clause, embedding)` | Executes `pgvector` cosine (`<=>`) + `GIN` `tsvector` (`plainto_tsquery('simple', ?)`) hybrid retrieval in `marg.marg_clause_index` |
| **Embedding Provider** | `backend/marg/providers.py` (`L10-L25`) | `embed(text)` | Queries `OLLAMA_URL/api/embed`, validates strict `768`-dimensional finite float vectors |
| **Geometry & Rules UI** | `frontend/src/modules.tsx`, `visual/*.tsx` | `Geometry`, `Rules`, `Chart`, `SectionScene`, `Corridor3D` | Paginated `/facts` ECharts scatter profiler, Three.js deck width schematic, Three.js 3D corridor twin, hybrid clause search, rule drafting/activation |

---

## 2. Numeric Normalization, Station Parsing & Asset Identity Engine (`validation.py`)

### 2.1 Field Alias Dictionary (`FIELDS`, `ALIAS`, `NUMERIC`)

`validation.py` (`L10-L37`) maps 40+ heterogeneous column aliases from schedules, drawings, BOQs, and curve registers into canonical engineering keys:

| Canonical Key | Recognized Input Aliases | Category Set | Canonical Unit |
|---|---|---|---|
| `asset_id` | `'asset_id'`, `'structure_id'`, `'bridge_id'`, `'item_id'`, `'item_code'` | Identity | `None` (uppercased) |
| `chainage_system` | `'chainage_system'`, `'station_system'` | Identity | `None` (lowercased) |
| `asset_type` | `'asset_type'`, `'structure_type'` | Metadata | `None` |
| `span_m` | `'span_m'`, `'span_ft'`, `'span'`, `'span_length_m'` | `METRIC` | `'m'` |
| `clear_span_m` | `'clear_span_m'`, `'clear_span'` | `METRIC` | `'m'` |
| `overall_length_m` | `'overall_length_m'`, `'overall_length'` | `METRIC` | `'m'` |
| `width_m` | `'width_m'`, `'width_ft'`, `'width'` | `METRIC` | `'m'` |
| `chainage_m` | `'chainage_m'`, `'chainage'`, `'station'` | `METRIC` + Station | `'m'` |
| `radius_m` | `'radius_m'` | `METRIC` | `'m'` |
| `transition_m` | `'transition_m'` | `METRIC` | `'m'` |
| `circular_length_m` | `'circular_length_m'` | `METRIC` | `'m'` |
| `elevation_m` | `'elevation_m'` | `METRIC` | `'m'` |
| `pi_station`, `ts_station`, `sc_station`, `cs_station`, `st_station` | Identical canonical names | `STATIONS` | `'m'` |
| `superelevation_pct`, `gradient_pct` | `'superelevation_pct'`, `'gradient_pct'` | `NUMERIC` | `'%'` |
| `deflection_deg` | `'deflection_deg'` | `NUMERIC` | `'deg'` |
| `latitude`, `longitude` | `'latitude'`, `'lat'`, `'longitude'`, `'lon'`, `'lng'` | `NUMERIC` | `None` |
| `quantity`, `rate`, `analysis_rate`, `amount` | `'quantity'`, `'qty'`, `'rate'`, `'unit_rate'`, `'analysis_rate'`, `'amount'`, `'total_amount'` | `NUMERIC` | `None` |
| `component_quantity`, `component_rate`, `component_amount`, `direct_cost` | Identical canonical names | `NUMERIC` | `None` |

### 2.2 Exact `normalize(key, alias, raw)` Execution Flow (`L53-L86`)

```mermaid
flowchart TD
    In["normalize(key, alias, raw)"] --> NullCheck{"raw is None?"}
    NullCheck -->|Yes| RetNone["return (None, None)"]
    NullCheck -->|No| IsNum{"key in NUMERIC?"}
    IsNum -->|No| RetStr["return (str(raw).strip(), None)"]
    IsNum -->|Yes| CommaCheck{"',' in text?"}
    CommaCheck -->|Yes| Grouping{"Matches Western (1,234) or Indian (12,34,567)<br/>AND NOT (1 comma & no decimal)?"}
    Grouping -->|No| RetNone
    Grouping -->|Yes| StripComma["text = text.replace(',', '')"]
    CommaCheck -->|No| StationCheck
    StripComma --> StationCheck{"key == 'chainage_m' or key in STATIONS?"}
    StationCheck -->|Yes| ParseStation{"Matches Ch/Km A+B (B < 1000)<br/>or Km X?"}
    ParseStation -->|Yes| RetStation["return (str(km*1000 + m), 'm')"]
    ParseStation -->|No| IfStationOnly{"key in STATIONS?"}
    IfStationOnly -->|Yes| RetNone
    IfStationOnly -->|No| MetricCheck
    StationCheck -->|No| MetricCheck{"key in METRIC?"}
    MetricCheck -->|Yes| ParseMetric["Regex number + optional (m|mm|cm|km|ft);<br/>infer unit from alias (_m / _ft) if omitted"]
    ParseMetric -->|Valid| ConvertM["Multiply by {m:1, mm:.001, cm:.01, km:1000, ft:.3048}<br/>return (str(val), 'm')"]
    ParseMetric -->|Invalid| RetNone
    MetricCheck -->|No| ParseScalar["Strip '%' if unit=='%';<br/>decimal(text) -> return (str(val), unit)"]
```

**Critical Boundary Cases Verified in `test_workflow.py`:**
- `decimal(value)` rejects `NaN`, `Infinity`, and numbers with `abs(number) > Decimal('1e15')`.
- Comma disambiguation (`L59-L65`): `'12,34,567.89'` (Indian `2,2,3` grouping) and `'1,234,567.89'` (Western grouping) pass; `'12,345'` (1 comma, no decimal point—ambiguous between 12.345 European decimal and 12,345 thousands) returns `(None, None)`.
- Station parsing (`L66-L74`, `test_chainage_notation`): `'CH. 121 + 058'` $\rightarrow$ `('121058', 'm')`, `'KM 121.058'` $\rightarrow$ `('121058.000', 'm')`, `'121 + 058.5'` $\rightarrow$ `('121058.5', 'm')`, `'CH 121 + 1058'` $\rightarrow$ `(None, None)` (because `\d{1,3}` bounds meters `< 1000`), `'KM 121O58'` $\rightarrow$ `(None, None)` (OCR `O` vs `0` rejected).

### 2.3 Composite Asset Identity & `usable` Gatekeeping (`source_facts` & `facts_and_assets`, `L94-L174`)

1. **Identity Construction (`source_facts`):**
   - Collects unique non-empty uppercased `asset_id` values (`identities`) and lowercased `chainage_system` values (`systems`) within a record.
   - Emits `identity = f'{next(iter(systems), "unspecified")}:{next(iter(identities))}'` **iff** `len(identities) == 1`, `len(systems) <= 1`, and no cell forming `asset_id` or `chainage_system` contains an Excel `formula`.
2. **Fact Usability Predicate (`make_fact`, `L172-L174`):**
   A fact is `usable=True` iff:
   - `value is not None`
   - `not block.get('review_required')`
   - `not block.get('formula')` (explicitly overridden to `usable=False, status='unresolved'` at `L113-L114`)
   - AND either `source['status'] == 'parsed'` OR (`source['status'] == 'partial'` AND `block.get('method') in ('native_pdf', 'native_office', 'officer_verified')` AND (`'coverage' in source` or `'lack native text'` diagnostic)).
3. **Asset Coordinate & Station Aggregation (`facts_and_assets`, `L122-L164`):**
   - Assigns `asset['chainage']` iff `stations[identity]` across schedule `chainage_m` or `curve_schedule` `pi_station` facts resolves to **exactly one** unique `Decimal` value (`len(values) == 1`).
   - Assigns `asset['point']` (`[lon, lat]`) iff `coordinates` from `schedule` or `alignment` sources resolve to **exactly one** valid `(lon, lat)` pair within `[-180, 180] x [-90, 90]`.

### 2.4 Exact `Fact` & `boq_coverage` Serialized Data Structures

Every normalized row emitted by `source_facts()` conforms to the canonical `make_fact()` dictionary (`validation.py:L167-L174`), while `boq_coverage(project)` (`L413-L428`) computes worst-case row-level status priority (`pass=0 < insufficient_evidence=1 < fail=2`):

```json
// Canonical Fact Record (source_facts / GET /facts)
{
  "id": "6f8a21d0-...",
  "key": "radius_m",
  "raw": "2000",
  "value": "2000",
  "unit": "m",
  "formula": null,
  "asset": "unspecified:HC-01",
  "row": 0,
  "role": "curve_schedule",
  "section_role": "curve_schedule",
  "source": "src-nh999-master",
  "source_name": "Synthetic_DPR_NH999_Master.pdf",
  "locator": "Page 74 / curve_schedule / HC-01 / radius_m",
  "status": "extracted",
  "method": "native_pdf",
  "usable": true
}
```

```json
// Project-Level BOQ Coverage Telemetry (overview / boq_coverage)
{
  "received": 412,
  "evaluated": 398,
  "passed": 391,
  "failed": 7,
  "insufficient": 14,
  "active": true
}
```

---

## 3. Curve Reconciliation Engine (`curve_register.py` & `X04`)

### 3.1 `curve_records(runs, page)` Extraction Grammar (`curve_register.py:L1-L49`)

```python
COLUMNS = {
    'curve': 'asset_id', 'pi ch': 'pi_station', 'delta (deg)': 'deflection_deg',
    'r (m)': 'radius_m', 'ls (m)': 'transition_m', 'e (%)': 'superelevation_pct',
    'ts': 'ts_station', 'sc': 'sc_station', 'cs': 'cs_station', 'st': 'st_station',
    'lc (m)': 'circular_length_m', 'dir': 'direction'
}
NUMBER = r'[+-]?\d+(?:\.\d+)?'
PLAN = re.compile(
    rf'(?P<asset_id>[A-Z][A-Z0-9]*-\d+)\s+R\s*=\s*(?P<radius_m>{NUMBER})\s*m\s+'
    rf'Ls\s*=\s*(?P<transition_m>{NUMBER})\s*m\s+e\s*=\s*(?P<superelevation_pct>{NUMBER})\s*%'
    rf'\s+PI\s+(?P<pi_station>\d+\+\d{{3}}(?:\.\d+)?)\b', re.I
)
```

1. **Line Reconstruction:** Groups `(x, text.strip(), box)` by `round(y)` and iterates top-to-bottom (`sorted(lines, reverse=True)`).
2. **Revision Extraction:** Matches `(?:\bDoc\.\s*No\..*?\bRev\s+|\bREV\s*:\s*)([\w.-]+)\s*$` across page runs. Attached as `printed_revision` iff `len(revisions) == 1`.
3. **Schedule Table Matching (`section_role='curve_schedule'`):** Activates column bands when `len(keys) == 12` and `set(keys) == set(COLUMNS.values())`. Subsequent 12-cell rows aligned within `x >= left - 3` and `x < next_left - 2` whose `asset_id` matches `[A-Z][A-Z0-9]*-\d+` emit `curve_schedule` records.
4. **Plan Callout Matching (`section_role='curve_plan'`):** Runs `PLAN.fullmatch(text) or PLAN.match(text)` against every cell, emitting `curve_plan` records containing `asset_id`, `radius_m`, `transition_m`, `superelevation_pct`, `pi_station`, and `printed_revision`.

### 3.2 `curve_plan_checks(facts, lineage)` (`validation.py:L263-L291`)

```mermaid
flowchart LR
    Facts["Facts with section_role in ('curve_schedule', 'curve_plan')"] --> Group["Group by (source_id, asset_id)"]
    Group --> Gate{"Unique & usable agreement on:<br/>1. asset_id<br/>2. generic.printed_revision<br/>3. pi_station"}
    Gate -->|No| Abstain["reason != None -> unique=False<br/>Outcome: 'insufficient_evidence'<br/>Trace explains exact missing/mismatched key"]
    Gate -->|Yes| Params["For key in ('radius_m', 'transition_m', 'superelevation_pct')"]
    Params --> Check["numeric_check(X04, tolerance='0', operator='compare', count=2)"]
    Check --> Key["key = json(['X04', lineage[source], asset, key])"]
```

- **Lineage Stability:** Using `lineage[source]` (from `source_lineages(project)`) ensures that if a combined DPR PDF is replaced via `supersedes`, `X04` check keys remain continuous across revisions, enabling observation tracking and closure verification.

### 3.3 Worked `curve_records()` & `X04` Check Payload Walkthrough

Consider a multi-page native PDF containing a 12-column curve schedule on Page 1 (`Doc. No. NH48E-DPR-II Rev A`) and a plan callout on Page 2 (`REV: A`):
1. **`curve_records(runs, 1)`** identifies the 12-column header row (`['Curve', 'PI Ch', 'Delta (deg)', 'R (m)', 'Ls (m)', 'e (%)', 'TS', 'SC', 'CS', 'ST', 'Lc (m)', 'Dir']`) and maps row `['HC-20', '1+200', '5', '250', '30', '2.5', '1+100', '1+130', '1+270', '1+300', '140', 'LHS']` into a `curve_schedule` record with `printed_revision='A'`.
2. **`curve_records(runs, 2)`** matches `PLAN` on `'HC-20 R=300 m Ls=30 m e=2.5% PI 1+200'` and emits a `curve_plan` record with `printed_revision='A'`.
3. **`source_facts()`** normalizes `pi_station` (`'1+200'` $\rightarrow$ `'1200'`, `'m'`), `radius_m` (`'250'` vs `'300'`, `'m'`), `transition_m` (`'30'` vs `'30'`, `'m'`), and `superelevation_pct` (`'2.5'` vs `'2.5'`, `'%'`), assigning identity `'unspecified:HC-20'`.
4. **`curve_plan_checks()`** verifies `asset_id` (`HC-20`), `generic.printed_revision` (`A == A`), and `pi_station` (`1200 == 1200`), then emits three `X04` check objects:

```json
{
  "key": "[\"X04\",\"src-01\",\"unspecified:HC-20\",\"radius_m\"]",
  "rule": "X04",
  "rule_version": 1,
  "title": "Printed curve radius agreement",
  "asset": "unspecified:HC-20",
  "category": "radius_m",
  "outcome": "fail",
  "severity": "Advisory",
  "clause": null,
  "tolerance": "0",
  "trace": "|250 − 300| = 50 m. Tolerance 0 m.",
  "unique_inputs": true,
  "inputs": [
    {
      "id": "fact-sched-r",
      "key": "radius_m",
      "raw": "250",
      "value": "250",
      "unit": "m",
      "role": "curve_schedule",
      "locator": "Page 1 / curve_schedule / HC-20 / radius_m",
      "usable": true
    },
    {
      "id": "fact-plan-r",
      "key": "radius_m",
      "raw": "300",
      "value": "300",
      "unit": "m",
      "role": "curve_plan",
      "locator": "Page 2 / curve_plan / HC-20 / radius_m",
      "usable": true
    }
  ]
}
```

---

## 4. Hybrid Standards Clause Library (`clauses` API & `marg_clause_index`)

### 4.1 Database Table & Indexes (`supabase/migrations/202612020001_marg.sql:L79-L87`)

```sql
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

### 4.2 `POST /api/v1/projects/{project_id}/clauses` (`api.py:L687-L710`)

- **Authorization:** `{'owner', 'expert'}` (`HTTP 403` for `officer`, `uploader`, `committee`, `auditor`, `field`).
- **Request Schema (`Clause`):**
  ```json
  {
    "title": "Horizontal Curve Minimum Radius (Plain & Rolling Terrain)",
    "edition": "IRC:SP:84-2019",
    "locator": "Section 2.9.2, Table 2.3",
    "text": "For ruling design speed of 100 km/h in plain and rolling terrain, the ruling minimum radius of horizontal curve is 400 m and absolute minimum radius is 360 m."
  }
  ```
- **Field Constraints:** `title` (`2..180`), `edition` (`1..60`), `locator` (`1..120`), `text` (`5..10,000`).
- **Embedding & Persistence Sequence:**
  1. Outside the DB lock, if `repo.pg` (`shared` mode), calls `providers.embed(clause['text'])`.
  2. `providers.embed()` POSTs `{"model": OLLAMA_EMBED_MODEL, "input": text, "truncate": true}` to `{OLLAMA_URL}/api/embed` (`timeout=30 s`), asserting `len(values) == 768` and all values are finite `int`/`float`.
  3. On `(httpx.HTTPError, ValueError, KeyError)`, `embedding` falls back cleanly to `None` so lexical indexing never fails due to embedding downtime.
  4. Inside `repo.change(project_id, user, 'clause.created')`, appends `clause` to `project['clauses']` and calls `repo.index_clause(db, project_id, clause, embedding)`, inserting `' '.join((title, locator, text))` + `embedding::extensions.vector` into `marg.marg_clause_index`.

### 4.3 `GET /api/v1/projects/{project_id}/clauses` (`api.py:L713-L729`, `repository.py:L112-L129`)

- **Authorization:** `READ` (`owner`, `officer`, `uploader`, `expert`, `committee`, `auditor`).
- **Query Parameters:** `q: str = ''`, `semantic: bool = False`.
- **Execution Modes:**
  - Empty `q`: returns `clauses[:100]` directly from workspace state.
  - `repo.pg == True` (`shared` mode):
    1. If `semantic=True`, attempts `embedding = providers.embed(q)` (silently ignored on error).
    2. Vector query:
       ```sql
       SELECT id FROM marg_clause_index
       WHERE project_id = %s AND embedding IS NOT NULL
       ORDER BY embedding OPERATOR(extensions.<=>) %s::extensions.vector
       LIMIT 25
       ```
    3. If `len(results) < 25`, fills remaining slots via PostgreSQL GIN FTS:
       ```sql
       SELECT id FROM marg_clause_index
       WHERE project_id = %s AND fts @@ plainto_tsquery('simple', %s)
       ORDER BY ts_rank(fts, plainto_tsquery('simple', %s)) DESC
       LIMIT 25
       ```
  - `repo.pg == False` (`local` SQLite mode): filters `project['clauses']` where every whitespace-split token of `q` appears case-insensitively in `title + ' ' + locator + ' ' + text` (`[:25]`).

### 4.4 Clause & Rule HTTP Contract Examples

#### Registering a Clause (`POST /api/v1/projects/{project_id}/clauses`)
```json
// Request (owner or expert): HTTP 201 Created
{
  "title": "Horizontal Curve Minimum Radius (Plain & Rolling Terrain)",
  "edition": "IRC:SP:84-2019",
  "locator": "Section 2.9.2, Table 2.3",
  "text": "For 100 km/h ruling design speed in plain/rolling terrain, ruling minimum radius is 400 m and absolute minimum radius is 360 m."
}

// Response:
{
  "title": "Horizontal Curve Minimum Radius (Plain & Rolling Terrain)",
  "edition": "IRC:SP:84-2019",
  "locator": "Section 2.9.2, Table 2.3",
  "text": "For 100 km/h ruling design speed in plain/rolling terrain, ruling minimum radius is 400 m and absolute minimum radius is 360 m.",
  "id": "c7a12f09-...",
  "at": "2026-12-06T10:22:11.004120+00:00"
}
```

#### Drafting & Gating a Technical `minimum` Rule (`POST /rules` $\rightarrow$ `POST /rules/{id}/approve`)
```json
// 1. Draft creation (HTTP 201 Created)
POST /api/v1/projects/{project_id}/rules
{
  "title": "Minimum bridge span check",
  "operator": "minimum",
  "field": "span_m",
  "tolerance": "0",
  "severity": "Major",
  "minimum": "35",
  "clause": "c7a12f09-...",
  "basis": "IRC:SP:84 bridge span threshold verification"
}

// 2. Attempted activation (HTTP 409 Conflict — Safety Gate)
POST /api/v1/projects/{project_id}/rules/{rule_id}/approve
{
  "reason": "Attempted activation without applicability model"
}
// Response Body:
{
  "detail": "Technical rules require an approved applicability model and independent fixture verification.",
  "request_id": "2d8e4b10-..."
}
```

#### Manual Validation Trigger & Revision Diff (`POST /validation-runs` & `GET /revisions/{number}`)
- `POST /api/v1/projects/{project_id}/validation-runs` (`EDITOR`): Runs `revision(project, [])`, logs `check.completed` audit event, and returns `{"revision": 3, "checks": 2897}`.
- `GET /api/v1/projects/{project_id}/revisions/{number}` (`READ`): Reconstructs full check array via `revision_checks(project, snapshot)` (`L431-L439`) from `project['check_results']` and `base['result_ids']`, marking `changed: results[key]['revision'] == snapshot['id']` without storing duplicated check arrays per revision.

---

## 5. Declarative Rule DSL Compiler & `HTTP 409` Safety Gate

### 5.1 Pydantic `Rule` Schema & Validation (`api.py:L731-L763`)

```python
class Rule(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    operator: Literal['compare', 'minimum', 'product']
    field: str
    tolerance: str = Field(max_length=32)
    severity: Literal['Critical', 'Major', 'Minor', 'Advisory']
    minimum: str | None = Field(default=None, max_length=32)
    clause: str | None = None
    basis: str = Field(min_length=5, max_length=300)
```

**Compile-Time Guards (`Rule.typed()`):**
1. `self.field not in NUMERIC` $\rightarrow$ `HTTP 422` (`"A known numeric field and nonnegative decimal tolerance are required."`)
2. `decimal(self.tolerance) is None or decimal(self.tolerance) < 0` $\rightarrow$ `HTTP 422`
3. `self.operator == 'minimum' and (not self.clause or decimal(self.minimum) is None)` $\rightarrow$ `HTTP 422` (`"Technical minimum rules require a registered clause and numeric minimum."`)
4. `self.operator == 'product' and self.field != 'amount'` $\rightarrow$ `HTTP 422` (`"The product operator compares declared amount against quantity × rate."`)
5. Inside `create_rule()` (`POST /api/v1/projects/{pid}/rules`, `owner` or `expert`, returns `201`), if `payload.clause` is given, `find(project['clauses'], payload.clause)` verifies the referenced clause exists (`HTTP 404` otherwise). Saved with `state='draft'`, `version=1`, `author=user`.

### 5.2 Rule Activation & `HTTP 409` Safety Gate (`api.py:L765-L781`)

```http
POST /api/v1/projects/{project_id}/rules/{rule_id}/approve HTTP/1.1
Content-Type: application/json

{
  "reason": "Schedule and drawing spans verified for Package PKG-07."
}
```

| Condition Checked in `approve_rule()` | HTTP Status | Response / Side Effect |
|---|---|---|
| Actor not in `{'owner', 'expert'}` | `403` | `"Your project role does not allow this action."` |
| `reason` shorter than 6 non-whitespace chars | `422` | Pydantic validation failure on `Approval` |
| `rule['state'] != 'draft'` | `409` | `"Only draft rules can be activated."` |
| `rule['operator'] == 'minimum'` | **`409`** | **`"Technical rules require an approved applicability model and independent fixture verification."`** |
| Valid `draft` rule (`compare` or `product`) | **`200`** | Sets `state='active'`, `approved_by`, `approved_at`, `approval_reason`; executes `revision(project, [])`; logs `rule.activated` audit event |

### 5.3 Evaluation Engine (`evaluate`, `numeric_check`, `revision` in `validation.py`)

![Innovation Proof Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

Inside `evaluate(project, facts, assets, previous)` (`L195-L260`):
1. **Manifest Completeness (`COVERAGE`):** Emits one `Advisory` check per role in `project['manifest']` (`'pass'` if a `parsed` active source has that role, else `'insufficient_evidence'`).
2. **`operator == 'compare'` (`L242-L257`):**
   - For each asset where any of `('schedule', 'drawing', 'report')` carries either `rule['field']` or `asset_id`:
   - Compares `left = indexed[asset_id, 'schedule', field]` against `right = indexed[asset_id, role, field]` for `role in ('drawing', 'report')`.
   - **Unspecified Chainage System Guard (`L253-L255`):** If `asset['system'] == 'unspecified'` and both `left` and `right` exist, emits `'insufficient_evidence'` (`"Verify asset identity: chainage reference system is unspecified."`).
   - Otherwise calls `numeric_check(rule, asset_id, f'schedule vs {role}', left + right, 2, len(left) == 1 and len(right) == 1)`.
3. **`operator == 'minimum'` (`L238-L241`, `L397-L400`):**
   - Evaluates `inputs = indexed[asset_id, 'schedule', rule['field']]` via `numeric_check(..., count=1)` checking `values[0] + tolerance < Decimal(rule['minimum'])`.
4. **`operator == 'product'` (`L226-L237`, `L391-L396`):**
   - Evaluates `quantity * rate` vs `declared amount` per BOQ row with lineage-stable `boq_key()`.
5. **Proof Fingerprinting & Observation Lifecycle (`revision`, `L457-L521`):**
   - Fingerprint: `sha256(json.dumps([rule_version, category, outcome, trace, [i['id'] for i in inputs]]))`.
   - Any check with `outcome == 'fail'` creates (or supersedes) a `machine_proposed` observation in `project['observations']`, while checks transitioning to `'pass'` mark prior open observations with `revalidation='pass'`.

### 5.4 Exact `numeric_check()` Output Traces & Revision Reuse Logic

`numeric_check(rule, asset, comparison, facts, count, unique=True)` (`validation.py:L385-L407`) first filters `inputs = [f for f in facts if f['usable'] and f['locator']]`. If `not unique`, `len(inputs) != count`, `len(inputs) != len(facts)`, or any `decimal(f['value']) is None`, it immediately returns `outcome='insufficient_evidence'` with trace `'Required comparable values are missing, ambiguous or unverified.'`. Otherwise, each operator formats an exact deterministic proof string:

| Operator | Mathematical Failure Predicate | Exact Formatted `trace` String |
|---|---|---|
| `product` | `abs((quantity * rate) - declared) > tolerance` | `"{quantity} × {rate} = {expected}. Declared {declared}. Absolute difference {delta}, tolerance {tolerance}."` |
| `minimum` | `values[0] + tolerance < Decimal(rule['minimum'])` | `"Observed {values[0]}. Approved minimum {minimum}, tolerance {tolerance}."` |
| `compare` | `abs(a - b) > tolerance` | `"|{a} − {b}| = {delta.normalize():f} {unit}. Tolerance {tolerance} {unit}."` |

**Incremental Check Cache (`calculate()`, `L211-L220`):** Before invoking `numeric_check`, `evaluate()` checks if `previous.get(key)` matches `(rule_version, category, [i['id'] for i in inputs], unique_inputs)`. On match, the prior check dict is shallow-copied directly, skipping redundant `Decimal` arithmetic. When `revision()` finishes, `boq_coverage(project)` aggregates `boq:*` outcomes (`pass=0, insufficient_evidence=1, fail=2`) and stores only changed check objects inside `project['check_results']`.

**Legacy Upgrade Key Migration (`migrate_observation_keys`, `L442-L455`):** When `prior.get('normalization_version') != NORMALIZATION_VERSION` (`7`), MARG preserves existing officer observation decisions (`confirmed`, `rejected`, etc.) by migrating `observation['result_key']` to the canonical `boq_key()` format and verifying whether `historical['trace'] == check['trace']` and `(id, asset, key, value, unit, usable)` tuples remain unchanged (`L502-L508`).

---

## 6. Frontend Technical Validation Modules

### 6.1 ECharts Geometry Profiler (`modules.tsx:Geometry` & `visual/chart.tsx`)

| Geometry Profile Scatter (`/geometry`) | Standards & Rules Registry (`/rules`) |
| :---: | :---: |
| ![Geometry Scatter](../../assets/screenshots/07-geometry-scatter.png) | ![Standards and Rules](../../assets/screenshots/12-rules-and-standards.png) |

1. **Paginated Revision-Consistent Fetch (`modules.tsx:L75-L100`):** Loops `GET /facts?key=${kind}&limit=200&offset=${claims.length}` until all claims load, checking `result.revision === project.revision` on every page (throwing an explicit stale-revision error if a background revision occurs mid-fetch).
2. **Supported Geometry Selectors (`labels`):** `span_m`, `clear_span_m`, `overall_length_m`, `width_m`, `radius_m`, `transition_m`, `superelevation_pct`, `circular_length_m`, `elevation_m`, `gradient_pct`.
3. **ECharts Configuration (`visual/chart.tsx:L11-L29`):**
   - Uses tree-shaken `echarts/core` (`ScatterChart`, `GridComponent`, `LegendComponent`, `TooltipComponent`, `AriaComponent`, `CanvasRenderer`).
   - Plots `x = asset.chainage / 1000` (`km`) vs. `y = Number(fact.value)` (`m` or `%`), grouped by `fact.role` (`#087e83`, `#e97938`, `#4169a1`, `#7b56a6`), with `aria: { enabled: true }`, `prefers-reduced-motion` animation respect, and `ResizeObserver` responsiveness.

### 6.2 Three.js Width Schematic (`visual/section.tsx`) & 3D Corridor Twin (`visual/corridor3d.tsx`)

![3D Corridor B-07](../../assets/screenshots/05-3d-corridor-b07.png)
![Data Explorer](../../assets/screenshots/13-data-explorer.png)

1. **`SectionScene` (`visual/section.tsx:L4-L36`):** Mounted inline on `/geometry` when a `schedule` `width_m` fact exists. Initializes a `THREE.WebGLRenderer({ antialias: true })` (`#eaf3f4` background, `PerspectiveCamera(35, aspect, 0.1, 150)` at `(11, 9, 13)`), renders a `BoxGeometry(8, 0.35, 4)` deck mesh (`#3f6481`) plus a `#087e83` dimension line across `[-4, 0.35, 2.4] .. [4, 0.35, 2.4]`, and disposes geometry/materials/renderer cleanly on unmount (falling back gracefully to caption text if WebGL initialization throws).
2. **`Corridor3D` (`visual/corridor3d.tsx` & `corridor3d-data.ts`):**
   - Fetches up to `2,000` facts (`/facts?limit=200`) and `/crossings?summary=true`.
   - `projectPoints()` projects WGS84 `[lon, lat]` into local meters scaled to `targetHalfSpan = 140` (`metersPerUnit = max(1, maxExtent / 140)`), constructing a `CatmullRomCurve3` roadway ribbon (`110` steps, red edge curbs `#dc2626`) and `72×56` procedural valley terrain (`terrainHeightAt`).
   - Renders `Bridge` (deck + twin piers), `Underpass` (roof + side walls), and `Culvert` (box) meshes with BIM beacon pins, colored by `status` (`fail: #e12d24`, `partial: #f59e0b`, `pass: #2e9e5b`, `field: #2563eb`, `neutral: #94a3b8`), `system`, or `category`.
   - Eliminates idle React re-renders by diffing rounded screen callout coordinates (`Math.round`) and measurement pill text before updating state.

### 6.3 Exact `Corridor3D` Projection Math, Palette & `SectionScene` Parameters

In `frontend/src/visual/corridor3d-data.ts` (`L45-L339`), `buildCorridorSceneData(project, facts, crossings)` transforms raw GIS and engineering attributes into Three.js world coordinates:
1. **Equirectangular Corridor Projection (`projectPoints`):** Computes bounding centroid `(cLng, cLat)`, scales longitudinal offset by $\cos(\text{cLat} \cdot \pi / 180)$ and $R_{\text{lat}} = 111,320\text{ m/deg}$ (`mx = (lng - cLng) * 111320 * cosLat`, `mz = -(lat - cLat) * 111320`), and normalizes the corridor half-span to `targetHalfSpan = 140` units (`metersPerUnit = max(1, maxExtent / 140)`).
2. **Structure Classification & Fallback Dimensions (`classifyKind`, `L80-L86`, `L273-L276`):**
   - `'Bridge'` (matches `bridge` or `b-`): default `spanM = 28`, `elevationM = 12.5`
   - `'Underpass'` (matches `underpass`, `crossing`, or `u-`): default `spanM = 16`, `elevationM = 10.2`
   - `'Culvert'` (matches `culvert` or `c-`): default `spanM = 8`, `elevationM = 10.2`
   - `'Roadway'`: filtered out of 3D structure clutter when linked solely to `boq`/`other` facts (`L238-L244`).
3. **Procedural Terrain Relief (`terrainHeightAt`, `L151-L166`):** Computes $h(x, z) = \max(-4,\; y_{\text{road}} - 4.2 - \text{valleyDrop} + 0.45 \cdot \text{wave} + \text{outerRise})$ so viaduct piers sit cleanly inside valleys flanking the roadway ribbon.
4. **Deterministic Audit & System Palettes:**

| Color Mode | Key | Hex Color | Semantic Trigger (`resolveTone` / Attribute) |
|---|---|---|---|
| `status` | `fail` | `#e12d24` | Any current observation or `check.outcome === 'fail'` |
| `status` | `field` | `#2563eb` | Any linked `task.state !== 'verified'` (when no failure) |
| `status` | `partial` | `#f59e0b` | Any `check.outcome === 'insufficient_evidence'` |
| `status` | `pass` | `#2e9e5b` | Any `check.outcome === 'pass'` with zero failures/partials |
| `status` | `neutral` | `#94a3b8` | Registered asset with zero checks |
| `system` | `design` / `existing` / `unspecified` | `#0f766e` / `#2563eb` / `#f59e0b` | Asset `chainage_system` provenance |
| `category` | `Bridge` / `Culvert` / `Underpass` / `Roadway` | `#e12d24` / `#2e9e5b` / `#2563eb` / `#eab308` | `classifyKind(asset.type, asset.label)` |

5. **3D Measurement Tools (`corridor3d.tsx:L66-L83`):** Users can toggle `Measure` mode to click ground/structure surfaces and compute real-world polyline length ($\sum \|p_i - p_{i-1}\| \cdot \text{metersPerUnit}$) and Shoelace polygon area ($\frac{1}{2}|\sum (x_i z_{i+1} - x_{i+1} z_i)| \cdot \text{metersPerUnit}^2$) directly in meters.

### 6.4 Overview Summary (`summary=true`) & Revision Diff UI Contracts

1. **Workspace Overview (`GET /api/v1/projects/{pid}?summary=true`, `api.py:L341-L364`):**
   - When `summary=true`, avoids transmitting large `checks` and full `observations` arrays; instead computes `audit_summary`:
     ```json
     {
       "checks": 2897,
       "completed": 2881,
       "current": 16,
       "awaiting": 16,
       "affected_assets": ["design:B-07", "unspecified:HC-03", "unspecified:RW-502"]
     }
     ```
   - Truncates `observations` to the first `5` current findings with `inputs=[]` and `history=[]`, and returns only the most recent revision metadata (`project['revisions'][-1:]`) with internal index keys (`checks`, `result_ids`, `result_set`, `policy`) stripped.
   - If the authenticated user holds role `'field'`, `overview()` returns **only** `{...project_card, tasks, photos}`—strictly isolating sensitive DPR checks, BOQ figures, and observations from field-capture accounts.
2. **Revision Diff Viewer (`modules.tsx:Revisions`, `L129-L140`):**
   - Lists revisions in reverse chronological order (`Revision {id} · {date} · {changed_checks} changed checks`).
   - Selecting a revision fetches `GET /revisions/{id}` and filters `(selected.checks || []).filter(item => item.changed)` into `CheckTable`, linking `changed_sources` directly to `/evidence?source={id}` so officers see only the delta introduced by a replacement drawing or newly activated rule.

### 6.5 `Chart` (ECharts) & `SectionScene` (Three.js) Component Contracts

| Component & File | Props Interface | Exact Rendering & Accessibility Mechanics |
|---|---|---|
| `Chart` (`visual/chart.tsx`) | `{ points: Point[]; unit: string; reduced: boolean }` where `Point = { x: number; y: number; label: string; group: string }` | Tree-shaken `echarts/core` (`ScatterChart`, `GridComponent`, `LegendComponent`, `TooltipComponent`, `AriaComponent`, `CanvasRenderer`). Disables animation if `reduced \|\| matchMedia('(prefers-reduced-motion: reduce)').matches`. Sets `aria: { enabled: true }`, `role="img"`, `aria-label="Geometry claims by chainage and source role"`. Scales both axes (`scale: true`), `symbolSize: 12`, and resizes via `ResizeObserver`. |
| `SectionScene` (`visual/section.tsx`) | `{ width: number; label: string }` | Mounts `THREE.WebGLRenderer({ antialias: true })` into a `230 px`-tall container (`PerspectiveCamera(35, aspect, 0.1, 150)` at `(11, 9, 13)`). Renders `BoxGeometry(8, 0.35, 4)` (`#3f6481`), a `#087e83` span line across `[-4, 0.35, 2.4] .. [4, 0.35, 2.4]`, and `HemisphereLight(0xffffff, 0x778091, 2)`. Falls back to `'3D rendering unavailable'` in `<figcaption>` if WebGL context creation fails; explicitly disposes renderer, geometries, and materials on unmount. |

---

## 7. Security, Database Triggers & Auditability

![Database ERD and Security Architecture](../../assets/diagrams/arch_06_database_erd_security.png)

1. **Append-Only Audit Trail (`supabase/migrations/202612020001_marg.sql:L33-L40`):** Every `clause.created`, `rule.drafted`, `rule.activated`, `check.completed`, and `review.changed` action writes to `marg.audit`, protected by trigger `audit_append_only` (`BEFORE UPDATE OR DELETE OR TRUNCATE ... raise exception 'Audit events are append-only'`), and mirrors notifications to `public.marg_events` (`Supabase Realtime`).
2. **Row-Level Security (`L48-L68`):** `public.marg_members` and `public.marg_events` enforce `rowsecurity = true`, restricting authenticated Supabase clients strictly to projects where `member.user_id = (select auth.uid())`. Schema `marg` revokes all privileges from `public`, `anon`, and `authenticated`.
3. **DuckDB Analytics Endpoint (`GET /api/v1/projects/{pid}/analytics`, `api.py:L929-L945`):** Aggregates `project['checks']` outcomes (`pass`, `fail`, `insufficient_evidence`) inside an in-memory DuckDB table (`SELECT outcome, count(*) FROM results GROUP BY outcome ORDER BY outcome`) with an automatic pure-Python fallback if DuckDB is absent.

### 7.4 Role-Based Authorization Matrix (`api.py:L31-L33`, `authorize()`)

Non-members and unauthenticated callers receive `HTTP 404` (`Project or record not found.`) to prevent project-existence enumeration, while authenticated project members are gated by exact role sets:

| Endpoint | `owner` | `expert` | `officer` | `uploader` | `committee` / `auditor` | `field` |
|---|---|---|---|---|---|---|
| `GET /projects/{pid}` | Full | Full | Full | Full | Full | Tasks & photos only |
| `POST /clauses` | Allowed (`201`) | Allowed (`201`) | `403` | `403` | `403` | `403` |
| `GET /clauses` | Allowed | Allowed | Allowed | Allowed | Allowed | `403` |
| `POST /rules` | Allowed (`201`) | Allowed (`201`) | `403` | `403` | `403` | `403` |
| `POST /rules/{rid}/approve` | Allowed (`200`/`409`) | Allowed (`200`/`409`) | `403` | `403` | `403` | `403` |
| `POST /validation-runs` | Allowed | `403` | Allowed | `403` | `403` | `403` |
| `GET /revisions/{n}`, `GET /analytics` | Allowed | Allowed | Allowed | Allowed | Allowed | `403` |
| `GET /events` (audit ledger) | Allowed | `403` | Allowed | `403` | `auditor` only | `403` |
| `POST /members` | Allowed | `403` | `403` | `403` | `403` | `403` |

---

## 8. Verified Test Suite, Empirical Metrics & CLI Runbook

### 8.1 Empirical Metrics Summary

![Discrepancy Breakdown and Cost Impact](../../assets/charts/04_discrepancy_and_cost_impact.png)

- **`NH999` 1,614-Page Benchmark:** `90` assets, `2,897` checks validated in **`0.987 s`**, `16` observations; `X04` matched `41` schedule curves with `41` plan curves (`123` checks: `118` pass, `5` discrepancies at zero tolerance).
- **`NH48E` 1,608-Page Evaluator Corpus (`seed=20261206`):** `103` seeded defects (`19` Technical validation, `39` Cross-document consistency, `27` BOQ/cost, `13` Completeness, `5` Documentation; `19` Critical, `69` Major, `11` Minor, `4` Advisory).
- **`test_shared_live.py` & `check_services.py`:** All 7 live shared infrastructure checks passed (`PostGIS 3.3.7`, `pgvector 0.8.2`, `rowsecurity = true`, `audit_append_only` trigger, `marg-private` bucket, `marg_events` Realtime, Ollama 768-d embeddings, DuckDB `1.4.3`).

### 8.2 Automated Technical Validation Test Matrix (`test_workflow.py` & `test_providers.py`)

| Test Function | Line Range | Verified Technical Validation Invariants |
|---|---|---|
| `test_comparison_proof_revision_and_review` | `test_workflow.py:L30-L56` | `compare` proof generation, `sha256` fingerprint continuity, observation creation, revision closure gating (`HTTP 409` on premature resolve, `200` after passing revision) |
| `test_ambiguous_operands_and_stations` | `test_workflow.py:L58-L71` | Rejects ambiguous numeric cells (`12,345`), preserves multi-operand inputs as `insufficient_evidence` |
| `test_recheck_reuses_normalized_snapshot` | `test_workflow.py:L73-L83` | `POST /validation-runs` reuses normalized facts and sets `changed=False` on identical policy/snapshot |
| `test_inventory_then_gate_unapproved_technical_rule` | `test_workflow.py:L85-L101` | Creates clause, drafts `operator='minimum'` rule (`span_m >= 35`), asserts `POST .../approve` returns **`HTTP 409`** |
| `test_geometry_claims_across_pages` | `test_workflow.py:L173-L189` | Multi-page schedule vs. drawing geometry claims linked and verified via `/facts` |
| `test_crossing_comparison_with_unspecified_identity` | `test_workflow.py:L253-L260` | `unspecified:` chainage system triggers `insufficient_evidence` rather than false cross-source pass/fail |
| `test_nh999_native_curve_and_rate_excerpt` | `test_workflow.py:L614-L640` | `HC-01` (`121058 m`, `radius_m=2000 m`), `3/3` passing `X04` checks (`curve_schedule` vs `curve_plan`), `RW-502` `-361 INR/cum` |
| `test_curve_plan_comparison_scope` | `test_workflow.py:L642-L660` | 4-case parameterized matrix: matching (`fail`, `50 m`), rev mismatch (`insufficient_evidence`), station shift (`insufficient_evidence`), duplicate plan (`insufficient_evidence`) |
| `test_chainage_notation` | `test_workflow.py:L880-L886` | 5-case parameterized station parser (`CH. 121 + 058`, `KM 121.058`, `121 + 058.5`, invalid `1058`, OCR `121O58`) |
| `test_malformed_embedding_uses_recoverable_error` | `test_providers.py:L8-L16` | Non-768-d or non-numeric Ollama payloads raise `ValueError` (caught gracefully by `add_clause`) |
| `test_malformed_gemini_help_raises_recoverable_error` | `test_providers.py:L18-L27` | Malformed Gemini response raises `ValueError` mapped to `HTTP 503` on `/help/{topic}` |
| `test_gemini_help_retries_transient_429` | `test_providers.py:L29-L41` | Exponential backoff (`0.5 * 2**attempt`) retries `429`/`503` up to 3 attempts |

### 8.3 `check_services.py` Live Infrastructure Probe Specification

In `shared` mode, `backend/marg/check_services.py` (`L13-L97`) executes seven parallel read-only probes (`ThreadPoolExecutor`) before certifying production readiness:
1. **`PostgreSQL` (`database()`):** Verifies `SELECT 1 FROM ... LIMIT 0` across all 7 tables (`workspaces`, `audit`, `ingestion_jobs`, `marg_locations`, `marg_clause_index`, `public.marg_members`, `public.marg_events`) and confirms `public.marg_events` is published in `supabase_realtime`.
2. **`Auth` (`auth()`):** Queries `{SUPABASE}/auth/v1/settings` with `apikey`.
3. **`Storage` (`storage()`):** Verifies bucket `marg-private` exists with `public == False`.
4. **`Ollama` (`ollama()`):** Checks `{OLLAMA_URL}/api/tags` contains `OLLAMA_EMBED_MODEL` (`DISABLED` if unset).
5. **`Gemini` (`gemini()`):** Validates `GEMINI_MODEL` metadata (`DISABLED` unless `MARG_ENABLE_GEMINI=1`).
6. **`Poppler` (`renderer()`):** Runs `pdftoppm -v`.
7. **`OCR` (`ocr()`):** Runs `tesseract --version` (`DISABLED` unless `MARG_ENABLE_OCR=1`).

### 8.4 Reproducible CLI Verification Commands

```powershell
# Run from d:\MARG.io\backend:
python -m pytest -q
python -m pytest -q -k "curve or rule or chainage or geometry or embedding"
python -m marg.check_services

# Verify frontend production TypeScript + Next.js Turbopack static build (from d:\MARG.io\frontend):
npm run build
```
