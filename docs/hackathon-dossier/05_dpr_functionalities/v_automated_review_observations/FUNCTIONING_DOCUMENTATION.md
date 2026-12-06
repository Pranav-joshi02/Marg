# Functionality (v): Automated Generation of Review Observations — Functioning Documentation

> **Module Scope:** [`backend/marg/validation.py`](file:///d:/MARG.io/backend/marg/validation.py), [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py), [`backend/marg/pdf_layout.py`](file:///d:/MARG.io/backend/marg/pdf_layout.py), [`backend/marg/repository.py`](file:///d:/MARG.io/backend/marg/repository.py), [`frontend/src/review.tsx`](file:///d:/MARG.io/frontend/src/review.tsx), [`supabase/migrations/202612020001_marg.sql`](file:///d:/MARG.io/supabase/migrations/202612020001_marg.sql)  
> **Runtime Modes:** `MARG_MODE=local` (SQLite + local object directory) and `MARG_MODE=shared` (Supabase PostgreSQL 15+ / PostGIS 3.3.7 / pgvector 0.8.2 / Auth / Storage / Realtime)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. End-to-End Architecture & Module Call Graph

MARG separates **stateless proof computation** (`validation.py`), **transactional state mutation & REST authorization** (`api.py` + `repository.py`), **bounded visual rendering** (`pdf_layout.py`), and **client-side evidence inspection & adjudication** (`frontend/src/review.tsx`). No part of the observation pipeline calls an unconstrained generative model to compose findings; every observation is deterministically derived from `check['outcome'] == 'fail'` inside an atomic revision transaction.

![Proof-Carrying Observation Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

### 1.1 Responsibility Matrix Across Code Modules

| Layer | File & Line Range | Core Symbols | Responsibility in Observation Pipeline |
|---|---|---|---|
| **Check & Proof Engine** | `backend/marg/validation.py` (`L167-L521`) | `make_fact`, `make_check`, `numeric_check`, `embedded_cost_checks`, `curve_plan_checks`, `evaluate`, `boq_key`, `source_lineages`, `revision`, `revision_checks`, `migrate_observation_keys` | Normalizes SI `Decimal` operands, executes rule checks, computes SHA-256 `fingerprint` hashes, dedupes `check_results`, emits `machine_proposed` observations, and reconciles `superseded` / `pass` / `not_checked` states across revisions |
| **HTTP API & Guards** | `backend/marg/api.py` (`L531-L685`, `L923-L971`) | `observation_page`, `observation_detail`, `passing_recheck`, `decision`, `Review`, `evidence_preview`, `review_region`, `RegionReview`, `events`, `analytics`, `export`, `csv_safe` | Enforces RBAC (`READ`, `EDITOR`), paginates observations, computes `can_resolve`, validates `Review` payloads, enforces optimistic `version` and `passing_recheck` `409` gates, renders Poppler crops, and exports safe JSON/CSV packs |
| **PDF Preview & Residual Boxing** | `backend/marg/pdf_layout.py` (`L16-L134`) | `previews`, `inspect_layout`, `residuals`, `table_rows` | Streams bounded single-page Poppler `pdftoppm` rasters (`scale=1400` for preview, `768` for residual detection) and extracts `[left, top, right, bottom]` normalized `bbox` coordinates |
| **Transactional Persistence** | `backend/marg/repository.py` (`L20-L111`) | `Repository.change`, `Repository.event`, `Repository.audit`, `get_blob`, `put_blob` | Acquires row-level lock (`SELECT ... FOR UPDATE` in PostgreSQL or `BEGIN IMMEDIATE` in SQLite), commits mutated `workspaces.state`, writes `marg.audit` JSON, and emits `public.marg_events` Realtime pings |
| **Database Schema & Triggers** | `supabase/migrations/202612020001_marg.sql` (`L7-L69`) | `marg.workspaces`, `marg.audit`, `marg.keep_audit()`, `audit_append_only`, `public.marg_events` | Enforces schema isolation (`REVOKE ALL ON SCHEMA marg`), RLS membership checks, and database-level immutability (`BEFORE UPDATE OR DELETE OR TRUNCATE` trigger) |
| **Officer Adjudication SPA** | `frontend/src/review.tsx` (`L205-L387`) | `Observations`, `ProofPage`, `Evidence`, `RegionDetails`, `Facts` | Renders paginated observations queue, manages modal proof drawer (`<dialog>`), cancels stale fetches via `AbortController`, loads blob previews, enforces `can_resolve` dropdown state, and dispatches field tasks |

![Observation Lifecycle State Machine](../../assets/diagrams/arch_12_observation_lifecycle.png)

---

## 2. Deterministic Check Evaluation & Proof Generation (`validation.py`)

### 2.1 Fact Materialization & Usability Preconditions

Before any rule evaluates, `source_facts(source)` and `facts_and_assets(sources, retained)` (`validation.py#L94-L175`) transform raw extracted `blocks` and `records` into typed `Fact` dictionaries via `make_fact()`:

```python
def make_fact(block, source, key, value, unit, identity, index):
    return {
        'id': block['id'],
        'key': key,
        'raw': block['raw'],
        'value': value,
        'unit': unit,
        'formula': block.get('formula'),
        'asset': identity,
        'row': index,
        'role': source['role'],
        'source': source['id'],
        'source_name': source['name'],
        'locator': block['locator'],
        'status': 'extracted' if value is not None and not block.get('review_required') else 'unresolved',
        **{k: block[k] for k in ('method', 'derived_from') if k in block},
        'usable': value is not None and not block.get('review_required') and (
            source['status'] == 'parsed' or (
                source['status'] == 'partial'
                and block.get('method') in ('native_pdf', 'native_office', 'officer_verified')
                and ('coverage' in source or any('lack native text' in issue for issue in source['diagnostics']))
            )
        ),
    }
```

A fact is eligible to participate in a passing or failing check **only** if `fact['usable'] is True` and `fact['locator']` is non-empty. Four conditions immediately set `usable=False` and `status='unresolved'`:
1. **Excel Formula Cell (`block.get('formula')`):** `source_facts()` explicitly forces `usable=False, status='unresolved'` so MARG never trusts potentially stale `<v>` caches in `.xlsx` files.
2. **Ambiguous Comma Grouping (`normalize()`):** Single-comma strings without a decimal point (e.g., `"3,50"`, which could mean European `3.50` or malformed thousands) return `(None, None)`. Only unambiguous Western 3-digit groups (`1,250.00`) or Indian 2,2,3 groups with `>= 2` commas (`1,25,000`, `12,50,000`) normalize cleanly.
3. **Unreviewed Visual / OCR Regions (`block.get('review_required')`):** Any region flagged by `pdf_layout.residuals()`, `table_rows()`, or OCR remains `unresolved` until an officer verifies it via `review_region()`.
4. **Non-Verified Partial Sources:** Blocks from `partial` sources lacking `native_pdf`, `native_office`, or `officer_verified` provenance cannot silently trigger passes or failures.

### 2.2 `numeric_check()` Operator Semantics

Every numeric comparison in MARG flows through `numeric_check(rule, asset, comparison, facts, count, unique=True)` (`validation.py#L385-L407`):

```python
def numeric_check(rule, asset, comparison, facts, count, unique=True):
    inputs = [fact for fact in facts if fact['usable'] and fact['locator']]
    values = [decimal(fact['value']) for fact in inputs]
    if not unique or len(inputs) != count or len(inputs) != len(facts) or any(value is None for value in values):
        return make_check(
            rule, asset, comparison, 'insufficient_evidence', facts,
            'Required comparable values are missing, ambiguous or unverified.'
        )
    tolerance = Decimal(rule['tolerance'])
    if rule['operator'] == 'product':
        quantity, rate, declared = values
        expected = quantity * rate
        delta = abs(expected - declared)
        fail = delta > tolerance
        trace = f'{quantity} × {rate} = {expected}. Declared {declared}. Absolute difference {delta}, tolerance {tolerance}.'
    elif rule['operator'] == 'minimum':
        minimum = Decimal(rule['minimum'])
        fail = values[0] + tolerance < minimum
        trace = f'Observed {values[0]}. Approved minimum {minimum}, tolerance {tolerance}.'
    else:
        a, b = values
        delta = abs(a - b)
        fail = delta > tolerance
        unit = inputs[0]['unit'] or ''
        trace = f'|{a} − {b}| = {delta.normalize():f} {unit}. Tolerance {tolerance} {unit}.'
    return make_check(rule, asset, comparison, 'fail' if fail else 'pass', inputs, trace)
```

Notice the strict **completeness invariant** in line 388: `not unique or len(inputs) != count or len(inputs) != len(facts) or any(value is None for value in values)`. If a duplicate row appears in the same schedule (`len(left) == 2`), or a counterpart fact is missing (`len(inputs) == 1` when `count == 2`), or one operand is an unverified formula (`len(inputs) != len(facts)`), `numeric_check()` short-circuits to `'insufficient_evidence'` and preserves *all* candidate `facts` in the check payload so the officer can inspect the exact conflict.

### 2.3 Embedded Cost Checks (`B01`–`B04`) & Display-Rounding Bounds

When PDFs contain structured financial tables extracted by `cost_register.py` (`section_role` in `{'boq', 'rate_analysis', 'rate_component'}`), `embedded_cost_checks()` (`validation.py#L294-L382`) executes four deterministic financial rules:

1. **`B01` (Printed BOQ Line Amount):** Checks `quantity × rate == amount` (`tolerance='0.50'` INR when no custom product rule overrides it).
2. **`B02` (BOQ vs. Analysed Unit Rate):** Matches a BOQ item against a `rate_analysis` block sharing `asset_id`, normalized `generic.description`, `generic.pay_unit`, optional `generic.specification`, and `generic.document_revision`. Compares `rate` vs `analysis_rate` with `tolerance='0.01'` INR. If `generic.specification` is absent on the BOQ row, it appends: `'Matched on printed description and unit. Verify specification against the BOQ before appraisal.'`
3. **`B03` (Printed Rate Component Extension):** For each `rate_component` row (`component_quantity`, `component_rate`, `component_amount`), computes exact interval-arithmetic display rounding tolerances from the printed decimal exponents:
   ```python
   dq, dr, da = [Decimal(1).scaleb(v.as_tuple().exponent) / 2 for v in (qty, rate, amount)]
   tolerance = abs(rate) * dq + abs(qty) * dr + dq * dr + da
   ```
   This guarantees that legitimate 2-decimal printed currency rounding never causes false-positive `B03` observations, while genuine arithmetic errors fail immediately.
4. **`B04` (Printed Direct Cost Subtotal):** Sums all `component_amount` operands on the same page, verifies `len(amounts) == expected_component_count`, computes `tolerance = sum(Decimal(1).scaleb(v.as_tuple().exponent) / 2 for v in values)`, and compares `abs(sum(components) - direct_cost) > tolerance`.

### 2.4 Horizontal Curve Plan-vs-Schedule Checks (`X04`) & Chainage Isolation

- **Reference-System Isolation (`evaluate()` lines `L253-L255`):** When reconciling an asset across `schedule` vs `drawing` or `report`, if `asset['system'] == 'unspecified'` and both `left` and `right` exist, MARG refuses to emit a pass or fail and records `outcome='insufficient_evidence'` with trace `'Verify asset identity: chainage reference system is unspecified.'`.
- **Printed Curve Agreement (`curve_plan_checks()` lines `L263-L291`):** Pairs `curve_schedule` and `curve_plan` records within the same source by `asset_id`. Before comparing `radius_m`, `transition_m`, and `superelevation_pct` at `tolerance='0'`, it requires unique, usable, and identical `asset_id`, `generic.printed_revision`, and `pi_station` values on both schedule and plan. Any mismatch in printed revision or PI station forces `unique=False` (`insufficient_evidence`) with an explicit diagnostic `reason`.

---

## 3. Incremental Revision Engine, Proof Fingerprinting & Supersession Mechanics

### 3.1 `revision(project, changed)` Execution Sequence

Every source upload, source replacement (`supersedes`), evidence region review (`review_region`), rule activation (`approve_rule`), or manual revalidation (`POST /validation-runs`) invokes `revision(project, changed)` (`validation.py#L457-L521`).

```python
NORMALIZATION_VERSION = 7

def revision(project, changed):
    project['revision'] += 1
    number = project['revision']
    prior = project['revisions'][-1] if project['revisions'] else {}
    compatible = prior.get('normalization_version') == NORMALIZATION_VERSION
    same_sources = compatible and not changed and prior.get('snapshot') == project['active']
    policy = sha256(
        json.dumps([project['manifest'], [r for r in project['rules'] if r['state'] == 'active']], sort_keys=True).encode()
    ).hexdigest()
    metadata = {
        'id': number, 'at': now(), 'changed_sources': changed, 'snapshot': project['active'][:],
        'normalization_version': NORMALIZATION_VERSION, 'policy': policy,
    }
    if same_sources and prior.get('policy') == policy:
        project['checks'] = [dict(c, revision=number, changed=False) for c in project['checks']]
        metadata.update(result_set=prior.get('result_set', prior['id']), changed_checks=0)
        project['revisions'].append(metadata)
        return
```

#### Step-by-Step Breakdown:
1. **Unchanged Snapshot Fast Path:** If `NORMALIZATION_VERSION == 7` matches, `changed == []`, active source IDs match, and the SHA-256 `policy` digest (manifest + active rules) matches, `revision()` skips fact extraction and rule re-evaluation entirely, referencing `prior.get('result_set', prior['id'])` with `changed_checks=0`.
2. **Fact Retention Across Unchanged Sources:** When `changed` is non-empty and `compatible` is `True`, `facts_and_assets()` retains normalized facts for all untouched sources (`retained = (f for f in project['facts'] if f['source'] not in invalidated)`) and re-materializes only the newly added or reviewed sources.
3. **Lineage-Aware BOQ Keys (`source_lineages()` & `boq_key()`):**
   ```python
   def source_lineages(project):
       lineage = {}
       for source in project['sources']:
           lineage[source['id']] = lineage.get(source.get('supersedes'), source['id'])
       return lineage

   def boq_key(rule, source, row, asset, count, lineage):
       identity = [lineage[source], asset] if asset and count == 1 else [source, row]
       return json.dumps([rule, 'boq', *identity], separators=(',', ':'))
   ```
   Because `source_lineages()` maps every replacement source back to the root `source['id']` of its replacement chain, uniquely identified BOQ items preserve the exact same `check['key']` across Revision 1, Revision 2, and Revision 3—even if inserted rows shift the CSV/XLSX row index.
4. **Proof Fingerprinting & `check_results` Deduplication:**
   ```python
   proof = [check['rule_version'], check['category'], check['outcome'], check['trace'], [i['id'] for i in check['inputs']]]
   check['fingerprint'] = sha256(json.dumps(proof).encode()).hexdigest()
   check['changed'] = not compatible or old is None or old['fingerprint'] != check['fingerprint']
   check['id'] = uid() if check['changed'] else old['id']
   check['revision'] = number
   if check['changed']:
       results[check['id']] = check.copy()
   ```
   Rather than duplicating thousands of identical check objects inside every entry of `project['revisions']`, MARG stores unique changed proofs once in `project['check_results']` and stores compact `result_ids` lists per revision. Historical reconstruction via `revision_checks(project, snapshot)` (`L431-L439`) restores any revision's full check table on demand.
5. **Observation Reconciliation:**
   - **Existing active observation, unchanged fingerprint:** Skipped (`continue`)—preserves officer `state`, `version`, `severity_override`, and `history`.
   - **Existing active observation, changed failure fingerprint:** Marks old observation `current=False, revalidation='superseded', revalidated_revision=number` and appends a fresh `machine_proposed` observation (`version=1`).
   - **Previously failing observation that now passes or was dropped:** Marked `current=False, revalidation=item['outcome'] if item else 'not_checked', revalidated_revision=number`.

![Revision Lineage and Changed Checks](../../assets/screenshots/10-revisions-lineage.png)

---

## 4. Observation REST API & Pydantic Contracts (`api.py`)

All observation, revision, audit, and export endpoints reside under `/api/v1` in [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py). Authentication is enforced via `Actor = Annotated[str, Depends(actor)]` (`L104-L129`), which returns `'local-reviewer'` in `MARG_MODE=local` and validates the Supabase Bearer JWT via `GET {SUPABASE}/auth/v1/user` in `MARG_MODE=shared`.

### 4.1 Endpoint Specification Matrix

| Endpoint | Method | Allowed Roles | Query / Body Schema | Response & Concurrency Semantics |
|---|---|---|---|---|
| `/api/v1/projects/{id}/observations` | `GET` | `READ` (`owner`, `officer`, `uploader`, `expert`, `committee`, `auditor`) | `?severity=&state=&asset=&offset=0` | Paginates `50` items/page; strips `history[]` & `check.inputs[]` for fast list rendering; `403` for `field` |
| `/api/v1/projects/{id}/observations/{oid}` | `GET` | `READ` | Path `observation_id` | Returns full observation with `inputs[]`, `history[]`, and computed boolean `can_resolve` |
| `/api/v1/projects/{id}/observations/{oid}/decisions` | `POST` | `EDITOR` (`owner`, `officer`) | `Review` JSON (`action`, `reason`, `version`, `severity`) | Atomic state + `version + 1` update; `409` on stale `version` or `resolved` without `passing_recheck` |
| `/api/v1/projects/{id}/revisions/{number}` | `GET` | `READ` | Path `number: int` | Returns revision metadata + reconstructed `checks[]` via `revision_checks()` |
| `/api/v1/projects/{id}/validation-runs` | `POST` | `EDITOR` | Empty POST | Calls `revision(project, [])`; reuses `result_set` if sources/rules unchanged |
| `/api/v1/projects/{id}/events` | `GET` | `EDITOR \| {'auditor'}` | None | Returns up to `250` latest events from `marg.audit` ordered `seq DESC` |
| `/api/v1/projects/{id}/analytics` | `GET` | `READ` | None | Runs DuckDB `GROUP BY outcome` query over `project['checks']` (Python fallback if DuckDB absent) |
| `/api/v1/projects/{id}/exports/{kind}` | `GET` | `READ` | `kind` in `{'facts', 'review'}`; filter params | Streams `review-r{N}.json` or `facts-r{N}.csv` (`csv_safe()` sanitized) |

### 4.2 `Review` Pydantic Schema & Validation Rules (`api.py#L634-L685`)

```python
class Review(BaseModel):
    action: Literal['confirmed', 'rejected', 'needs_verification', 'clarification_requested', 'resolved', 'reopened']
    reason: str = Field(min_length=3, max_length=2000, pattern=r'\S')
    version: int = Field(ge=1)
    severity: Literal['Critical', 'Major', 'Minor', 'Advisory'] | None = None
```

Key validation guards executed inside `decision()`:
1. **Role Guard:** `authorize(project, user, EDITOR)` rejects `uploader`, `expert`, `committee`, `auditor`, and `field` with `HTTP 403` (`"Your project role does not allow this action."`), and non-members with `HTTP 404` (`"Project or record not found."`) to prevent project-ID enumeration.
2. **Whitespace-Only Reason Rejection:** `pattern=r'\S'` rejects blank spaces like `"   "` with `HTTP 422`.
3. **Optimistic Version Check:** `if item['version'] != review.version: raise HTTPException(409, 'The observation has changed. Refresh and retry.')`.
4. **Resolution Proof Gate:** `if review.action == 'resolved':` calls `passing_recheck(project, item)`; if `None`, raises `HTTPException(409, 'Resolution requires a passing check in the current revision.')`. When passing, attaches `check_id=passing['id'], checked_revision=project['revision']` to both `event` and `item['history']`.

### 4.3 Example API Request & Response Trace

**Request (`POST /api/v1/projects/{pid}/observations/{oid}/decisions`):**
```json
{
  "action": "confirmed",
  "reason": "Confirmed 5 m span discrepancy via evaluator smoke test.",
  "version": 1,
  "severity": "Critical"
}
```

**Response (`200 OK`):**
```json
{
  "id": "fcf789f4-1a78-4287-86d4-7c32c844003c",
  "check": { "...": "preserved immutable Revision 1 proof" },
  "state": "confirmed",
  "current": true,
  "version": 2,
  "severity_override": "Critical",
  "history": [
    {
      "observation_id": "fcf789f4-1a78-4287-86d4-7c32c844003c",
      "prior": "machine_proposed",
      "action": "confirmed",
      "reason": "Confirmed 5 m span discrepancy via evaluator smoke test.",
      "severity": "Critical",
      "actor": "local-reviewer",
      "at": "2026-12-06T10:15:12.408112+00:00"
    }
  ]
}
```

---

## 5. Poppler Rasterization, Bounding-Box Cropping & Evidence Review Flow

### 5.1 On-Demand Preview Endpoint (`api.py#L539-L564` & `pdf_layout.py#L16-L41`)

When an officer inspects a PDF-backed input inside an observation's proof drawer, `evidence_preview()` executes a bounded single-page render:

```python
@app.get(V1 + '/projects/{project_id}/sources/{source_id}/evidence/{block_id}/preview')
def evidence_preview(project_id: str, source_id: str, block_id: str, user: Actor):
    from .pdf_layout import previews
    import re
    project = authorize(repo.read(project_id), user, READ)
    source = find(project['sources'], source_id)
    block = find(source['blocks'], block_id)
    page = re.match(r'^Page (\d+)\b', block['locator'])
    if source['mime'] != 'application/pdf' or not page:
        raise HTTPException(404, 'This item has no PDF page preview.')
    number = int(page[1])
    stream = previews(get_blob(source['key']), number, first=number, scale=1400)
    try:
        image = next(stream)
    finally:
        stream.close()
    if image is None:
        raise HTTPException(503, 'The page renderer is unavailable. Open the original document.')
    if block.get('bbox'):
        from PIL import ImageDraw
        image = image.convert('RGB')
        x, y, r, b = block['bbox']
        ImageDraw.Draw(image).rectangle((x * image.width, y * image.height, r * image.width, b * image.height), outline='#e55517', width=3)
    output = BytesIO()
    image.save(output, format='PNG')
    return Response(output.getvalue(), media_type='image/png', headers={'Cache-Control': 'private, no-store'})
```

Technical safeguards built into this pipeline:
- **Zero Memory Accumulation:** `previews()` writes the PDF into a scoped `TemporaryDirectory()`, invokes `pdftoppm -f <N> -l <N> -scale-to 1400 -gray` (`timeout=45`), copies the single target `.pgm` via Pillow (`Image.open(...).copy()`), immediately unlinks the temporary `.pgm`, and closes the generator in `finally: stream.close()`.
- **Decompression Bomb Protection:** `api.py` sets `Image.MAX_IMAGE_PIXELS = 26_000_000` globally.
- **Exact Normalized Coordinate Mapping:** `pdf_layout.inspect_layout()` converts PDF user-space coordinates `(x, y, right, top)` relative to `page.mediabox` (`ox, oy, w, h`) into top-left-origin normalized `[0..1]` fractions:
  `[(x - ox)/w, 1 - (top - oy)/h, (right - ox)/w, 1 - (y - oy)/h]`, clamped to `[0, 1]`. Pillow maps these back onto the 1400 px PNG canvas with a 3-pixel `#e55517` (safety orange) bounding rectangle.

| B-07 Proof Dialog with Poppler PDF Highlight | Evidence Inspector with Unresolved Region Review |
| :---: | :---: |
| ![B-07 Proof Dialog](../../assets/screenshots/03-b07-proof-dialog-pdf.png) | ![Evidence Inspector](../../assets/screenshots/11-evidence-inspector.png) |

### 5.2 Promoting Flagged Regions to Facts & Observations (`review_region`)

When `pdf_layout.residuals()` or `table_rows()` flags an `unassigned visual region` or `unmapped columns` block (`review_required=True`), officers resolve it via `POST /api/v1/projects/{pid}/sources/{sid}/evidence/{bid}/review` (`api.py#L567-L603`):

1. Validates `RegionReview(revision, disposition, reason, values, more_rows)`.
2. Enforces optimistic concurrency on the project revision (`project['revision'] != payload.revision` -> `HTTP 409`) and ensures `parent.get('review')` is not already finalized (`HTTP 409`).
3. If `disposition == 'mapped'`:
   - Requires at least `asset_id` and one `NUMERIC` field in `values`.
   - Validates every alias via `ALIAS` and `normalize(key, alias, raw)[0] is not None`.
   - Appends new blocks tagged `method='officer_verified'` and `derived_from=block_id`, plus a new structured row in `source['records']`.
   - If `more_rows=True`, appends the review to `parent['reviewed_rows']` while keeping `parent` open for additional rows from the same table/drawing region; otherwise seals `parent['review']`.
4. Recomputes `source['coverage']['unresolved']` and `source['coverage']['unreadable']`, then invokes `revision(project, [source_id])`, immediately generating any new `machine_proposed` observations triggered by the newly mapped engineering facts.

---

## 6. Transactional Persistence, Optimistic Locking & Append-Only Audit Triggers

### 6.1 `Repository.change()` Atomic Transaction Protocol (`repository.py#L81-L106`)

```python
@contextmanager
def change(self, project_id, actor, action, job=None):
    with self.connect() as db:
        if not self.pg:
            db.execute('BEGIN IMMEDIATE')
        row = self.sql(db, 'SELECT state FROM workspaces WHERE id=?' + (' FOR UPDATE' if self.pg else ''), (project_id,)).fetchone()
        project = json.loads(row[0]) if row else None
        detail = {}
        yield project, detail
        ...
        if project is not None and detail:
            self.sql(db, 'UPDATE workspaces SET state=? WHERE id=?', (json.dumps(project), project_id))
            ...
            self.event(db, project, actor, action, detail)
```

In `MARG_MODE=shared`, `Repository.connect()` sets `SET LOCAL search_path TO marg, pg_catalog` (`timeout=8`). Calling `SELECT state FROM workspaces WHERE id=%s FOR UPDATE` acquires an exclusive PostgreSQL row lock before reading `project['observations']`, ensuring that two simultaneous `POST /decisions` requests serialize cleanly: the first increments `version` from `1` to `2` and commits; the second immediately sees `version == 2 != 1` and aborts with `HTTP 409`, rolling back without touching `marg.audit`.

![MARG Database ERD and Security Architecture](../../assets/diagrams/arch_06_database_erd_security.png)

### 6.2 PostgreSQL Schema Isolation, RLS & `audit_append_only` Trigger

From [`supabase/migrations/202612020001_marg.sql`](file:///d:/MARG.io/supabase/migrations/202612020001_marg.sql):

```sql
create schema if not exists marg;
revoke all on schema marg from public, anon, authenticated;

create table marg.audit (
  seq bigint generated always as identity primary key,
  project_id text not null references marg.workspaces(id),
  payload text not null
);
create index audit_project_seq on marg.audit (project_id, seq desc);

create function marg.keep_audit() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'Audit events are append-only';
end;
$$;
create trigger audit_append_only before update or delete or truncate on marg.audit
for each statement execute function marg.keep_audit();
```

Simultaneously, `Repository.event()` inserts a sanitized metadata ping into `public.marg_events (project_id, revision, event_type)`—which is published to `supabase_realtime` and protected by RLS policy `marg_events_members` (`exists (select 1 from public.marg_members ... user_id = (select auth.uid()))`). Thus, subscribed officer browsers receive live revision notifications without ever exposing private DPR evidence payloads over Realtime channels.

---

## 7. Frontend State Management, Proof Drawer & Accessibility (`review.tsx`)

### 7.1 `Observations()` Component Architecture (`frontend/src/review.tsx#L309-L387`)

The `Observations` component coordinates URL-synchronized filtering, race-free async loading, modal proof inspection, and officer adjudication:

1. **URL-Driven Filter State (`useSearchParams`):** Reads `severity`, `state`, `asset`, `finding`, and `offset` directly from URL search parameters. Changing any filter resets `offset` so deep links (such as clicking a finding from `/overview`, `/corridor`, `/evidence`, or `/field`) always open the exact observation proof drawer cleanly.
2. **Stale-Fetch Cancellation (`AbortController`):** Both the list query (`GET /observations?...`) and proof detail query (`GET /observations/{finding}`) attach an `AbortController` whose cleanup function aborts in-flight requests whenever filters or `project` reload—preventing slower earlier responses from overwriting fresher state.
3. **Native `<dialog>` Modal Drawer with `motion/react`:** Uses an accessible `<dialog ref={drawer} className="proof-dialog" aria-labelledby="proof-title">` opened via `drawer.current?.showModal()` and synchronized with `?finding=`. Wrapped in `<MotionConfig reducedMotion="user">` (`app.tsx`), animations respect `prefers-reduced-motion`.
4. **`ProofPage` Blob Lifecycle (`review.tsx#L284-L307`):**
   ```tsx
   raw(endpoint, { signal: controller.signal })
     .then(response => response.blob())
     .then(blob => {
       if (controller.signal.aborted) return
       objectUrl = URL.createObjectURL(blob)
       setImage(objectUrl)
     })
   ```
   Because `<img>` tags cannot attach Bearer `Authorization` headers natively, `ProofPage` fetches the PNG preview through `raw()` (which injects the Supabase JWT), creates an in-memory `blob:` URL, and revokes it on unmount (`URL.revokeObjectURL(objectUrl)`) to prevent browser memory leaks across dozens of page inspections.
5. **Dynamic Resolution Guard & Field Dispatch:**
   - Action `<select name="state">` filters `states.filter(state => state !== 'machine_proposed' && (state !== 'resolved' || selected.can_resolve))` (`L380`).
   - When `editor(project) && selected.current`, renders a direct link to `/field?finding={selected.id}&asset={selected.check.asset}&title={...}` (`L379`).

| Observations Queue (`/observations`) | Field Operations Assignment (`/field`) |
| :---: | :---: |
| ![Observations List](../../assets/screenshots/14-observations-list.png) | ![Field Desktop](../../assets/screenshots/15-field-desktop.png) |

---

## 8. Deterministic Exports, DuckDB Analytics & Security Sanitization

### 8.1 JSON Review Pack & Formula-Safe CSV Exports (`api.py#L948-L970`)

```python
def csv_safe(value):
    text = str(value if value is not None else '')
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text

@app.get(V1 + '/projects/{project_id}/exports/{kind}')
def export(project_id: str, kind: Literal['facts', 'review'], user: Actor, q: str = '', asset: str = '', source: str = '',
           state: str = '', severity: str = ''):
    project = authorize(repo.read(project_id), user, READ)
    if kind == 'facts':
        output = StringIO(newline='')
        writer = csv.writer(output)
        columns = ['key', 'raw', 'value', 'unit', 'status', 'asset', 'source_name', 'source', 'locator']
        writer.writerow(['revision', *columns])
        for fact in fact_rows(project, q, asset, source):
            writer.writerow([project['revision'], *(csv_safe(fact[k]) for k in columns)])
        return file_response(output.getvalue().encode('utf-8-sig'), f'facts-r{project["revision"]}.csv', 'text/csv')
    findings = [item for item in project['observations'] if (not state or item['state'] == state) and
                (not severity or (item['severity_override'] or item['check']['severity']) == severity) and (not asset or item['check']['asset'] == asset)]
    report = {'project': project_card(project, user), 'generated_at': now(), 'revision': project['revision'],
              'filters': {'state': state, 'severity': severity, 'asset': asset}, 'sources': [public_source(s) for s in project['sources']],
              'observations': findings, 'checks': project['checks']}
    return file_response(json.dumps(report, indent=2).encode(), f'review-r{project["revision"]}.json', 'application/json')
```

### 8.2 Response Security Headers & DuckDB Outcome Analytics

- **HTTP Middleware (`api.py#L37-L45`):** Every API response—including `/exports/*` and `/preview`—injects `X-Request-ID`, `Cache-Control: private, no-store`, and `X-Content-Type-Options: nosniff`.
- **RFC 5987 Attachment Disposition:** `file_response()` encodes download filenames with `attachment; filename*=UTF-8''` + `quote(name, safe='')`.
- **In-Memory DuckDB Analytics (`api.py#L929-L946`):** `/api/v1/projects/{id}/analytics` loads `project['checks']` into an ephemeral DuckDB connection (`1.4.3`), runs `SELECT outcome, count(*) FROM results GROUP BY outcome ORDER BY outcome`, and returns `{'revision': ..., 'engine': 'duckdb', 'counts': ..., 'total': ...}` (falling back to pure Python if `duckdb` is not installed).

![Discrepancy and Cost Impact Analytics](../../assets/charts/04_discrepancy_and_cost_impact.png)

---

## 9. Test Suite Verification & Operational Diagnostics

### 9.1 Verified Automated Assertions (`backend/tests/test_workflow.py`)

Every mechanism documented above is covered by deterministic automated tests in the `47/47` passing `pytest` suite:

| Test Function (`backend/tests/test_workflow.py`) | Verified Invariants |
|---|---|
| `test_comparison_proof_revision_and_review` | Verifies `B-07` observation creation, `can_resolve=False` while failing, `409` rejection on premature `resolved`, `409` rejection on stale `version`, Revision 2 replacement yielding `can_resolve=True`, preserved `history[]`, and `marg.audit` trail |
| `test_ambiguous_inputs_and_unspecified_chainage_abstain` | Verifies duplicate schedule rows (`len > 1`) and `unspecified` chainage systems produce `insufficient_evidence` with zero false observations |
| `test_unchanged_snapshot_reuses_check_results` | Verifies `POST /validation-runs` increments revision with `changed_checks=0` and reuses `result_set` |
| `test_embedded_cost_join` | Verifies `B01`–`B04` PDF rate-analysis linking, component exponent display-rounding tolerance bounds, and subtotal verification |
| `test_indian_number_formatting_and_security_edge_cases` | Verifies `1,25,000` Indian grouping normalization, `3,50` ambiguity guard, `csv_safe()` `'=CMD()` quoting on `/exports/facts`, and `safe_zip` streaming byte caps |
| `test_officer_pdf_review_acceptance` | Verifies end-to-end PDF span reconciliation (`B-81` `30 m` vs `25 m`), `preview` PNG rendering with orange bbox, `0.173 s` Revision 2 recheck (`1/5` checks changed), and `99.8 MiB` RSS ceiling |
| `test_shared_live.py` (live Supabase suite) | Verifies `audit_append_only` trigger, two-account `404` isolation, RLS `[]` on PostgREST, `public.marg_events` Realtime inserts, and `field` `403` on `/observations` |

### 9.2 Diagnostic Runbook for HTTP Status Codes

| HTTP Status | Trigger Condition | Operator / Client Resolution |
|---|---|---|
| `401 Unauthorized` | Missing or expired Supabase Bearer JWT in `shared` mode | Frontend auto-triggers `supabase.auth.signOut()` and prompts re-authentication (`AUTH-01` fix) |
| `403 Forbidden` | `field` role requesting `/observations` or `uploader`/`committee`/`auditor` posting `/decisions` | Expected RBAC boundary; escalate adjudication to an `officer` or `owner` member |
| `404 Not Found` | Non-member accessing `project_id`, or `evidence_preview()` called on non-PDF / non-`Page N` block | Confirm project membership or open `/sources/{sid}/original` for non-PDF sources |
| `409 Conflict` | (a) Stale `Review.version`, (b) `action='resolved'` when `passing_recheck()` is `None`, (c) `region_review` on stale revision | Reload observation detail (`GET /observations/{oid}`) to obtain current `version` and `can_resolve` status |
| `422 Unprocessable Entity` | Whitespace-only `reason`, invalid `action` enum, or `mapped` region missing `asset_id` + numeric field | Supply valid `>= 3`-char rationale and canonical `ALIAS` field pairs |
| `503 Service Unavailable` | `pdftoppm` missing on host `PATH` during `/preview`, or Supabase Auth timeout | Verify `python -m marg.check_services` (`Poppler: OK`, `Auth: OK`); fallback to `/original` PDF download |


---

## 10. Canonical Normalization, Unit Conversion & Alias Resolution (`validation.py`)

Before any check generates an observation, every extracted raw string passes through `ALIAS` mapping and `normalize(key, alias, raw)` (`backend/marg/validation.py#L10-L87`). Deterministic normalization ensures that heterogeneous consultant conventions (feet vs. metres, `12+400` vs. `km 12.400`, Indian `2,2,3` lakhs/crores vs. Western thousands) converge to uniform SI `Decimal` strings without silent coercion errors.

### 10.1 Canonical Field Registry & Unit Multipliers

| Canonical Key | Recognized Source Header Aliases (`ALIAS`) | Category | Normalization Output `(value, unit)` |
|---|---|---|---|
| `asset_id` | `asset_id`, `structure_id`, `bridge_id`, `item_id`, `item_code` | Identity | Upper-cased trimmed string (`B-07`, `HC-03`, `RW-502`) |
| `chainage_system` | `chainage_system`, `station_system` | Identity | Lower-cased trimmed string (`design`, `existing`, or `"unspecified"`) |
| `chainage_m` | `chainage_m`, `chainage`, `station` | `METRIC` | `12+400` -> `12400`, `km 12.4` -> `12400`, `12400 m` -> `12400`, unit `'m'` |
| `span_m` | `span_m`, `span_ft`, `span`, `span_length_m` | `METRIC` | `ft -> 0.3048`, `mm -> 0.001`, `cm -> 0.01`, `km -> 1000`, `m -> 1` |
| `clear_span_m` | `clear_span_m`, `clear_span` | `METRIC` | Same metric multiplier table; suffix `_m` defaults unitless numbers to `'m'` |
| `overall_length_m` | `overall_length_m`, `overall_length` | `METRIC` | Same metric multiplier table |
| `width_m` | `width_m`, `width_ft`, `width` | `METRIC` | Supports explicit unit suffix or `_m` / `_ft` header suffix fallback |
| `radius_m`, `transition_m`, `circular_length_m`, `elevation_m` | Same canonical names | `METRIC` | Normalized to `'m'` |
| `pi_station`, `ts_station`, `sc_station`, `cs_station`, `st_station` | Same canonical names | `STATIONS` | Accepts `A+BBB` or `km X.Y` strictly; bare numbers return `(None, None)` |
| `quantity`, `rate`, `analysis_rate`, `amount`, `direct_cost`, `component_*` | `quantity`/`qty`, `rate`/`unit_rate`, `amount`/`total_amount`, etc. | `NUMERIC` | Validated `Decimal` (`abs <= 1e15`), `unit=None` |
| `gradient_pct`, `superelevation_pct`, `deflection_deg` | Same canonical names | `NUMERIC` | Strips trailing `%` for percentages; returns `'%'` or `'deg'` |

### 10.2 Digit-Grouping & Decimal Safety Guard (`normalize()` lines `L53-L87`)

```python
if ',' in text:
    # A lone separator can denote a decimal or a thousands group; Indian 2,2,3 grouping has >= 2 commas.
    western = re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?', text, re.I)
    indian = re.fullmatch(r'[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?', text, re.I)
    if not (western or indian) or (text.count(',') == 1 and '.' not in text):
        return None, None
    text = text.replace(',', '')
```

This rule prevents two high-consequence DPR ingestion bugs:
- **European Decimal Comma Ambiguity:** A cell containing `"3,50"` (single comma, no decimal point) could represent `3.50` or a truncated thousands string. MARG returns `(None, None)`, forcing `status='unresolved'` and `insufficient_evidence` rather than silently multiplying by `100`.
- **Indian Lakhs/Crores Support:** `1,25,000` and `12,50,000` match `indian` (`>= 2` commas) and strip commas cleanly before `Decimal` parsing—verified directly in `04_boq_with_discrepancy.csv` row `E-04` (`1,25,000 × 10 = 12,50,000`).

### 10.3 `boq_coverage(project)` Summary Calculation (`validation.py#L413-L428`)

In parallel with individual `B01`–`B04` checks, `revision()` computes `project['boq_coverage']` using worst-outcome priority per `(source, row)`: `priority = {'pass': 0, 'insufficient_evidence': 1, 'fail': 2}`. If a single BOQ row passes `B01` arithmetic (`quantity × rate == amount`) yet fails `B02` rate-analysis reconciliation, `boq_coverage` classifies that row as `failed` so executive dashboards never over-report clean BOQ coverage.

---

## 11. Large-DPR Checkpointed Evidence Streaming & Frontend Inspector Internals

### 11.1 Offloading Bulk Evidence from Transactional Snapshots (`page_batches.py` & `api.py#L320-L335`)

For multi-thousand-page DPRs (such as the `1,614`-page `Synthetic_DPR_NH999_Master.pdf` or `1,608`-page `Sample_DPR_NH48E_Master.pdf`), keeping every raw text block inside `marg.workspaces.state` would bloat transactional JSON reads and writes. MARG resolves this via `page_batches.extract_batches()`:

1. **24-Page Checkpointed Batches:** PDFs exceeding 120 pages are processed in `24`-page chunks (`68` batches for `1,614` pages), writing gzip-compressed batch packets to `{identity}/extraction/{sha256}.gz` in private storage and recording compact metadata `{'first': first, 'last': last, 'key': blobkey, 'inspected': ..., 'blocks': ...}` on the source.
2. **Overflow Bisection:** If any `24`-page chunk hits `ITEM_LIMIT` (`40,000` blocks), `extract_batches()` recursively bisects `(first, mid)` and `(mid+1, last)` until each packet fits safely within memory bounds (`80.94 MiB` peak `tracemalloc` heap on NH999).
3. **Cache Invalidation Key:** Batch checkpoints hash `[digest, role, MARG_ENABLE_OCR, pypdf_version, pdftoppm_path, tesseract_path, adapter_code_sha256]`, guaranteeing deterministic cache reuse on retries without serving stale parser logic.
4. **Sanitized API Projection (`public_source` & `evidence_batch`):** `GET /projects/{id}` strips `blocks`, `records`, `key`, `geometry`, `page_batches.key`, and `continuation_header` via `public_source()`. Officers can still download any raw 24-page gzip packet on demand through `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}` (protected by `READ` RBAC).

### 11.2 `Facts`, `Evidence`, and `RegionDetails` UI Mechanics (`frontend/src/review.tsx#L169-L282`)

| UI Component (`review.tsx`) | API Endpoint Consumed | Key Engineering Behaviour |
|---|---|---|
| `Facts` (`/data`) | `GET /facts?q=&asset=&source=&offset=&limit=50` & `GET /exports/facts` | Server-paginated normalized fact explorer (`limit` capped at `200` server-side); displays `raw`, `formula` badge if present, normalized `value + unit`, `status` badge, and deep link to `/evidence?source={sid}&block={fid}` |
| `Evidence` (`/evidence`) | `GET /sources/{sid}/evidence?offset=&block=&unresolved=` & `GET /batches/{first}` | Displays source coverage summary (`inspected of pages`, `table_rows`, `unresolved_regions`, `unresolved`), filter toggle for unresolved items, bidirectional links back to `/observations?finding={obs_id}`, and batch archive downloads |
| `RegionDetails` (inline in `Evidence`) | `GET /evidence/{bid}/preview` & `POST /evidence/{bid}/review` | Parses `field=value` lines for `mapped` disposition, enforces unique keys client-side before POST, supports `more_rows` multi-row table transcription, and manages preview blob URL revocation |

---

## 12. End-to-End Revision & Audit Event Payload Trace

The following chronological trace illustrates the exact sequence of transactional records committed to `workspaces.state`, `marg.audit`, and `public.marg_events` across a complete observation lifecycle:

1. **T1 — Initial DPR Upload (`commit_upload` -> `revision(..., [schedule_id, gad_id])`):**
   - `workspaces.state` updates `revision = 1`, populates `facts[]`, `assets[]`, `checks[]`, `check_results{}`, and appends `B-07` observation (`id = obs_1`, `state = "machine_proposed"`, `current = True`, `version = 1`).
   - `marg.audit` inserts `{ "action": "revision.changed", "revision": 1, "detail": { "source_ids": [...], "supersedes": null } }`.
   - `public.marg_events` inserts `(project_id, 1, 'revision.changed')`, notifying connected clients via Supabase Realtime.
2. **T2 — Officer Confirmation (`POST /observations/{obs_1}/decisions`):**
   - Request carries `version = 1`, `action = "confirmed"`, `severity = "Critical"`, `reason = "Verified 5 m span discrepancy on Sheet 1."`.
   - `workspaces.state` updates `obs_1` to `state = "confirmed"`, `version = 2`, `severity_override = "Critical"`, appends entry to `obs_1.history`.
   - `marg.audit` inserts `{ "action": "review.changed", "revision": 1, "detail": { "observation_id": obs_1, "prior": "machine_proposed", "action": "confirmed", "severity": "Critical" } }`.
3. **T3 — Stale Concurrent Edit Attempt (`POST /observations/{obs_1}/decisions` with `version = 1`):**
   - Fails immediately on `item['version'] != review.version` (`2 != 1`) with `HTTP 409`. Neither `workspaces.state` nor `marg.audit` is modified.
4. **T4 — Consultant Submits Corrected GAD (`POST /uploads` with `supersedes = gad_id`):**
   - `revision()` advances `revision = 2`, replaces active GAD source, recalculates `SPAN:design:B-07:schedule vs drawing` -> `outcome = "pass"` (`|30 − 30| = 0 m`), and updates `obs_1` (`current = False`, `revalidation = "pass"`, `revalidated_revision = 2`).
5. **T5 — Officer Final Closure (`POST /observations/{obs_1}/decisions` with `version = 2`, `action = "resolved"`):**
   - `passing_recheck()` locates the Revision 2 `pass` check (`check_r2_id`), permits transition to `state = "resolved"`, increments `version = 3`, and records `check_id = check_r2_id, checked_revision = 2` permanently in both `obs_1.history` and `marg.audit`.

---

## 13. Verified Cross-Layer Security & Trigger Verification Matrix

| Security / Governance Invariant | Database / Code Enforcement | Live PostgreSQL / Pytest Proof |
|---|---|---|
| **Append-Only Audit Immutability** | `audit_append_only` trigger (`BEFORE UPDATE OR DELETE OR TRUNCATE`) on `marg.audit` | Verified via `information_schema.triggers` in `test_shared_live.py` (`raise exception 'Audit events are append-only'`) |
| **Schema & PostgREST Isolation** | `REVOKE ALL ON SCHEMA marg FROM public, anon, authenticated`; RLS enabled on all 7 tables | Verified `anon` has 0 privileges; cross-user PostgREST query to `public.marg_events` returns `[]` |
| **Private PDF & Photo Storage** | `marg-private` bucket (`public = false`, `25,165,824` byte limit); API-proxied `get_blob()` | Verified unauthenticated storage fetches rejected; `field` role gets `403` on `/sources/{sid}/original` |
| **Formula-Injection-Safe CSV Exports** | `csv_safe()` prepends `'` to values starting with `=`, `+`, `-`, `@` (after `lstrip()`) | Verified in `test_indian_number_formatting_and_security_edge_cases` (`'=CMD()` payload) |
| **HTTP Header Hardening** | Global FastAPI `@app.middleware('http')` | Every response includes `X-Request-ID`, `Cache-Control: private, no-store`, and `X-Content-Type-Options: nosniff` |


---

## 14. Appendix: Observation API Contracts, `RegionReview` Promotion & Export Reference

### 14.1 Observation Decision Request & Response Contract (`POST .../observations/{oid}/decisions`)

```json
// Request Body (Pydantic Review model, api.py#L634-L638)
{
  "action": "confirmed",
  "reason": "Verified 5.0 m span mismatch between Structure Schedule R2C5 (30 m) and GAD Page 1 (25 m).",
  "version": 1,
  "severity": "Critical"
}

// Response Body (200 OK — Observation Detail)
{
  "id": "obs_b07_span_r1",
  "state": "confirmed",
  "current": true,
  "version": 2,
  "severity_override": "Critical",
  "can_resolve": false,
  "history": [
    {
      "actor": "local-reviewer",
      "at": "2026-12-06T09:15:10+00:00",
      "prior": "machine_proposed",
      "action": "confirmed",
      "reason": "Verified 5.0 m span mismatch between Structure Schedule R2C5 (30 m) and GAD Page 1 (25 m).",
      "severity": "Critical"
    }
  ]
}
```

### 14.2 `RegionReview` Mapping & Promotion Sequence (`POST .../evidence/{bid}/review`)

When an officer verifies a flagged `unassigned visual region` or `OCR candidate` block (`review_required=True`):
1. **Input Validation (`RegionReview`, `api.py#L531-L536`):** Accepts `revision`, `disposition` (`'mapped' | 'decorative' | 'unreadable'`), `reason`, `values: dict[str, str]`, and `more_rows: bool`.
2. **Concurrency & Double-Review Guard (`HTTP 409`):** Rejects if `project['revision'] != payload.revision` or if `parent.get('review')` is already sealed.
3. **Canonical Fact Promotion (`disposition == 'mapped'`):**
   - Validates `asset_id` and at least one `NUMERIC` field exist in `values`.
   - Normalizes each entry via `ALIAS` and `validation.normalize()`, rejecting invalid tokens with `HTTP 422`.
   - Appends verified blocks (`method='officer_verified'`, `derived_from=block_id`, inherited `bbox` & `locator`) and a structured row into `source['records']`.
   - Recomputes `source['coverage']['unresolved']` and invokes `revision(project, [source_id])`, immediately promoting the verified drawing figure into downstream `compare` / `B01` checks and generating structured observations if discrepancies exist.

### 14.3 Filtered Audit Export Contract (`GET /exports/review` & `GET /exports/facts`)

| Export Endpoint | Format & Headers | Filter Parameters | Guaranteed Contents |
|---|---|---|---|
| `GET /api/v1/projects/{id}/exports/review` | `application/json`, `attachment; filename*=UTF-8''review-r{n}.json`, `Cache-Control: private, no-store` | `state`, `severity`, `asset` | `project` card, `generated_at`, `revision`, `filters`, sanitized `sources[]`, filtered `observations[]` (with full `history[]` & `inputs[]`), and `checks[]` |
| `GET /api/v1/projects/{id}/exports/facts` | `text/csv` (UTF-8 BOM), `attachment; filename*=UTF-8''facts-r{n}.csv` | `q`, `asset`, `source` | `revision, key, raw, value, unit, status, asset, source_name, source, locator` with `csv_safe()` formula-injection protection |


### 14.4 Observation State-Transition & Concurrency Guard Matrix (`api.py#L634-L685`)

| Current `state` | Requested `action` | Preconditions Enforced Server-Side | Resulting State & Audit Event |
|---|---|---|---|
| `machine_proposed` | `confirmed` | `version` matches; `role in {'owner', 'officer'}`; `reason.strip()` non-empty; optional `severity` override | `state='confirmed'`, `version += 1`, `review.changed` in `marg.audit` |
| `machine_proposed` | `clarification_requested` | Same as above | `state='clarification_requested'`, `version += 1` |
| `machine_proposed` / `confirmed` | `needs_verification` | Same as above; typically paired with `POST /field-tasks` referencing `observation=obs_id` | `state='needs_verification'`, `version += 1` |
| `machine_proposed` / `confirmed` | `rejected` | Same as above; documents why machine finding is false-positive or waived | `state='rejected'`, `version += 1`, retained in historical exports |
| Any active / `revalidation='pass'` | `resolved` | **`passing_recheck(project, obs)` MUST return a current Revision `pass` check** matching `result_key`; else **`HTTP 409`** | `state='resolved'`, `version += 1`, logs `check_id` + `checked_revision` in `history[]` |
| `resolved` | `reopened` | `version` matches; officer supplies non-empty rationale | `state='reopened'`, `version += 1`, enables further review/field tasks |
| Any | Any (`version != obs['version']`) | Optimistic lock conflict detected under `SELECT ... FOR UPDATE` / `BEGIN IMMEDIATE` | **`HTTP 409 Conflict`** — zero mutation to workspace or `marg.audit` |

### 14.5 Realtime UI Synchronization & Poppler Proof Architecture (`app.tsx`, `review.tsx`, `api.py`)

When an officer clicks **Show source page** inside `/observations` (`review.tsx:ProofPage`) or saves a decision:
1. **Authenticated Image Fetch:** Because standard browser `<img>` tags cannot transmit Supabase Bearer headers, `ProofPage` executes `raw('/api/v1/projects/{id}/sources/{sid}/evidence/{bid}/preview', { signal: controller.signal })`, converts the response into a memory-scoped `URL.createObjectURL(blob)`, and revokes it automatically in `useEffect` cleanup.
2. **Poppler Render & Orange BBox Highlight:** Server-side `evidence_preview()` renders the exact single PDF page via `pdftoppm -f <page> -l <page> -scale-to 1400 -gray` inside a self-cleaning `TemporaryDirectory()`, draws a 3-pixel `#e55517` bounding rectangle over `block['bbox']`, and returns `image/png` with `Cache-Control: private, no-store`.
3. **Live Multi-Officer Sync (`public.marg_events`):** Every committed decision writes a sanitized notification `(project_id, revision, 'review.changed')` to `public.marg_events` (RLS-scoped to `public.marg_members`). Subscribed browser tabs running `ProjectShell` (`app.tsx`) receive the Supabase Realtime `postgres_changes` `INSERT` event and refresh `GET /api/v1/projects/{id}` immediately alongside the `30 s` fallback polling interval.


---

## 15. Observation Queue Filtering & Field-Task Dispatch Contract (`api.py` & `review.tsx`)

To support high-volume DPR reviews (`100+` observations across `1,600+` pages) without client-side rendering stalls, `/observations` uses server-side pagination paired with cross-module deep linking:

### 15.1 Server-Side Observation Pagination (`GET /api/v1/projects/{id}/observations`)
- **Supported Query Parameters:** `severity` (`Critical` | `Major` | `Minor` | `Advisory`, matching `obs['severity_override'] or obs['check']['severity']`), `state` (`machine_proposed` | `confirmed` | `rejected` | `needs_verification` | `clarification_requested` | `resolved` | `reopened`), `asset` (exact composite key such as `design:B-07`), and `offset` (`>= 0`).
- **Page Window & Ordering:** Returns `50` items per page (`limit = 50`), ordered so active findings (`current=True`) appear before historical/resolved findings while preserving insertion sequence. `field` role requests return `HTTP 403`.

### 15.2 Observation-to-Field Task Linkage (`POST /api/v1/projects/{id}/field-tasks`)
When an officer sets an observation to `needs_verification` and clicks **Assign field verification** inside the proof drawer (`review.tsx:L379`):
1. `assign()` (`api.py#L803-L825`) verifies `observation` exists in `project['observations']` and enforces `obs['check']['asset'] == payload.asset` (`HTTP 422` on mismatch).
2. Resolves `target` `[longitude, latitude]` from explicit coordinates or `asset['point']`, persisting a `geography(Point, 4326)` row in `marg.marg_locations` (in `shared` mode).
3. Links `task['observation'] = payload.observation`, allowing `GET /observations/{oid}` and `GET /field` to cross-navigate bidirectionally between office proof drawers and mobile PostGIS-verified site photos.


### 15.3 Audit Event Schema (`marg.audit`) & Complete `exports/review` JSON Contract

Every state mutation across observations, crossings, rules, sources, and field tasks writes an immutable record to `marg.audit` (`Repository.event()`, `repository.py#L60-L64`):

```json
{
  "revision": 2,
  "actor": "local-reviewer",
  "at": "2026-12-06T09:16:04+00:00",
  "action": "review.changed",
  "detail": {
    "observation_id": "obs_b07_span_r1",
    "prior": "confirmed",
    "action": "resolved",
    "severity": "Critical",
    "check_id": "check_r2_b07_pass",
    "checked_revision": 2
  }
}
```

When an appraisal committee requests an offline evidence package (`GET /api/v1/projects/{id}/exports/review?state=resolved&severity=Critical`), `api.export()` (`L953-L970`) serializes a self-contained JSON document preserving `project` metadata (`id`, `name`, `highway`, `package`, `revision`, `audit_summary`), active filter criteria, sanitized `sources[]` (`public_source()`), filtered `observations[]` (including nested `check.inputs[]`, `check.trace`, `check.fingerprint`, and complete `history[]`), and all current `checks[]`—guaranteeing full regulatory non-repudiation outside the live application.
