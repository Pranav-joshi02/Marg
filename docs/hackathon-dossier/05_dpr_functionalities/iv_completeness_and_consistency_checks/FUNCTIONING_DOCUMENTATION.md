# Functionality (iv): Completeness & Consistency Checks — Functioning Documentation

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**Primary Backend Modules:** [`backend/marg/validation.py`](file:///d:/MARG.io/backend/marg/validation.py), [`backend/marg/cost_register.py`](file:///d:/MARG.io/backend/marg/cost_register.py), [`backend/marg/workbook.py`](file:///d:/MARG.io/backend/marg/workbook.py), [`backend/marg/extraction.py`](file:///d:/MARG.io/backend/marg/extraction.py), [`backend/marg/page_batches.py`](file:///d:/MARG.io/backend/marg/page_batches.py), [`backend/marg/worker.py`](file:///d:/MARG.io/backend/marg/worker.py), [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py), [`backend/marg/repository.py`](file:///d:/MARG.io/backend/marg/repository.py)

---

## 1. Module Topology & Processing Pipeline

The Completeness & Consistency Checks subsystem verifies submission manifest completeness (`COVERAGE`), tracks line-level BOQ evaluation coverage (`boq_coverage`), enforces exact `Decimal` BOQ arithmetic (`B01`/`BOQ`), reconciles multi-page embedded PDF rate analyses and resource component subtotals (`B02`, `B03`, `B04`), quarantines Excel `<f>` formulas (`workbook.py`), and preserves check identities across superseding document uploads (`source_lineages`, `boq_key`, `revision`).

```mermaid
flowchart TD
    Upload["POST /projects/{id}/uploads<br/>(supersedes optional)"] --> Route{"repo.pg?"}
    Route -->|Shared PG| Stage["put_blob() + queue_ingestion()<br/>202 Accepted"]
    Stage --> Worker["worker.py:claim_ingestion()<br/>FOR UPDATE SKIP LOCKED (45m lease)"]
    Route -->|Local SQLite| Extract["extraction.extract()"]
    Worker --> Extract
    Extract -->|.xlsx/.xlsm| WB["workbook.py<br/>read_workbook(), sheet_rows()<br/>Quarantine <f> formulas"]
    Extract -->|.pdf > 120p| Batch["page_batches.py<br/>24p checkpoints, binary split"]
    Extract -->|.pdf <= 120p| CostReg["cost_register.py<br/>cost_records() -> boq / rate_analysis / rate_component"]
    Batch --> CostReg
    WB & CostReg --> Commit["api.commit_upload()<br/>supersedes -> deactivate children -> revision()"]
    Commit --> Eval["validation.evaluate()<br/>COVERAGE, product (B01), embedded_cost_checks (B02-B04)"]
    Eval --> Cov["validation.boq_coverage()<br/>received / evaluated / passed / failed / insufficient"]
```

![Cost, BOQ & Completeness Validation Architecture](../../assets/diagrams/arch_11_cost_boq_completeness.png)

### 1.1 Module Responsibility Reference

| Module | Lines | Key Functions / Constants | Role in Completeness & Consistency Auditing |
|---|---|---|---|
| `backend/marg/validation.py` | 521 | `NORMALIZATION_VERSION = 7`, `decimal()`, `normalize()`, `source_lineages()`, `boq_key()`, `evaluate()`, `embedded_cost_checks()`, `numeric_check()`, `boq_coverage()`, `migrate_observation_keys()`, `revision()`, `revision_checks()` | Evaluates `COVERAGE`, `B01`–`B04`, Indian `2,2,3` currency parsing, exponent rounding bounds (`dq`/`dr`/`da`), lineage keys, and snapshot deltas |
| `backend/marg/cost_register.py` | 84 | `LABELS`, `MONEY`, `cost_records()` | Parses column-aligned native PDF BOQ tables, `Rate analysis <id>` blocks, 5-column `rate_component` tables, `Direct cost (Rs) :` footers, and `Doc. No. ... Rev` headers |
| `backend/marg/workbook.py` | 46 | `MAIN`, `REL`, `PKG`, `read_workbook()`, `sheet_rows()` | Safe `defusedxml` OOXML parser excluding external links, resolving `sharedStrings.xml` / `inlineStr`, and preserving both `<v>` caches and `<f>` formulas |
| `backend/marg/extraction.py` | 564 | `ARCHIVE_LIMIT = 100`, `ITEM_LIMIT = 40000`, `identify()`, `safe_zip()`, `unpack_rows()`, `extract_pdf()`, `extract()` | Enforces zip-bomb limits (`MAX_BYTES = 24 MiB`), hidden-sheet & merged-cell diagnostics, embedded object flagging, and PDF batch delegation (`> 120` pages) |
| `backend/marg/page_batches.py` | 94 | `extract_batches()` | Splits large PDFs into 24-page checkpointed `.json.gz` slices with SHA-256 adapter/tool cache keys, binary overflow splitting, and `uuid5` deterministic re-keying |
| `backend/marg/worker.py` | 63 | `process()`, `main()` | Executes queued ingestion jobs with a `60 s` lease-renewal heartbeat thread (`45-minute` lease, `attempt < 3`) |
| `backend/marg/api.py` | 1,112 | `upload()`, `commit_upload()`, `overview()`, `analytics()`, `export()`, `csv_safe()`, `revision_detail()`, `passing_recheck()`, `decision()` | Transactional upload replacement, `audit_summary` computation, DuckDB analytics, CSV injection sanitization, and resolution enforcement |

![MARG Innovation Proof-Carrying Validation Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

---

## 2. Manifest Coverage & BOQ Coverage Ledger (`COVERAGE`, `boq_coverage`, `analytics`)

### 2.1 Submission Manifest Coverage (`COVERAGE`)

In `validation.evaluate(project, facts, assets, previous=None)` (`validation.py` lines 199, 221–224), completeness across expected submission deliverables is computed from `active_sources(project)`:

```python
source_roles = {source['role'] for source in active_sources(project) if source['status'] == 'parsed'}
for role in project['manifest']:
    rule = {'id': 'COVERAGE', 'severity': 'Advisory', 'title': 'Submission completeness', 'tolerance': '0'}
    present = role in source_roles
    checks.append(make_check(
        rule, None, role,
        'pass' if present else 'insufficient_evidence',
        [],
        'Parsed source available.' if present else f'No parsed {role} source is available.'
    ))
```

Design properties enforced by this loop:
1. **Strict `status == 'parsed'` Requirement:** A role whose only active source is `partial` (e.g., an unverified scanned PDF or `.dxf`/image without verified fields), `failed` (corrupt/encrypted PDF), `quarantined` (malicious ZIP), or `unsupported` does **not** enter `source_roles`. Consequently, `COVERAGE` emits `insufficient_evidence` until clean or verified evidence is present.
2. **Superseded Source Exclusion:** `active_sources(project)` filters `project['sources']` by `source['id'] in set(project['active'])`. Replaced files no longer satisfy `COVERAGE`.
3. **Zero False Observation Spam:** Because `COVERAGE` uses severity `'Advisory'` and outcome `'insufficient_evidence'` (never `'fail'`), missing deliverables surface clearly in `/overview` and `/checks` without polluting actionable discrepancy `observations[]`.

### 2.2 BOQ Row Coverage Aggregation (`boq_coverage`)

`boq_coverage(project)` (`validation.py` lines 413–428) computes an exact audit-completion tally across every active BOQ row, including both standalone `role == 'boq'` uploads and `section_role == 'boq'` tables extracted from multi-volume PDFs:

```python
def boq_coverage(project):
    sources = active_sources(project)
    received = sum(sum(r.get('section_role', s['role']) == 'boq' for r in s['records']) for s in sources)
    outcomes = {}
    priority = {'pass': 0, 'insufficient_evidence': 1, 'fail': 2}
    for check in project['checks']:
        if not check['category'].startswith('boq:'):
            continue
        first = next(iter(check['inputs']), {})
        row = (check.get('source', first.get('source')), check.get('row', first.get('row')))
        if row[0] is not None and priority[check['outcome']] >= priority.get(outcomes.get(row), -1):
            outcomes[row] = check['outcome']
    counts = Counter(outcomes.values())
    return {
        'received': received,
        'evaluated': counts['pass'] + counts['fail'],
        'passed': counts['pass'],
        'failed': counts['fail'],
        'insufficient': counts['insufficient_evidence'],
        'active': any(c['rule'] == 'B01' for c in project['checks'])
                  or any(r['operator'] == 'product' and r['state'] == 'active' for r in project['rules'])
    }
```

- **Priority Lattice:** If multiple checks target the same `(source, row)` key, `fail (2)` dominates `insufficient_evidence (1)`, which dominates `pass (0)`.
- **Fallback Row Resolution:** Even if a legacy check omitted top-level `source`/`row` keys, `(first.get('source'), first.get('row'))` recovers the physical origin from `check['inputs'][0]`.
- **`active` Flag:** Explicitly distinguishes *"0 evaluated because no `product`/`B01` rule is active"* (`active=False`, as seen in `test_boq_file_lineage_reordering_and_resolution` prior to rule approval) from *"0 evaluated despite active rule"* (`active=True`).

### 2.3 Summary Telemetry & DuckDB Portfolio Aggregation (`overview` & `analytics`)

- **`GET /projects/{id}?summary=true` (`api.py` lines 352–358):** Computes `audit_summary` server-side without transmitting heavy `checks[]` or `inputs[]` arrays:
  `{'checks': len(checks), 'completed': sum(c['outcome'] in ('pass', 'fail') for c in checks), 'current': len(current), 'awaiting': sum(o['state'] == 'machine_proposed' for o in current), 'affected_assets': sorted({o['check']['asset'] for o in current if o['check']['asset']})}`.
- **`GET /projects/{id}/analytics` (`api.py` lines 929–945):** Loads `project['checks']` into an ephemeral `DuckDB` in-memory table `results (outcome VARCHAR)` and executes `SELECT outcome, count(*) FROM results GROUP BY outcome ORDER BY outcome`, returning `{'revision': ..., 'engine': 'duckdb', 'counts': ..., 'total': ...}` (with automatic pure-Python fallback if `duckdb` is absent).

![Overview Dashboard with Manifest & BOQ Coverage KPIs](../../assets/screenshots/02-overview-dashboard.png)

---

## 3. Native PDF Cost-Register State Machine (`cost_register.py`)

`backend/marg/cost_register.py` (`84` lines) parses structured priced tables embedded inside native PDFs (such as Volume V of a 1,600-page DPR) without relying on heuristic LLM extraction or brittle external PDF-to-HTML converters.

### 3.1 Coordinate Grouping & Column-Band Alignment

`cost_records(runs, number)` receives `(x, y, text, box)` tuples from `pdf_layout.inspect_layout(page)`:
1. **Row Clustering & Top-Down Ordering:** Groups text runs by `round(y)` and iterates `sorted(lines.items(), reverse=True)` (descending PDF Y-coordinate = top-to-bottom reading order), sorting cells left-to-right within each horizontal line (`line.sort()`).
2. **Document Revision Capture:** Scans runs for `re.match(r'Doc\.\s*No\.\s+.+\bRev\s+\S+', text.strip(), re.I)`. If **exactly one** revision banner exists on the page (`len(revisions) == 1`), attaches `document_revision=revisions[0]` to every emitted record so `B02` can enforce cross-page revision parity.
3. **BOQ Column-Band Detection:**
   ```python
   LABELS = {'row': 'bill_row', 'item': 'item_id', 'description': 'description', 'ref': 'scope',
             'unit': 'pay_unit', 'quantity': 'quantity', 'rate (rs)': 'rate', 'amount (rs)': 'amount'}
   ```
   A line becomes the active BOQ `bands` anchor if all cells map uniquely to `LABELS` (plus optional `'specification'`) and `set(LABELS.values()).issubset(keys)`.
   Subsequent rows matching `len(line) == len(bands)` within column boundaries (`x >= left - 3` and `(i + 1 == len(bands) or x < bands[i+1][0] - 2)`) where `quantity`, `rate`, and `amount` all satisfy `MONEY` emit `section_role='boq'` records.

### 3.2 Rate Analysis & 5-Column Resource Component State Machine

When `len(line) == 1`, `cost_records()` scans for Rate Analysis header lines:
- `Rate analysis\s+([\w./-]+)` → initializes `analysis = {'item_id': (match[1], box)}` (supporting codes like `RW-502`, `ST-705`, `T-1`, `ZZ-01`).
- Key-value header lines (`Item : ...`, `Unit : ...`, `Specification : ...`, `Rate per unit (Rs) : ...`) populate `description`, `pay_unit`, `specification`, and `analysis_rate` on `analysis`.
- **Component Table Sub-State (`component_header`):**
  Triggered when `analysis` is active and a line matches `['component', 'type', 'quantity', 'basic rate (rs)', 'amount (rs)']`.
  - Sets `complete = True` and clears `components = []`.
  - Each 5-cell row falling within column bands (`left - 3 <= x < next_left - 2`) whose numeric tail (`line[2:]`: quantity, rate, amount) satisfies `MONEY` appends a `section_role='rate_component'` record tagged with `item_id=analysis['item_id']`.
  - Any non-conforming intermediate row inside the component table (such as `'Unmapped resource'` in `test_analysis_components`) sets `complete = False`.
  - **Footer Closure:** Matching `Direct cost (Rs)\s*:\s*(.+)` records `analysis['direct_cost']`, closes `component_header = None`, and attaches `analysis['component_count'] = str(len(components))` **if and only if** `complete and components`.
- **Emission Guard:** At page end, `components` and `rate_analysis` records are emitted only if `{'item_id', 'description', 'pay_unit', 'analysis_rate'} <= analysis.keys()`.
- **Locator Schema:** Every generated block receives `locator = f'Page {number} / {role} / {subject} / {key}'` and `method = 'native_pdf'`, ensuring 100% traceability back to the exact PDF page and bounding box (`bbox`).

---

## 4. Display-Precision Rounding Bounds & Financial Algebra (`B01`–`B04`)

### 4.1 `B01` Product Check & Rule Interaction

In `validation.evaluate()`, BOQ line arithmetic runs in two complementary paths:
1. **Explicit Active `product` Rule (`BOQ` in `DEMO_RULES`, tolerance `0.01`):** Iterates over `rows[(source, row)]` where `fact['role'] == 'boq'`, computing `boq_key(rule['id'], source, row, asset, item_counts[source, asset], lineage)` and calling `calculate(rule, asset, f'boq:{ref["source_name"]}:{row}', operands, 3, unique)`.
2. **Embedded PDF Fallback (`B01` in `embedded_cost_checks()`, tolerance `0.50`):** When a project has **no** active `product` rule (`not any(r['operator'] == 'product' for r in rules)`), `embedded_cost_checks()` still audits `section_role == 'boq'` PDF tables automatically under `B01` (`Printed BOQ line amount (INR)`, tolerance `0.50`), ensuring embedded PDF BOQ tables in multi-volume DPRs are audited out-of-the-box without requiring manual rule configuration (`test_embedded_cost_join`).

### 4.2 Exact Display-Precision Interval Bounds (`B03` & `B04`)

In `embedded_cost_checks()` (`validation.py` lines 324–350), MARG avoids false rounding errors on printed Rate Analysis tables by computing the exact mathematical rounding uncertainty implied by each operand's displayed decimal precision:

```python
qty, rate, amount = [decimal(f['value']) for f in operands]
# Bound the effect of rounding both printed operands to their displayed precision.
dq, dr, da = [Decimal(1).scaleb(v.as_tuple().exponent) / 2 for v in (qty, rate, amount)]
tolerance = abs(rate) * dq + abs(qty) * dr + dq * dr + da
```

#### Formal Derivation

Suppose the true unrounded spreadsheet values $q^*, r^*, a^*$ satisfy $a^* = q^* \cdot r^*$, and each is printed rounded to its displayed decimal scale $10^{e_v}$ where $e_v = v.\text{as\_tuple}().\text{exponent}$:
$$|q - q^*| \le \frac{10^{e_q}}{2} = dq, \qquad |r - r^*| \le \frac{10^{e_r}}{2} = dr, \qquad |a - a^*| \le \frac{10^{e_a}}{2} = da$$
Writing $q = q^* + \epsilon_q$ and $r = r^* + \epsilon_r$ (equivalently $q^* = q - \epsilon_q$, $r^* = r - \epsilon_r$) and substituting $a^* = q^* r^*$:
$$|q \cdot r - a| = |q \cdot r - (q - \epsilon_q)(r - \epsilon_r) - \epsilon_a| = |r \epsilon_q + q \epsilon_r - \epsilon_q \epsilon_r - \epsilon_a| \le |r| dq + |q| dr + dq \cdot dr + da$$
Wait—note also what happens for integer values like `'10'` (`exponent = 0`): `Decimal(1).scaleb(0) / 2 = Decimal('0.5')`, whereas `'10.00'` (`exponent = -2`) yields `Decimal('0.005')`. Thus trailing decimal places in the source document strictly tighten the admissible rounding bound!

- **Uniqueness Gate on `B03`:** Notice line 337 of `validation.py`:
  `bool(re.search(r'\([^()]+\)$', label))`
  Resource component names in standard rate analyses carry a trailing unit suffix in parentheses (e.g., `'Resource (hr)'`). If the component label lacks a trailing parenthesized unit, `unique=False` causes `numeric_check()` to abstain with `insufficient_evidence` rather than checking an under-specified line.
- **`B04` Subtotal Verification:**
  For the `Direct cost (Rs) :` footer on the **same page** (`footer[0]['locator'].split(' / ')[0] == page`), `B04` verifies:
  1. `len(expected_count) == 1` and `str(len(amounts)) == expected_count[0]['value']` (proving `complete == True` and zero dropped/unmapped lines);
  2. `all(f['usable'] for f in amounts + footer)` and `None not in values`;
  3. `tolerance = sum(Decimal(1).scaleb(v.as_tuple().exponent) / 2 for v in values)`;
  4. `delta = sum(values[:-1]) - values[-1]`;
  5. `result = 'fail' if abs(delta) > tolerance else 'pass'`.

### 4.3 `B02` Cross-Page Semantic Join Logic (`RW-502` & Unit/Spec Guards)

For each `billed` BOQ row `(source, row, asset, group)` within a PDF source, `embedded_cost_checks()` searches `analyses[source, asset]` (`validation.py` lines 360–381):

```python
match_fields = ['generic.description', 'generic.pay_unit']
if group['generic.specification']:
    match_fields.append('generic.specification')
if group['generic.document_revision'] or other['generic.document_revision']:
    match_fields.append('generic.document_revision')
if all(len(group[k]) == len(other[k]) == 1 and group[k][0]['usable'] and other[k][0]['usable']
       and ' '.join(group[k][0]['value'].casefold().split()) == ' '.join(other[k][0]['value'].casefold().split())
       for k in match_fields):
    comparable.extend(other['analysis_rate'])
```

- **Strict Join Invariants:**
  - `description` and `pay_unit` are always mandatory and must match after whitespace collapsing and `.casefold()`.
  - If the BOQ row specifies a `specification` (e.g., `'S1'`), the rate analysis must carry the identical `specification`.
  - If the BOQ table omits `specification` (as occurs on master page `955` for `RW-502` in `Synthetic_DPR_NH999_Master.pdf`), `B02` still executes the comparison on `description` + `pay_unit` and appends an explicit appraisal advisory to `check['trace']`: `'Matched on printed description and unit. Verify specification against the BOQ before appraisal.'`.
  - If **either** the BOQ row or the Rate Analysis carries a `document_revision`, both must carry the exact same revision tag (`document_revision`).
- **Signed Trace (`BOQ - Analysed Rate`):**
  `difference = decimal(inputs[0]['value']) - decimal(inputs[1]['value'])`
  For `RW-502` (`8659` vs `9020`): `8659 - 9020 = -361` → `'Printed BOQ minus analysed rate: -361 INR/cum. Tolerance 0.01 INR/cum. Matched on printed description and unit. Verify specification against the BOQ before appraisal.'`

### 4.4 Verified Check & Coverage JSON Contracts

Below are exact serialized JSON payloads produced by `validation.py` across `COVERAGE`, `boq_coverage`, and `B01`–`B04`:

```json
// 1. COVERAGE checks (validation.py:221-224)
[
  {
    "key": "COVERAGE:None:schedule",
    "rule": "COVERAGE",
    "rule_version": 1,
    "title": "Submission completeness",
    "asset": null,
    "category": "schedule",
    "outcome": "pass",
    "inputs": [],
    "trace": "Parsed source available.",
    "severity": "Advisory",
    "clause": null,
    "tolerance": "0"
  },
  {
    "key": "COVERAGE:None:boq",
    "rule": "COVERAGE",
    "rule_version": 1,
    "title": "Submission completeness",
    "asset": null,
    "category": "boq",
    "outcome": "insufficient_evidence",
    "inputs": [],
    "trace": "No parsed boq source is available.",
    "severity": "Advisory",
    "clause": null,
    "tolerance": "0"
  }
]
```

```json
// 2. boq_coverage object on Project (validation.py:413-428)
{
  "received": 4,
  "evaluated": 3,
  "passed": 2,
  "failed": 1,
  "insufficient": 1,
  "active": true
}
```

```json
// 3. B03 & B04 check keys and tolerances (embedded_cost_checks)
{
  "b03": {
    "key": "B03:unspecified:ZZ-01:component:<source_id>:4:Resource (hr)",
    "rule": "B03",
    "title": "Printed rate component extension (INR)",
    "tolerance": "0.030025",
    "outcome": "pass",
    "trace": "2.00 × 3.00 = 6.0000. Declared 6.00. Absolute difference 0.0000, tolerance 0.030025."
  },
  "b04": {
    "key": "B04:unspecified:ZZ-01:direct cost:<source_id>:Page 1",
    "rule": "B04",
    "title": "Printed direct cost subtotal (INR)",
    "tolerance": "0.010",
    "outcome": "pass",
    "trace": "Component sum 6.00 minus printed direct cost 6.00 = 0.00 INR. Display rounding allowance 0.010 INR."
  }
}
```

![Cost and BOQ Arithmetic Audit View](../../assets/screenshots/06-cost-boq-audit.png)

---

## 5. Currency & Number Normalization (`validation.py` & `cost_register.py`)

Both `validation.normalize()` and `cost_register.MONEY` enforce strict digit-grouping grammars to support Indian lakhs/crores notation without risking European comma-decimal corruption:

- **`cost_register.MONEY` Regex:**
  ```python
  MONEY = re.compile(r'^[+-]?(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?$')
  ```
  Accepts plain integers/decimals (`8659`, `1270.50`), Western `3,3` thousands (`1,343,318.93`), and Indian `2,2,3` lakhs/crores (`1,25,000`, `1,25,52,72,710`), while rejecting malformed or ambiguous tokens (`3,50`, `12,34`) by setting `block['review_required'] = True` instead of assigning `numeric_value`.
- **`validation.normalize()` Comma Validation:**
  ```python
  western = re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?', text, re.I)
  indian = re.fullmatch(r'[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?', text, re.I)
  if not (western or indian) or (text.count(',') == 1 and '.' not in text):
      return None, None
  ```
  - `'1,25,000'` → matches `indian` (`count(',') == 2`) → `'125000'`.
  - `'12,345.60'` → matches `western` (`'.' in text`) → `'12345.60'`.
  - `'3,50'` → fails (`count(',') == 1 and '.' not in text`) → `(None, None)`.
- **`decimal()` Finiteness & Magnitude Cap:** Rejects `NaN`, `Infinity`, `-Infinity`, and numbers with $|x| > 10^{15}$ (`Decimal('1e15')`) so pathological strings cannot trigger `Decimal` exponent blowups.

---

## 6. OOXML Workbook Reader & Quarantine Mechanics (`workbook.py` & `extraction.py`)

### 6.1 Safe OOXML Traversal (`workbook.py`)

`backend/marg/workbook.py` (`46` lines) reads `.xlsx` and `.xlsm` packages using `defusedxml.ElementTree.fromstring` (preventing XXE and billion-laughs XML attacks):

1. **Relationship Filtering (`read_workbook`):** Parses `xl/workbook.xml` and `xl/_rels/workbook.xml.rels`, explicitly skipping any relationship with `TargetMode == 'External'` so external workbook links are never loaded over the network or filesystem. Resolves sheet targets strictly inside `xl/worksheets/`.
2. **Shared Strings & Cell Types (`sheet_rows`):**
   - Loads `xl/sharedStrings.xml` by concatenating all `<t>` descendants inside each `<si>` node (preserving rich-text runs).
   - For each `<c>` cell inside `<row>`:
     - Captures `location = cell.get('r', f'R{index}C{i}')` and `column` letters.
     - Extracts `cache = cell.findtext(f'{MAIN}v')` and `formula = cell.findtext(f'{MAIN}f')`.
     - Resolves `t="inlineStr"` via `<t>` descendants, `t="s"` via `shared[int(cache)]`, and `t="e"` (Excel formula errors like `#REF!`, `#DIV/0!`) to `cache = None`.
     - Yields `(column, location, cache, formula)`.

### 6.2 Workbook Extraction & Quarantine (`extraction.py` lines 409–461)

When `extract()` processes `.xlsx` or `.xlsm`:
1. **Embedded Object Flagging:** Any entry under `xl/media/`, `xl/charts/`, `xl/embeddings/`, or `xl/drawings/` (excluding `/_rels/`) emits an unresolved `field='embedded object'` block with `review_required=True`, shifting `source['status']` to `'partial'`.
2. **Hidden Sheet Visibility Audit:** If `visibility != 'visible'` (e.g., `state="hidden"` or `"veryHidden"`), appends `'Hidden sheet: {title}'` to `source['diagnostics']` while still extracting its cells so hidden adjustments cannot evade inspection.
3. **Merged Cell Preservation:** Detects `<mergeCells>` and emits `'merged range'` blocks (e.g., `Quantities · A1:C1`) plus diagnostic `'{title}: merged ranges retained without filling unmapped cells.'`.
4. **Two-Row Merged Header Resolution (`is_subheader`):** If row 1 contains horizontal merges (`A1:C1`) and row 2 contains non-numeric text matching `ALIAS`, parent and child labels are combined (e.g., `parent / child`) into `headers[col]`.
5. **Formula Quarantine (`source_facts`):** Any cell where `block.get('formula')` is non-empty sets `fact.update(usable=False, status='unresolved')` in `validation.source_facts()`, and blocks composite asset identity assignment if `asset_id` or `chainage_system` is formula-computed.

### 6.3 Archive & Export Hardening (`safe_zip` & `csv_safe`)

- **`safe_zip(data)` (`extraction.py` lines 35–56):** Rejects archives exceeding `ARCHIVE_LIMIT = 100` entries or `MAX_BYTES = 24 MiB` (`25,165,824` bytes), rejects absolute paths, `..` traversal, `:` drive letters, case-insensitive duplicate paths, encrypted entries (`flag_bits & 1`), and symlinks (`(external_attr >> 16) & 0o170000 == 0o120000`). Crucially, it tracks `remaining = MAX_BYTES` across actual streamed bytes (`stream.read(min(65536, remaining + 1))`), thwarting zip bombs with spoofed central-directory `file_size` headers (`test_indian_number_formatting_and_security_edge_cases`). On failure, `extract()` marks the archive `status='quarantined'` and clears `children`.
- **`csv_safe(value)` (`api.py` lines 948–950):** Prepends `'` before any exported cell whose stripped text begins with `'='`, `'+'`, `'-'`, or `'@'` when generating `/exports/facts`.

![Data Explorer Inspecting Normalized Facts and Formula Quarantine](../../assets/screenshots/13-data-explorer.png)

---

## 7. Source Lineage Root Mapping, Check Identity & Revision Delta Engine

### 7.1 `source_lineages()` & `boq_key()`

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

Because `project['sources']` is append-only in chronological upload order, `lineage` resolves any arbitrary replacement chain $S_1 \leftarrow S_2 \leftarrow S_3$ in a single linear pass so `lineage[S_3] == S_1`. When `item_counts[source, asset] == 1` (the BOQ item ID appears uniquely within that source), `boq_key()` anchors the check identity to `[rule, "boq", S_1, asset]`. If a revised file inserts new rows before `asset` (moving `I` from row `0` to row `1`), the check key stays identical, enabling `revision()` to link the new passing check directly to the existing observation (`revalidation='pass'`, `can_resolve=True`). Conversely, duplicate items (`count > 1`) retain `[source, row]` so each duplicate row is audited independently.

### 7.2 `commit_upload()` Supersession & `revision()` Delta Engine

When `POST /projects/{id}/uploads` is called with `supersedes`:
1. **Validation (`api.py` lines 424–459):** Enforces `len(files) == 1`, verifies `supersedes in project['active']` and `not replaced['parent']`, inherits `replaced['role']`, and rejects unparseable replacements (`status in {'failed', 'quarantined', 'unsupported'}`) with HTTP `422` so a broken upload cannot deactivate a valid baseline.
2. **Tree Deactivation:** Deactivates `supersedes` and any child sources extracted from it (`if source['parent'] in removed: removed.add(source['id'])`).
3. **Deduplicated Snapshot Storage (`validation.py` lines 457–521):**
   - Checks `compatible = prior.get('normalization_version') == 7`. If upgrading from a legacy snapshot (`normalization_version < 7`), calls `migrate_observation_keys(project)` to remap old `BOQ:asset:category` observation `result_key` fields onto lineage-stable `boq_key` values while preserving officer decisions (`confirmed`, etc.) whenever `historical['trace'] == check['trace']` and input evidence tuples match (`test_legacy_full_snapshot_with_reviewed_boq_survives_upgrade`).
   - Computes SHA-256 `fingerprint` for each check (`[rule_version, category, outcome, trace, [i['id'] for i in inputs]]`). Unchanged checks reuse their `id` and `check_results[id]` record (`changed=False`), while changed checks persist a new entry in `project['check_results']`.
   - `revision_checks(project, snapshot)` reconstructs any historical revision cleanly from `snapshot['checks']` (legacy) or `[dict(results[key], ...) for key in base['result_ids']]` (delta-stored).

### 7.3 Leased Background Worker (`worker.py` & `repository.py`)

In `shared` mode, `POST /uploads` stages raw files to `marg-private` storage (`24 MiB` max) and calls `repo.queue_ingestion()` (`202 Accepted` with `job_id`).

```sql
UPDATE ingestion_jobs SET state='running', attempt=attempt+1, lease_until=now() + interval '45 minutes'
WHERE id=(SELECT id FROM ingestion_jobs
    WHERE (state='queued' AND available_at <= now() OR state='running' AND lease_until < now()) AND attempt < 3
    ORDER BY available_at, id LIMIT 1 FOR UPDATE SKIP LOCKED)
RETURNING id, project_id, actor, payload, attempt
```

- **Heartbeat Renewal:** `worker.process(job)` spawns a daemon thread renewing `lease_until` every `60 s` via `repo.renew_ingestion(job)`. If renewal fails (`rowcount != 1`), `stop.set()` aborts extraction before `commit_upload()`.
- **Atomic Lease Verification at Commit:** Inside `Repository.change(..., job=job)`, `UPDATE ingestion_jobs SET state='completed', result=..., lease_until=NULL WHERE id=... AND attempt=... AND state='running' AND lease_until > now()` ensures a reclaimed stale worker can never overwrite a newer worker's commit (`RuntimeError('Ingestion lease no longer belongs to the worker')`).
- **Retry & Dead-Lettering:** Transient errors reschedule with exponential backoff (`available_at = now() + 2**attempt seconds`) up to `attempt < 3`; permanent HTTP `4xx` errors fail immediately (`retry=False`).

### 7.4 Legacy Observation Migration & Snapshot Reconstruction (`migrate_observation_keys` & `revision_checks`)

To preserve historical officer review decisions across schema upgrades without corrupting historical revisions (`test_legacy_full_snapshot_with_reviewed_boq_survives_upgrade`):

1. **Key Migration (`migrate_observation_keys(project)`, lines 442–454):**
   When `prior.get('normalization_version') != NORMALIZATION_VERSION` (`7`), scans `project['facts']` for `(source, row, asset)` tuples with `role == 'boq'`, computes `counts[(source, asset)]` and `lineage = source_lineages(project)`, and sets `observation['result_key'] = boq_key(check['rule'], source, row, asset, counts[source, asset], lineage)` on any BOQ observation whose `check['inputs'][0]` belongs to the active pre-upgrade evidence. The original `observation['check']['key']` and `observation['check']['inputs']` remain untouched.
2. **Decision Preservation During Re-Evaluation (lines 501–508):**
   During `revision()`, if `not compatible` and a current observation matches the new check via `observation.get('result_key', historical['key'])`:
   ```python
   evidence_keys = ('id', 'asset', 'key', 'value', 'unit', 'usable')
   old_inputs = [tuple(f.get(k) for k in evidence_keys) for f in historical['inputs']]
   new_inputs = [tuple(f.get(k) for k in evidence_keys) for f in check['inputs']]
   if historical['trace'] == check['trace'] and old_inputs == new_inputs:
       continue
   ```
   Because `trace` and normalized input evidence match, the officer's existing `confirmed` state and review history survive the key-format upgrade intact.
3. **Point-in-Time Reconstruction (`revision_checks(project, snapshot)`, lines 431–439):**
   - Legacy full snapshots (`'checks' in snapshot`) return `snapshot['checks']` directly.
   - Unchanged revalidation runs (`'result_set' in snapshot`) dereference `base = next(r for r in project['revisions'] if r['id'] == snapshot['result_set'])`.
   - Standard delta snapshots reconstruct `[dict(results[key], revision=snapshot['id'], changed=results[key]['revision'] == snapshot['id']) for key in base['result_ids']]` from `project['check_results']`.

![Scalability: Batch Checkpointing & Leased Worker Architecture](../../assets/diagrams/arch_05_scalability_batch_worker.png)

---

## 8. Large-PDF Page Batch Checkpointing (`page_batches.py`)

When `extract_pdf()` encounters a PDF exceeding `120` pages (`len(pdf.pages) > 120`)—or if an extraction batch hits `ITEM_LIMIT = 40,000` blocks (`coverage.get('overflow')`)—it delegates to `page_batches.extract_batches(source, data, pdf, extract_pdf)`:

1. **Deterministic Cache Key:** Hashes `[identity, [digest, source['role'], MARG_ENABLE_OCR, pypdf_version, pdftoppm_path, tesseract_path, adapter_code_sha256]]` across all 7 extraction/validation modules (`page_batches.py`, `extraction.py`, `cost_register.py`, `curve_register.py`, `pdf_layout.py`, `dimensions.py`, `validation.py`). Any code change or binary upgrade automatically invalidates stale checkpoints.
2. **24-Page Checkpointed Slices & Binary Split:** Processes pages in windows of `size = 24`. Each slice tracks `continuation_header` (`stamp = sha256(json.dumps(header))[:16]`) so multi-page table headers propagate deterministically across batch boundaries. If a slice overflows `ITEM_LIMIT`, `process(first, last)` recursively bisects (`mid = (first + last) // 2`) until each sub-batch fits cleanly.
3. **Retry-Safe Atomic Persistence:** Slices free of transient errors (`OCR unavailable`, `OCR crop unavailable`, `page extraction error`, `render unavailable`) are gzip-compressed (`mtime=0` for deterministic SHA-256) and written atomically via temp file rename, then uploaded to object storage as `{identity}/extraction/{sha256}.gz`.
4. **Workspace Compaction & `uuid5` Re-Keying:**
   - Re-keys cached block IDs per source upload (`str(uuid5(NAMESPACE_URL, source['id'] + '/' + old))`) so two identical uploads share extraction work without ID collisions.
   - Collapses verbose non-record `text`, `unmapped columns`, and `unassigned visual region` blocks per page into single summary blocks (`batch_first=first`), keeping transactional workspace JSON lean while exposing full uncompressed page-batch JSON via `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}` (`application/gzip`).

---

## 9. Complete API, Export & UI Verification Reference

### 9.1 Key Endpoints for Completeness, Cost & Revisions

| Method & Endpoint | Role | Purpose & Parameters | Error / Concurrency Semantics |
|---|---|---|---|
| `POST /api/v1/projects/{id}/uploads` | `EDITOR \| {'uploader'}` | Uploads 1–20 files (`role`), or 1 replacement file (`supersedes`), max `24 MiB` total | `201` (local) / `202` (PG queued), `409` (stale `supersedes`), `413` (`>24 MiB`), `422` (unparseable replacement) |
| `GET /api/v1/projects/{id}/jobs/{job_id}` | `READ` | Polls shared-mode async ingestion job (`queued`, `running`, `completed`, `failed`, `attempt`) | `200`, `404` |
| `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}` | `READ` | Downloads gzipped page-batch JSON packet for large PDFs | `200` (`application/gzip`), `404` |
| `GET /api/v1/projects/{id}/sources/{sid}/evidence` | `READ` | Lists source blocks (`?offset=0&block=&unresolved=true`) + linked `observations[]` when `block` specified | `200`, `404` |
| `POST /api/v1/projects/{id}/rules` | `owner \| expert` | Drafts `compare`, `minimum`, or `product` rule (`field in NUMERIC`, `tolerance >= 0`) | `201`, `422` (`product` requires `field == 'amount'`) |
| `POST /api/v1/projects/{id}/rules/{rid}/approve` | `owner \| expert` | Activates draft `compare`/`product` rule and runs `revision(project, [])` | `200`, `409` (non-draft or `minimum` operator gate) |
| `GET /api/v1/projects/{id}/revisions/{number}` | `READ` | Reconstructs exact point-in-time checks via `revision_checks()` | `200`, `404` |
| `GET /api/v1/projects/{id}/analytics` | `READ` | DuckDB (or Python fallback) outcome count roll-up across active checks | `200` |
| `GET /api/v1/projects/{id}/exports/{kind}` | `READ` | Exports `facts-r{n}.csv` (with `csv_safe()`) or `review-r{n}.json` (`?q=&asset=&source=&state=&severity=`) | `200`, `404` |
| `GET /api/v1/projects/{id}/events` | `EDITOR \| {'auditor'}` | Returns latest 250 append-only `audit` events (`seq DESC`) | `200`, `403` |

### 9.2 Verified UI & Benchmark Artifacts

| Visual / Benchmark Artifact | Description | Embedded View |
|---|---|---|
| **Discrepancy & Cost Impact Chart** | Quantitative summary of `E-02` (`₹15,000`), `RW-502` (`-361 INR/cum`), `B-07`, and `C-12` findings | ![Detected Discrepancies](../../assets/charts/04_discrepancy_and_cost_impact.png) |
| **Revision History & Lineage (`/revisions`)** | Displays `changed_checks`, `changed_sources`, and historical check replay via `GET /revisions/{n}` | ![Revisions Lineage](../../assets/screenshots/10-revisions-lineage.png) |

### 9.3 Frontend SPA Integration & Export Data Contracts

The Next.js TypeScript frontend (`frontend/src/types.ts`, `overview.tsx`, `modules.tsx`, `review.tsx`) binds directly to the backend completeness and cost contracts:

1. **Overview Dashboard (`frontend/src/overview.tsx`):**
   - Displays top-level KPI cards for `Source inventory` (`parsed` vs. `sources.length`), `Checks completed` (`audit_summary.completed` of `audit_summary.checks` in `project.revision`), `Active observations` (`audit_summary.current` and `awaiting`), and `Field assignments`.
   - Reads `project.boq_coverage` (`{received, evaluated, passed, failed, insufficient, active}`) to render real-time BOQ completion status alongside manifest `COVERAGE` checks.
2. **Cost & BOQ Audit View (`Cost` in `frontend/src/modules.tsx` lines 122–127):**
   - Filters `project.checks` on `item.category.startsWith('boq:') || ['B01', 'B02', 'B03', 'B04'].includes(item.rule)`.
   - Renders the live header summary: `` `${received} rows received · ${evaluated} checked · ${insufficient} awaiting evidence · ${active ? "arithmetic active" : "arithmetic inactive"}` `` alongside a deep link to `/data?source={active_boq_id}` (`Data Explorer`) so officers can inspect quarantined Excel `<f>` formulas and raw cell values directly.
3. **Revision Lineage Inspector (`Revisions` in `frontend/src/modules.tsx` lines 129–140):**
   - Lists `project.revisions` in reverse chronological order with `item.changed_checks` counts.
   - Selecting any revision invokes `GET /api/v1/projects/{id}/revisions/{item.id}`, rendering `selected.snapshot.length`, `selected.changed_sources`, clickable `/evidence?source={id}` links, and the filtered `CheckTable` of `changed === true` checks.
4. **Standards & Rules Registry (`Rules` in `frontend/src/modules.tsx` lines 142–165):**
   - Allows `owner` and `expert` roles to draft `compare` or `product` rules (`quantity`, `amount`, etc.) and approve drafts via `POST /rules/{rule.id}/approve` with mandatory `reason`, automatically triggering a project-wide `revision(project, [])` recheck.
5. **Audit Export Schemas (`api.py:export()`, lines 953–970):**
   - `GET /exports/facts` streams UTF-8-BOM CSV (`facts-r{n}.csv`) with columns `['revision', 'key', 'raw', 'value', 'unit', 'status', 'asset', 'source_name', 'source', 'locator']`, passing every cell through `csv_safe()`.
   - `GET /exports/review` streams formatted JSON (`review-r{n}.json`) containing `{project, generated_at, revision, filters, sources, observations, checks}` filtered by `?state=&severity=&asset=`.



---

## 10. Appendix: Worked `B01`–`B04` Cost Calculations & Completeness Verification Matrix

### 10.1 Worked Arithmetic & Rounding-Bound Proofs (`E-02`, `E-04`, `RW-502`)

1. **`B01` Priced Line Arithmetic (`04_boq_with_discrepancy.csv` — Item `E-02`):**
   - Extracted raw cells: `quantity = "130"`, `rate = "4500"`, `amount = "570000"`.
   - `Decimal('130') * Decimal('4500') = Decimal('585000')`.
   - `|Decimal('585000') - Decimal('570000')| = Decimal('15000') > Decimal('0.01')` -> **`Fail (Major)`**, trace: `"130 × 4500 = 585000. Declared 570000. Absolute difference 15000 (tolerance 0.01)."`
2. **Indian `2,2,3` Lakhs/Crores Grouping (`04_boq_with_discrepancy.csv` — Item `E-04`):**
   - Extracted raw cells: `quantity = "10"`, `rate = "1,25,000"`, `amount = "12,50,000"`.
   - `normalize()` matches `indian` regex (`r'[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?'`), strips commas -> `rate = Decimal('125000')`, `amount = Decimal('1250000')`.
   - `10 * 125000 = 1250000` -> **`Pass`**.
3. **`B02` Embedded BOQ vs. Rate Analysis (`Synthetic_DPR_NH999_Master.pdf` — Item `RW-502`):**
   - Master Page `955`: BOQ line `R0012`, `item_id = "RW-502"`, `pay_unit = "cum"`, printed `rate = Decimal('8659')`.
   - Master Page `1147`: Rate Analysis header `Rate analysis RW-502`, `Unit: cum`, `Rate per unit (Rs): 9,020` -> `analysis_rate = Decimal('9020')`.
   - Signed difference: `Decimal('8659') - Decimal('9020') = Decimal('-361')` (`|-361| > 0.01`) -> **`Fail (Major)`**, trace: `"Printed BOQ minus analysed rate: -361 INR/cum (8,659 vs 9,020)."`
4. **`B03` & `B04` Display-Precision Rounding Bounds (`embedded_cost_checks()`):**
   - Suppose a printed rate component shows `qty = 0.0294` (`dq = 0.00005`), `rate = 46000.00` (`dr = 0.005`), `amount = 1352.40` (`da = 0.005`).
   - Exact bound: `tol = abs(46000) * 0.00005 + abs(0.0294) * 0.005 + 0.00005 * 0.005 + 0.005 = 2.300147 + 0.005 = 2.305147`.
   - Any component extension within `2.305` passes cleanly as printed rounding; any discrepancy exceeding the theoretical ULP bound triggers an immediate `B03` failure.

### 10.2 Completeness & Cost Test Matrix (`backend/tests/test_workflow.py`)

| Test Function | Verified Completeness / Cost Invariant |
|---|---|
| `test_workbook_preserves_cells_and_merged_ranges` | Hidden sheet detection, merged range preservation (`A1:C1`), `<f>` formula `usable=False` |
| `test_embedded_cost_join` | Parametrized `B01`/`B02` pass, fail, and unit/specification mismatch abstention |
| `test_analysis_components` | Parametrized `B03`/`B04` component extension & direct-cost sum with unmapped-line abstention |
| `test_boq_file_lineage_reordering_and_resolution` | Row reordering across Rev 1 -> Rev 2 preserves `boq_key` and `can_resolve=True` |
| `test_legacy_full_snapshot_with_reviewed_boq_survives_upgrade` | `normalization_version < 7` snapshot upgrade migrates keys while keeping `confirmed` decisions |
| `test_nh999_native_curve_and_rate_excerpt` | Verifies `RW-502` `-361` discrepancy across pages `955` and `1147` of `NH999` master PDF |
| `test_large_pdf_archive_access` & `test_checkpoint_retry_after_reader_recovers` | `121`-page batch archive creation, `404` on missing batch, `OcrUnavailable` non-caching retry |


### 10.3 `cost_register.py` Layout Band & Rate-Component State Machine

Inside multi-thousand-page mixed DPR PDFs (such as `Synthetic_DPR_NH999_Master.pdf` and `Sample_DPR_NH48E_Master.pdf`), BOQ schedules and Rate Analysis sheets share pages with narrative headings, chapter subtotals, and footer disclaimers. `backend/marg/cost_register.py` (`84` lines) isolates structured financial claims deterministically:

1. **Row Clustering & Revision Stamping (`L11–L27`):** Groups positioned text runs by `round(run['y'], 1)` within `2 pt` horizontal rows sorted left-to-right. Any single occurrence of `Doc. No. <doc> Rev <rev>` on the page sets `document_revision` for traceability (`A01`).
2. **Header Band Locking (`L29–L43`):** Scans rows for canonical BOQ headers (`Row`, `Item`, `Description`, `Ref`, `Unit`, `Quantity`, `Rate (Rs)`, `Amount (Rs)`) or Rate-Analysis component headers (`Component`, `Type`, `Quantity`, `Basic rate (Rs)`, `Amount (Rs)`). Records exact column `x`-center positions (`bands`).
3. **BOQ & Component Extraction (`L44–L67`):** Maps subsequent rows onto locked column centers (`|x - cx| <= 26 pt`), requiring row-ID prefixes (`^R\d+D?$` for BOQ) or valid numeric `MONEY` strings (`quantity`, `rate`, `amount`) for rate components. Non-conforming tokens (e.g., ambiguous commas) mark `block['review_required'] = True` instead of silently truncating.
4. **Rate Analysis Header & Direct Cost Footer (`L68–L84`):** Matches `Rate analysis <ITEM_CODE>`, `Item : <desc>`, `Unit : <unit>`, `Specification : <clause>`, `Direct cost (Rs) : <amt>`, and `Rate per unit (Rs) : <rate>`, computing `component_count` per group so `embedded_cost_checks()` (`B04`) detects any dropped component row across page breaks.

### 10.4 `MANIFEST` Coverage & `boq_coverage` Aggregation Rules (`validation.py`)

| Metric Field | Computation Rule (`validation.py:L221–L224, L413–L428`) | Governance Purpose |
|---|---|---|
| `COVERAGE:{role}` check | `pass` if `>= 1` active source for `role in project['manifest']` has `status == 'parsed'`; `insufficient_evidence` (`Advisory`) if missing or `partial` | Prevents silent appraisal sign-off when entire DPR volumes (`drawing`, `boq`, `alignment`) are missing |
| `boq_coverage.received` | Count of distinct `(source, row)` BOQ records across all active `boq` sources | Establishes exact denominator of submitted pay lines |
| `boq_coverage.evaluated` | Rows whose check outcome is `'pass'` or `'fail'` (excludes `insufficient_evidence`) | Distinguishes audited rows from rows blocked on formulas/missing units |
| `boq_coverage.passed / failed` | Worst-case priority per `(source, row)`: `fail (2) > insufficient_evidence (1) > pass (0)` | Ensures a row passing `B01` arithmetic (`qty × rate`) yet failing `B02` rate join reports as `failed` |
| `boq_coverage.active` | `True` whenever at least one `product` rule (`BOQ`) or embedded cost rule (`B01`–`B04`) ran | Surfaces explicit warning on `/cost` if all BOQ rules are disabled |


---

## 11. Multi-Volume Completeness & Consistency Ledger: `NH-999` vs. `NH-48E`

Across both full seven-volume synthetic highway DPR benchmarks, MARG's completeness and cost-consistency primitives address the exact cross-volume defects encountered in NHAI Technical Appraisal Committee reviews:

| Defect Pattern | `Synthetic_DPR_NH999_Master.pdf` (1,614p) | `Sample_DPR_NH48E_Master.pdf` (1,608p, `seed=20261206`) | Engine Module Detecting Defect |
|---|---|---|---|
| **BOQ vs. Rate Analysis (`B02`)** | `RW-502`: Master p. `955` (`8,659`) vs p. `1147` (`9,020`) = **`-361 INR/cum`** | `RW-401` (`1.06x`), `ST-705` (`0.95x`), `RW-502` (`0.96x`) rate mismatches across `CH-3`/`CH-4`/`CH-8` | `cost_register.cost_records()` + `validation.embedded_cost_checks()` |
| **BOQ Line Product (`B01`)** | Verified via `product` (`BOQ`) & `embedded_cost_checks` | `8` arithmetic row errors (`qty × rate != amount`, up to `±4,20,000` INR) across `CH-2`..`CH-9` | `validation.numeric_check()` / `embedded_cost_checks()` |
| **Missing Structure Costing** | `LVUP`/`PUP` omissions & manifest gaps | `LVUP-02` (`Critical`) & `PUP-03` (`Major`) listed in Schedule B (`Vol III`) but omitted from BOQ (`Vol V`) | `COVERAGE` + cross-volume schedule vs BOQ reconciliation (`X01`/`B10`) |
| **Omitted Supporting Studies** | Unassigned regions & missing PDF pages flagged via `residuals()` | `MNB-06`/`ROB-02` missing borehole logs, `MNB-04` missing hydrology, `MNB-10` GAD missing, `V-37` land plan missing | `pdf_layout.residuals()` + completeness catalogue (`C02`–`C04`) |
| **Duplicate & Unit-Mismatched Rows** | Unit-mismatch abstention (`test_embedded_cost_join`) | Duplicate BOQ lines (`RW-302`, `ST-704`, `ST-703`) + unit mismatches (`RW-303`, `ST-713`: `cum` vs `sqm`) | `validation.embedded_cost_checks()` (`B02`/`B09`) |
