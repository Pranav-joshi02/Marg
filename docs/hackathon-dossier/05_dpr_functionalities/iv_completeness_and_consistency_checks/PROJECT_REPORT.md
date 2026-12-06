# Functionality (iv): Completeness & Consistency Checks — Project Report

> **NHAI Problem Statement Area (iv):** *"Identification of missing information, discrepancies and inconsistencies across DPR documents, schedules, drawings and estimates."*  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. Executive Overview & Problem Statement Scope

Detailed Project Reports (DPRs) appraised by the National Highways Authority of India (NHAI) fail public-procurement scrutiny most frequently not from exotic structural errors, but from **systemic completeness gaps and commercial arithmetic inconsistencies** buried across thousands of pages: missing technical volumes or geotechnical borehole logs, Bills of Quantities (BOQs) whose extended amounts do not equal $\text{quantity} \times \text{rate}$, BOQ unit rates that silently diverge from their detailed Rate Analysis annexures, Excel workbooks harboring stale cached formula totals, and revised uploads that alter line order while leaving prior audit findings stale.

In Indian highway packages valued at hundreds or thousands of crores of rupees (for example, the `Sample_DPR_NH48E_Master.pdf` civil estimate exceeding `₹822.56 crore`), a single unverified unit-rate discrepancy or duplicated BOQ line item directly distorts bid estimates, engineer's estimates, and post-award variation claims. Manual review of 200+ page BOQ chapters and 300+ page rate-analysis schedules—especially when formatted with Indian `2,2,3` lakhs/crores digit grouping (`1,25,000`) or split across PDF pages—cannot achieve 100% coverage under human review cycles.

**MARG (Multi-source Audit & Road Governance)** addresses Problem Statement Area (iv) through a **four-layer deterministic completeness and financial consistency architecture**:
1. **Submission Manifest Coverage (`COVERAGE`) & BOQ Coverage Ledger (`boq_coverage`):** Audits whether every required functional role in the project manifest (`schedule`, `drawing`, `boq`, `report`, `alignment`) has at least one cleanly `parsed` active source, and aggregates every active BOQ row across `evaluated`, `passed`, `failed`, and `insufficient` states using a strict priority lattice (`fail > insufficient_evidence > pass`).
2. **BOQ Line Product & Indian `2,2,3` Currency Audit (`B01`):** Verifies $\text{quantity} \times \text{rate} = \text{amount}$ in exact `Decimal` arithmetic across CSV, XLSX, and native PDF BOQ bands, natively supporting Indian lakhs/crores comma grouping (`1,25,000 × 10 = 12,50,000`) while rejecting ambiguous single-comma values (`3,50`) and duplicate column headers.
3. **Embedded Rate-Analysis & Display-Precision Rounding Engine (`B02`, `B03`, `B04`):** Links billed BOQ items to detailed multi-page rate-analysis breakdowns inside thousand-page PDFs—catching the `RW-502` rate discrepancy (`8,659` vs. `9,020` = **`-361 INR/cum`**) across master pages `955` and `1147` of the 1,614-page `Synthetic_DPR_NH999_Master.pdf`—while bounding legitimate printed rounding via exact exponent-derived interval tolerances (`dq`, `dr`, `da`).
4. **Workbook Formula Quarantine & Lineage-Stable Revision Tracking (`workbook.py`, `source_lineages`):** Quarantines Excel `<f>` formula cells so stale `<v>` caches never pass as verified evidence, protects against OOXML ZIP bombs and CSV formula injection, and maps replacement uploads back to their lineage root (`source_lineages`) so officer review decisions track logical BOQ items even when rows are reordered.

![Detected Engineering and Commercial Discrepancies](../../assets/charts/04_discrepancy_and_cost_impact.png)

### 1.1 Summary of Verified Completeness & Consistency Outcomes

| Check Family / Mechanism | Scope & Rule Basis | Verified Benchmark / Fixture Outcome |
|---|---|---|
| **`COVERAGE`** | Project `manifest` (`schedule`, `drawing`, `boq`, etc.) | Explicitly emits `insufficient_evidence` (`Advisory`) when any required role lacks a `parsed` active source; `partial` PDFs with unresolved OCR/image regions do not satisfy `COVERAGE` |
| **`boq_coverage`** | Active `boq` records across all sources | Reports `{received, evaluated, passed, failed, insufficient, active}`; prioritizes `fail > insufficient_evidence > pass` per `(source, row)` |
| **`B01` / `BOQ`** | `abs(qty × rate − amount) <= tol` (`0.01` or `0.50`) | `E-01` (`1270×250 = 317500`) **Pass**; `E-02` (`130×4500 = 585000` vs `570000`) **Fail (`₹15,000`)**; `E-03` **Pass**; `E-04`/`IND-1` (`1,25,000×10 = 12,50,000`) **Pass**; `IND-2` (`12,00,000`) **Fail**; `T-01` (`qty=6,5`) **Insufficient Evidence** |
| **`B02` (BOQ vs. Rate Analysis)** | `rate` vs `analysis_rate` joined on `item_id`, `description`, `pay_unit` (+ optional `specification`, `document_revision`) | **NH999**: `RW-502` p. 955 (`8,659`) vs p. 1147 (`9,020`) → **Fail (`-361 INR/cum`, tol `0.01`)**; unit mismatch (`each` vs `kg`) or spec mismatch (`S1` vs `S2`) → **Insufficient Evidence** |
| **`B03` & `B04` (Rate Components)** | Component `qty × rate = amount` (`B03`) & subtotal sum vs `direct_cost` (`B04`) | Exact `dq/dr/da` rounding allowance; missing/unmapped component rows trigger `insufficient_evidence` on `B04` |
| **Excel `<f>` Quarantine** | `.xlsx` / `.xlsm` formula cells (`workbook.py`) | Cell `<c r="D2"><f>2*3</f><v>6</v></c>` marked `status='unresolved', usable=False`; hidden sheets and merged ranges surfaced in `diagnostics` & `blocks` |
| **Lineage & Revision Revalidation** | `source_lineages()` + `boq_key()` + `revision()` | Reordering `I,5,2,12` from row 0 to row 1 (`J,1,1,1 / I,5,2,10`) preserves `[lineage[source], "unspecified:I"]` key, transitions `can_resolve=True`, and keeps `r1` snapshot immutable |

---

## 2. System Architecture for Completeness & Cost Auditing

MARG's completeness and cost-consistency pipeline connects bounded multi-format extraction (`extraction.py`, `workbook.py`, `cost_register.py`, `page_batches.py`) with exact `Decimal` validation (`validation.py`) and lease-managed background workers (`worker.py`) so multi-thousand-page DPRs audit cleanly without memory spikes or unverified assumptions.

![Cost, BOQ & Completeness Validation Architecture](../../assets/diagrams/arch_11_cost_boq_completeness.png)

### 2.1 Dual-Runtime Proof & Worker Scalability Architecture

1. **Proof-Carrying Evaluation (`validation.py`):** Every `COVERAGE`, `B01`–`B04`, and `BOQ` check records an exact `inputs[]` list citing the source UUID, `source_name`, `locator` (`CSV · R3C5`, `Quantities · D2`, `Page 955 / boq / R0012 / rate`), `raw` printed string, normalized `Decimal` `value`, and `fingerprint` SHA-256 hash.
2. **24-Page Checkpointed Batch Processing (`page_batches.py`):** PDFs exceeding `120` pages (such as the 1,614-page NH999 DPR) automatically enter `extract_batches()`, which streams 24-page slices, computes deterministic SHA-256 cache keys over adapter code + tool versions + file digest, splits any overflowing batch recursively (`mid = (first + last) // 2`), stores compressed `.json.gz` batch artifacts outside transactional workspace JSON, and re-keys block IDs via `uuid5`.
3. **Leased Background Worker (`worker.py` & `repository.py`):** In shared PostgreSQL/Supabase deployments, uploads up to `24 MiB` (`25,165,824` bytes) are staged to `marg-private` storage and queued in `marg.ingestion_jobs`. Workers claim jobs via `FOR UPDATE SKIP LOCKED` with a `45-minute` lease renewed every `60 s` by a background heartbeat thread, automatically reclaiming crashed workers up to `attempt < 3` with exponential backoff (`2 ** attempt` seconds).

![MARG Innovation Proof-Carrying Validation Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

![Scalability: Batch Checkpointing & Leased Worker Architecture](../../assets/diagrams/arch_05_scalability_batch_worker.png)

---

## 3. Submission Manifest Coverage (`COVERAGE`) & BOQ Coverage Ledger (`boq_coverage`)

Completeness in DPR appraisal has two distinct levels: **document-package completeness** (did the consultant submit every required deliverable volume in parseable form?) and **line-item audit coverage** (out of all BOQ rows received, how many were mathematically evaluated, how many passed or failed, and how many could not be evaluated due to missing, ambiguous, or formula-locked cells?).

### 3.1 Manifest Coverage (`COVERAGE`)

Every MARG project carries a `manifest` list chosen from `{'schedule', 'report', 'drawing', 'boq', 'alignment'}` (defaulting to `['schedule', 'drawing', 'boq']` in `NewProject`). During `evaluate()` (`validation.py` lines 199 and 221–224):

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

Key engineering invariants of `COVERAGE`:
- **Requires `status == 'parsed'`:** If a required `drawing` or `boq` file was uploaded as an unverified scan (`status == 'partial'`), failed decryption (`status == 'failed'`), or came from an unsafe archive (`status == 'quarantined'`), `role in source_roles` evaluates to `False`. MARG refuses to report complete submission coverage until an officer either uploads a parseable native file or completes region verification.
- **Active-Source Scope:** Superseded files removed from `project['active']` do not satisfy `COVERAGE`.

### 3.2 BOQ Line Coverage Ledger (`boq_coverage`)

Whereas `COVERAGE` answers *"Is a BOQ file present?"*, `boq_coverage(project)` (`validation.py` lines 413–428) answers *"What fraction of individual BOQ rows were actually audited?"* It counts:
- `received`: total active records whose `record.get('section_role', source['role']) == 'boq'`—capturing both dedicated BOQ CSV/XLSX files **and** BOQ tables embedded inside multi-volume PDF `report` sources.
- Per-row outcome aggregation across all `check['category'].startswith('boq:')` checks using the strict worst-case lattice:
  $$\text{priority}(\texttt{pass}) = 0 < \text{priority}(\texttt{insufficient\_evidence}) = 1 < \text{priority}(\texttt{fail}) = 2$$
- Outputs `{'received': int, 'evaluated': passed + failed, 'passed': int, 'failed': int, 'insufficient': int, 'active': bool}`.

For example, in `test_boq_file_lineage_reordering_and_resolution`:
- Before the `BOQ` product rule is approved (`state='draft'`), `boq_coverage` accurately reports `{'received': 2, 'evaluated': 0, 'passed': 0, 'failed': 0, 'insufficient': 0, 'active': False}`—making it immediately transparent to an NHAI auditor that two BOQ rows were ingested but `0` have been audited yet.
- Once the product rule is activated, `boq_coverage` transitions to `{'received': 2, 'evaluated': 2, 'passed': 1, 'failed': 1, 'insufficient': 0, 'active': True}`.
- Similarly, in the evaluator sample dataset (`Western Bypass Corridor`), `E-01`, `E-02`, `E-03`, and `E-04` are evaluated (`passed=3`, `failed=1`), while `Crossing BOQ.csv` item `12.3` (which supplies `rate = 8000` for crossing take-off linkage without `quantity` and `amount` columns) is explicitly accounted for under `insufficient=1` rather than silently ignored.

![Overview Dashboard with Manifest & BOQ Coverage KPIs](../../assets/screenshots/02-overview-dashboard.png)

---

## 4. BOQ Line Arithmetic & Indian `2,2,3` Currency Audit (`B01`)

### 4.1 Worked BOQ Verification Matrix (`E-01`–`E-04`, `IND-1`/`IND-2`, `T-01`, `12.3`)

Rule **`B01` / `BOQ` (BOQ line amount)** validates that every priced line satisfies:
$$|\text{quantity} \times \text{rate} - \text{declared\_amount}| \le \text{tolerance}$$
using arbitrary-precision `Decimal` arithmetic (`tolerance = 0.01` for active project `BOQ` rule in `DEMO_RULES`, or `0.50` for fallback `B01` on embedded PDF BOQ tables when no explicit `product` rule is active).

| Item ID & Source | Description / Context | Printed Quantity | Printed Rate (INR) | Declared Amount (INR) | Computed $\text{Qty} \times \text{Rate}$ | Absolute Delta & Tolerance | MARG Outcome & Exact Trace |
|---|---|---|---|---|---|---|---|
| **`E-01`** (`Bill of Quantities.csv`) | Clearing and grubbing earthworks (`m3`) | `1270` | `250` | `317500` | `317500` | `0 <= 0.01` | **Pass** — `1270 × 250 = 317500. Declared 317500. Absolute difference 0, tolerance 0.01.` |
| **`E-02`** (`Bill of Quantities.csv`) | M35 structural concrete superstructure (`m3`) | `130` | `4500` | `570000` | `585000` | `15000 > 0.01` | **Fail (`Major`)** — `130 × 4500 = 585000. Declared 570000. Absolute difference 15000, tolerance 0.01.` |
| **`E-03`** (`Bill of Quantities.csv`) | NP4 RCC Hume drainage pipe 1200mm (`m`) | `700` | `420` | `294000` | `294000` | `0 <= 0.01` | **Pass** — `700 × 420 = 294000. Declared 294000. Absolute difference 0, tolerance 0.01.` |
| **`E-04`** (`04_boq_with_discrepancy.csv`) / **`IND-1`** | Subgrade granular sub-base (Indian `2,2,3` grouping) | `"1,25,000"` | `10` | `"12,50,000"` | `1250000` | `0 <= 0.01` | **Pass** — `125000 × 10 = 1250000. Declared 1250000. Absolute difference 0, tolerance 0.01.` |
| **`IND-2`** (`indian-boq.csv`) | Concrete (Indian `2,2,3` discrepancy test) | `"1,25,000"` | `10` | `"12,00,000"` | `1250000` | `50000 > 0.01` | **Fail (`Major`)** — `125000 × 10 = 1250000. Declared 1200000. Absolute difference 50000, tolerance 0.01.` |
| **`12.3`** (`Crossing BOQ.csv`) | Structural concrete (`m3`, `INR`, rate-only row) | *Omitted* | `8000` | *Omitted* | — | `len(inputs) = 1 != 3` | **Insufficient Evidence** — `Required comparable values are missing, ambiguous or unverified.` |
| **`T-01`** (`boq.csv`) | Duplicate quantity header (`quantity=6`, `qty=5`) | `6` and `5` | `2` | `10` | — | `unique = False` | **Insufficient Evidence** — Preserves all 4 operands `['6', '5', '2', '10']` without guessing |
| **`X`** (`conflict-boq.csv`) | Duplicate identical header (`quantity, quantity`) | `5` and `6` | `2` | `10` | — | `unique = False` | **Insufficient Evidence** — Both `R2C2` and `R2C3` retained in `inputs[]` |

### 4.2 Indian `2,2,3` Digit Grouping & Comma Ambiguity Defense

Indian public works estimates express lakhs and crores using `2,2,3` comma grouping (e.g., `1,25,000` for one lakh twenty-five thousand; `1,25,52,72,710` for ~125.53 crore), whereas international CAD/engineering exports use `3,3` Western grouping (`1,343,318.93`) and some European tools emit a single comma as a decimal separator (`3,50`). Naive `.replace(',', '')` preprocessing is dangerous because it silently turns `3,50` into `350` (a `100×` inflation).

MARG solves this in both `validation.normalize()` and `cost_register.MONEY`:
- **Western Grouping Pattern:** `[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?`
- **Indian `2,2,3` Grouping Pattern:** `[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?`
- **Single-Comma Ambiguity Rejection:** In `normalize()`, `if not (western or indian) or (text.count(',') == 1 and '.' not in text): return None, None`. Consequently:
  - `"1,25,000"` has 2 commas and matches `indian` → normalized to `'125000'`.
  - `"12,345.60"` has 1 comma **and** a decimal point `'.'` and matches `western` → normalized to `'12345.60'`.
  - `"3,50"` has 1 comma and **no** `'.'` → rejected as `(None, None)` (`status='unresolved'`), triggering `insufficient_evidence` rather than a silent `100×` error.

### 4.3 Worked JSON Proof Payload: `E-02` BOQ Arithmetic Discrepancy

In `fixtures/sample-review-r1.json`, the `E-02` BOQ failure produces a complete proof-carrying observation linking all three operands (`quantity`, `rate`, `amount`) to their exact CSV cell locators (`R3C3`, `R3C4`, `R3C5`) and a deterministic SHA-256 fingerprint:

```json
{
  "id": "62cf3641-8f57-4f93-aeba-4febed04b410",
  "check": {
    "key": "BOQ:unspecified:E-02:boq:Bill of Quantities.csv:1",
    "rule": "BOQ",
    "rule_version": 1,
    "title": "BOQ line amount",
    "asset": "unspecified:E-02",
    "category": "boq:Bill of Quantities.csv:1",
    "outcome": "fail",
    "inputs": [
      {
        "id": "a5256781-c9de-4431-8436-f6db8c2af41d",
        "key": "quantity",
        "raw": "130",
        "value": "130",
        "asset": "unspecified:E-02",
        "row": 1,
        "role": "boq",
        "source_name": "Bill of Quantities.csv",
        "locator": "CSV · R3C3",
        "status": "extracted",
        "usable": true
      },
      {
        "id": "7b201184-640a-43dd-80a1-1f024dcd39fd",
        "key": "rate",
        "raw": "4500",
        "value": "4500",
        "asset": "unspecified:E-02",
        "row": 1,
        "role": "boq",
        "source_name": "Bill of Quantities.csv",
        "locator": "CSV · R3C4",
        "status": "extracted",
        "usable": true
      },
      {
        "id": "49fd0065-3297-48c3-9259-c05c862247d4",
        "key": "amount",
        "raw": "570000",
        "value": "570000",
        "asset": "unspecified:E-02",
        "row": 1,
        "role": "boq",
        "source_name": "Bill of Quantities.csv",
        "locator": "CSV · R3C5",
        "status": "extracted",
        "usable": true
      }
    ],
    "trace": "130 × 4500 = 585000. Declared 570000. Absolute difference 15000, tolerance 0.01.",
    "severity": "Major",
    "tolerance": "0.01",
    "revision": 1,
    "fingerprint": "2cea6e505eb52b3d31f1be85d505e574febdf22672eb835c9add0e699e485fa3",
    "changed": true
  },
  "state": "machine_proposed",
  "current": true,
  "version": 1
}
```

![Cost and BOQ Arithmetic Audit View](../../assets/screenshots/06-cost-boq-audit.png)

---

## 5. Embedded Rate-Analysis & Component Subtotal Engine (`B02`, `B03`, `B04`)

In full-scale NHAI DPRs, Volume V is rarely a flat CSV file: it is a multi-hundred-page PDF containing both **Bill of Quantities tables** (grouped by roadworks/structures chapters) and **Detailed Rate Analysis schedules** appearing dozens or hundreds of pages later. Each Rate Analysis block lists the item header, unit, specification reference, final analysed unit rate, and a breakdown table of constituent resources (Materials, Labour, Machinery/Plant, Overheads) culminating in a `Direct cost (Rs) :` footer.

MARG's `backend/marg/cost_register.py` and `validation.py:embedded_cost_checks()` automate end-to-end reconciliation across three coupled rule families: **`B02`**, **`B03`**, and **`B04`**.

### 5.1 Worked Benchmark Deep Dive: `RW-502` (`-361 INR/cum`) in NH999 (1,614 Pages)

During native structure extraction of `test/Synthetic_DPR_NH999_Master.pdf` (`1,614` pages, `68` batches × `24` pages, `95.2 s` without OCR / `173.446 s` with Poppler residual scanning):
1. **Master Page 955 (`boq` band):** `cost_records()` recognizes the column-banded BOQ table (`Row`, `Item`, `Description`, `Ref`, `Unit`, `Quantity`, `Rate (Rs)`, `Amount (Rs)`), extracting BOQ line **`R0012`**, item **`RW-502`**, unit **`cum`**, printed BOQ rate **`8,659`** INR/cum. Note that the BOQ table on page 955 omits a separate `Specification` column.
2. **Master Page 1147 (`rate_analysis` block):** `cost_records()` parses the single-line header `Rate analysis RW-502`, `Item : ...`, `Unit : cum`, and `Rate per unit (Rs) : 9020` (192 pages downstream from the BOQ line).
3. **Cross-Page Semantic Join (`B02`):** `embedded_cost_checks()` joins `billed` row `(source, row)` with `analyses[source, asset]` by verifying **1-to-1 usability and normalized string equality** on `generic.description` and `generic.pay_unit` (plus `generic.specification` if present on the BOQ row, and `generic.document_revision` if present on either record).
4. **Result & Appraisal Advisory:** Comparing `8659` (BOQ) against `9020` (Rate Analysis) at `0.01 INR` tolerance yields:
   - **Outcome:** `fail` (`Major`)
   - **Signed Trace:** `Printed BOQ minus analysed rate: -361 INR/cum. Tolerance 0.01 INR/cum. Matched on printed description and unit. Verify specification against the BOQ before appraisal.`
   - **Provenance Inputs:** Exact references to `Page 955` and `Page 1147` (verified in `test_nh999_native_curve_and_rate_excerpt`, where pages `(74, 955, 1147, 1203)` become excerpt pages `2` and `3` and yield `-361` in `check['trace']`).

Crucially, MARG distinguishes **true rate discrepancies** from **unit or specification mismatches** (`test_embedded_cost_join`):
- BOQ `rate=10, unit='each', spec='S1'` vs. Analysis `rate=10, unit='each', spec='S1'` → **`pass`**.
- BOQ `rate=10, unit='each', spec='S1'` vs. Analysis `rate=12, unit='each', spec='S1'` → **`fail`** (`-2 INR/each`).
- BOQ `unit='each'` vs. Analysis `unit='kg'` → **`insufficient_evidence`** (never compares per-piece against per-kilogram rates).
- BOQ `spec='S1'` vs. Analysis `spec='S2'` → **`insufficient_evidence`** (never compares distinct MoRTH specification grades).

### 5.2 Exact Display-Precision Rounding Bounds (`dq`, `dr`, `da`) in `B03` & `B04`

Printed rate-analysis tables routinely display component quantities, basic rates, and amounts rounded to 2 or 3 decimal places (for example, `0.34 × 1,245.50 = 423.47`, where unrounded underlying spreadsheet quantities like `0.344 × 1,245.504 = 428.45` or `0.336 × 1,245.50 = 418.49` can legitimately differ from the product of the printed rounded numbers by several rupees). Using a naive fixed `0.01` tolerance on `B03` and `B04` causes massive false alarms on clean DPRs.

MARG derives the **exact worst-case interval arithmetic rounding bound** directly from each printed `Decimal` operand's exponent (`validation.py` lines 331–348):

Let a printed decimal number $v$ have base-10 exponent $e = v.\text{as\_tuple}().\text{exponent}$ (for example, `2.00` has $e = -2$, `10` has $e = 0$). The maximum rounding error of displaying the true unrounded value $v^*$ as $v$ is:
$$\delta_v = \frac{10^{e}}{2} = \texttt{Decimal(1).scaleb(v.as\_tuple().exponent) / 2}$$

For **`B03` (Printed rate component extension)**:
Let $q \in [q_{\text{obs}} - dq,\, q_{\text{obs}} + dq]$, $r \in [r_{\text{obs}} - dr,\, r_{\text{obs}} + dr]$, and $a \in [a_{\text{obs}} - da,\, a_{\text{obs}} + da]$. Expanding $|(q_{\text{obs}} \pm dq)(r_{\text{obs}} \pm dr) - (a_{\text{obs}} \pm da)|$:
$$\text{tolerance}_{B03} = |r| \cdot dq + |q| \cdot dr + dq \cdot dr + da$$

**Worked Numerical Example (`test_analysis_components`):**
- Resource row: `['Resource (hr)', 'Labour', '2.00', '3.00', '6.00']`
- Exponents: $e_q = -2, e_r = -2, e_a = -2 \implies dq = 0.005, \; dr = 0.005, \; da = 0.005$.
- Exact bound:
  $$\text{tolerance}_{B03} = |3.00|(0.005) + |2.00|(0.005) + (0.005)(0.005) + 0.005 = 0.015 + 0.010 + 0.000025 + 0.005 = 0.030025\text{ INR}$$
- Printed `6.00` has $|2.00 \times 3.00 - 6.00| = 0 \le 0.030025 \implies$ **`pass`**.
- Printed `8.00` has $|2.00 \times 3.00 - 8.00| = 2.00 > 0.030025 \implies$ **`fail`**.

For **`B04` (Printed direct cost subtotal)**:
MARG verifies that `len(amounts)` matches the `component_count` captured between the component table header and `Direct cost (Rs) :` footer, and that all component rows on the page parsed cleanly (`complete = True`). When verified, it computes:
$$\text{tolerance}_{B04} = \sum_{i=1}^{n} da_i + d_{\text{footer}}$$
and checks $|\sum a_i - \text{direct\_cost}| \le \text{tolerance}_{B04}$. If any line inside the component table failed 5-column alignment (such as `'Unmapped resource'` in `test_analysis_components`), `component_count` is withheld, so `B03` still evaluates the parsed rows while `B04` safely abstains with `insufficient_evidence`.

### 5.3 Full-Scale NH-48E BOQ & Completeness Defects (`Sample_DPR_NH48E_Master.pdf`)

In the 1,608-page, 7-volume NH-48E evaluation corpus (`expected_nh48e_summary.json`), **40 out of 103 seeded defects** belong directly to Completeness (`13` defects, `D059`–`D071`) and BOQ / Cost Estimate consistency (`27` defects, `D073`–`D099`), illustrating the exact operational scope MARG targets:

| Category | NH-48E Defect IDs | Representative Ground-Truth Defects & Financial Magnitude |
|---|---|---|
| **Missing Schedules, Logs & Drawings (`Completeness`)** | `D059`–`D065`, `D071` | Borehole logs missing for `MNB-06` & `ROB-02` (Vol IV p. 629); `MNB-10` GAD missing (Vol VI p. 1187); `MNB-04` hydrology missing; **`LVUP-02` & `PUP-03` present in Schedule B and drawings but completely omitted from BOQ** (`D063` Critical, `D064` Major); `CV-088` omitted from Table 9.1; village `Pipalpur (V-37)` land plan missing |
| **Survey, Material & Clearance Gaps (`Completeness`)** | `D066`–`D070` | Subgrade sample `SS-055` (`147+250`) missing; `TC-04` 7-day traffic count missing Day 7; **Utility shifting marked `"To be furnished"` in Abstract of Cost despite `720` utilities priced in Vol VII (`D068`)**; Forest/env clearance `"TBD"` (`D069`); Material source `BA-17` blank (`D070`) |
| **Duplicate BOQ Pay Lines (`B09`)** | `D073`–`D075` | `RW-302` (`5,400.00 cum`, **₹2,22,80,400 double-counted**), `ST-704` (`VUP-02`, **₹78,46,956 double-counted**), `ST-703` (`CV-050`, **₹37,37,021 double-counted**) |
| **Unit & Rate Mismatches (`B02`)** | `D076`–`D080` | Unit mismatch `cum` vs `sqm` (`RW-303`, `ST-713`); Rate mismatch `RW-401` (`₹2,055` vs `₹1,939`), `ST-705` (`₹10,060` vs `₹10,590`), `RW-502` (`₹9,067` vs `₹9,445`) |
| **Take-Off vs. BOQ Quantity Drift (`B08`)** | `D081`–`D083` | `RW-202` (`1,343,318.93` vs `1,199,391.90 cum`), `RW-402` (`314,280.00` vs `291,000.00 cum`), `RW-503` (`34,279.80` vs `36,860.00 cum`) |
| **Line Arithmetic & Roll-Up Errors (`B01`, `B05`–`B07`)** | `D084`–`D099` | 8 BOQ row product errors (`R0011/RW-501`, `R0249/ST-706`, `R0530/ST-716`, `R0747/ST-704`, `R0823/ST-712`, `R0911/ST-715`, `R1006/ST-714`, `R1085/ST-719`); Chapter subtotal errors in `CH-3` (`+₹4,63,250`), `CH-6` (`-₹12,87,400`), `CH-8` (`+₹49,21,000`); Abstract of Cost civil total mismatch (`₹8,22,56,00,906` vs `₹8,22,32,30,906`); Contingency `3%` label computed at `2%`; Escalation computed for `6` vs `12` months; Main Report TPC mismatch |

### 5.4 Rule Catalogue Mapping Across `B01`–`B10`, `C01`–`C06`, and `A01`–`A04`

MARG's `docs/engineering-rule-catalogue.csv` specifies **20 rule families** devoted specifically to Cost (`B01`–`B10`), Completeness (`C01`–`C06`), and Documentation Advisory (`A01`–`A04`). Rather than over-claiming deterministic automation where domain context (such as lump-sum bundling or waiver letters) is legally required, MARG explicitly separates **fully automated numeric/structural checks** from **evidence-indexed officer appraisal workflows**:

| Rule Family | Catalogue Scope | MARG Implementation Status & Audit Mechanism |
|---|---|---|
| **`B01`–`B04`** | Priced line product, BOQ vs. rate analysis, resource component extension, direct cost subtotal | **Automated in `validation.py` & `cost_register.py`**: exact `Decimal` product/sum checks with `dq`/`dr`/`da` display rounding bounds and unit/spec/rev join guards |
| **`B05`–`B07`** | Overhead & profit percentages, chapter subtotals, estimate roll-up | **Targetable via custom rules + NH-48E Ground Truth**: `D092`–`D099` benchmark chapter roll-up, contingency %, escalation period, and Main Report TPC parity |
| **`B08`–`B10`** | Take-off vs. BOQ quantity, duplicate pay lines, unpriced scope | **`B08`/`B10` enforced in `crossings.py`** (`quantities()` + `missing[]` BOQ checks for approved crossings); `D073`–`D075` & `D081`–`D083` benchmark duplicate lines and take-off deltas |
| **`C01`–`C06`** | Deliverables manifest (`COVERAGE`), survey coverage, referenced attachments, asset docs, env/utility clearances, required schema fields | **`C01` (`COVERAGE`) & `C06` (`normalize`/`numeric_check`) automated**; `C04`/`C05` supported via 10-slot crossing links (`omission`/`exclusion`) and `marg_clause_index` retrieval |
| **`A01`–`A04`** | Revision/issue metadata, broken sheet/annexure references, draft placeholders (`TBD`), missing endorsements | **`A01` revision metadata automated** (`printed_revision` in `curve_register.py`, `document_revision` in `cost_register.py`, `supersedes` lineage); `D072`, `D100`–`D103` benchmark unsigned approval blocks, superseded IRC editions (`IRC:37-2012`, `IRC:SP:84-2009`), and date anomalies |

---

## 6. Spreadsheet Security & Excel `<f>` Formula Quarantine (`workbook.py`)

Excel workbooks (`.xlsx`, `.xlsm`) are ubiquitous in NHAI BOQ and cost-estimate submissions—and notoriously hazardous as audit inputs. Workbooks may contain:
1. **Stale cached `<v>` values behind `<f>` formulas** (created when an estimator edits inputs with manual recalculation enabled or exports without recalculating);
2. **Hidden sheets** (`state="hidden"` or `"veryHidden"`) housing unapproved rate adjustments or alternative quantities;
3. **Merged header hierarchies and merged data cells** (`<mergeCell ref="A1:C1"/>`) where blind forward-filling invents duplicate values;
4. **Embedded objects** (`xl/charts/`, `xl/embeddings/`, `xl/media/`, `xl/drawings/`) containing unparsed cost tables or macros;
5. **XML External Entity (XXE) injections, external workbook links (`TargetMode="External"`), and ZIP bombs**.

### 6.1 Quarantine Guarantees in `workbook.py` & `extraction.py`

- **Formula Quarantine (`source_facts` + `sheet_rows`):** `workbook.sheet_rows()` reads both `<v>` (or `inlineStr`/`sharedStrings.xml`) and `<f>` from every `<c>` XML node without executing workbook formulas or loading external relationships (`TargetMode != 'External'`). In `validation.source_facts()`, any cell with `block.get('formula')` is marked `usable=False, status='unresolved'`, and any row whose `asset_id` or `chainage_system` is formula-derived receives `identity=None`. Verified in `test_workbook_preserves_cells_and_merged_ranges`: `<c r="D2"><f>2*3</f><v>6</v></c>` preserves `raw='6'` and `formula='2*3'` for inspection while enforcing `status='unresolved'` so no downstream `B01` check ever passes on unverified formula output.
- **Hidden Sheet & Merged Cell Preservation:** Hidden sheets are parsed rather than silently dropped, emitting diagnostic `'Hidden sheet: {title}'`. Merged ranges emit `field='merged range'` evidence blocks (`Quantities · A1:C1`) and diagnostic `'merged ranges retained without filling unmapped cells.'` Two-row merged headers (`is_subheader`) combine parent and child headers cleanly only when child labels contain known `ALIAS` keys and zero digits.
- **Archive & Injection Hardening:** `safe_zip()` enforces `MAX_BYTES = 24 MiB` by streaming actual decompressed byte counts (blocking spoofed ZIP file-size headers as tested in `test_indian_number_formatting_and_security_edge_cases`), `ARCHIVE_LIMIT = 100` files, `depth < 2`, no absolute/`..`/symlink/encrypted entries, and `defusedxml.ElementTree.fromstring` XML parsing. CSV exports neutralize spreadsheet formula injection (`=`, `+`, `-`, `@`) via `csv_safe()` prefixing `'`.

![Data Explorer Inspecting Normalized Facts and Formula Quarantine](../../assets/screenshots/13-data-explorer.png)

---

## 7. Source Lineage Root Mapping & Revision Recheck Traces

When a consultant submits a revised BOQ (`v2` replacing `v1`) to correct an arithmetic error like `E-02` (`₹15,000` mismatch) or reorders line items by inserting new rows, a naive row-index check key (`BOQ:source_id:row_0`) breaks audit continuity: the old observation on row 0 becomes orphaned (`not_checked`), while row 1 generates a brand-new duplicate observation even though it refers to the exact same logical BOQ item.

### 7.1 `source_lineages()` & `boq_key()` Identity Algebra

In `backend/marg/validation.py` (lines 183–192), MARG resolves every source ID across replacement chains back to its **original upload root**:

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

- **Unique Items (`asset and count == 1`):** Keyed by `[rule, "boq", lineage_root_id, asset_id]`. When `corrected` supersedes `incorrect` (`test_boq_file_lineage_reordering_and_resolution`) and moves item `I,5,2,10` from `row=0` to `row=1` (below newly inserted `J,1,1,1`), `boq_key()` produces the **exact same logical check key**.
- **Duplicate / Unidentified Items (`count > 1` or `asset is None`):** Falls back to `[rule, "boq", source_id, row]` so duplicate BOQ lines never collide on the same check key.

### 7.2 Worked Revision Recheck Trace (`test_boq_file_lineage_reordering_and_resolution`)

| Revision | Event / Upload | Active BOQ Rows | Check Key & Outcome for `unspecified:I` | Observation State & `can_resolve` | Historical Snapshot (`GET /revisions/{n}`) |
|---|---|---|---|---|---|
| **r1–r2** | Upload `incorrect` (`I,5,2,12`) + clean file (`I,5,2,10`); approve `BOQ` rule | 2 rows (`failed=1`, `passed=1`) | `["BOQ","boq","<incorrect_id>","unspecified:I"]` → `fail` (`10 vs 12`) | `machine_proposed`, `current=True` | `r2` snapshot preserves `fail` check (`10 vs 12`) |
| **r3** | Upload `corrected` (`J,1,1,1\nI,5,2,10`) with `supersedes=incorrect` | 3 rows (`row=1` for `I` in `corrected`) | **Same key** → `pass` (`row=1`, `5×2=10`) | `current=False`, `revalidation='pass'`, **`can_resolve=True`** | `GET /revisions/2` still returns exact `r2` check list; `r3` records `J` + `I` pass |
| **r4** | `POST /validation-runs` (no changes) | 3 rows (cached) | All checks have `changed=False`; `facts_and_assets` skipped | Unchanged (`can_resolve=True`) | Reuses `result_set` pointer with `changed_checks=0` |
| **r5** | Upload regression (`I,5,2,14`) with `supersedes=corrected` | 2 rows | **Same key** → `fail` (`10 vs 14`) | New observation created (`total=2`); old observation `can_resolve=False` (attempting `resolved` returns `409`) | Original `incorrect` block IDs remain accessible on historical finding detail |

Furthermore, `migrate_observation_keys(project)` (`validation.py` lines 442–454) upgrades legacy pre-v7 check keys (`BOQ:asset:category`) to lineage-aware `boq_key` identifiers seamlessly during revision upgrades while retaining officer `confirmed` decisions (`test_legacy_full_snapshot_with_reviewed_boq_survives_upgrade`).

![Revision History & Changed Checks Lineage](../../assets/screenshots/10-revisions-lineage.png)

---

## 8. Empirical Benchmarks & Completeness Failure-Mode Matrix

### 8.1 Verified Performance & Extraction Benchmarks

| Corpus / Benchmark | Document Scale | Elapsed Time & Peak Memory | Output & Discrepancy Metrics |
|---|---|---|---|
| **`Synthetic_DPR_NH999_Master.pdf` (Full Extract + Poppler Residuals)** | `1,614` pages (`4,183,151` B) | Extract: **`173.446 s`** (`0.107 s/page`); Validate: **`0.987 s`**; Peak heap: **`80.94 MiB`** (`tracemalloc`) | `68` batches × `24` pages, `27,874` blocks/facts, `3,305` records, `90` assets, `2,897` checks, `16` observations |
| **`Synthetic_DPR_NH999_Master.pdf` (Native Structure, `OCR=0`)** | `1,614` pages | **`95.2 s`** (`0.059 s/page`) | `1,691` structured records, `32,370` flagged regions, `3,228` review items; `RW-502` caught (`8,659` vs `9,020` = `-361 INR/cum` across pp. `955` vs `1147`) |
| **`Sample_DPR_NH48E_Master.pdf` (7-Volume DPR)** | `1,608` pages (`0` sparse `<120`-char pages) | Deterministic generator (`seed=20261206`) | **103 seeded defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory; `0` unmatched locations), including `13` Completeness & `27` BOQ/Cost defects |
| **Backend Automated Test Suite (`pytest`)** | `47` tests (`39` workflow + `8` provider) | **`45.80 s`** | **47 / 47 passed** (including `B01`–`B04`, `RW-502`, Indian `2,2,3` grouping, `<f>` formula quarantine, ZIP bomb, lineage reordering, legacy snapshot upgrade) |
| **Live Shared Supabase Infrastructure (`test_shared_live.py`)** | `7` RLS-protected tables + Storage + Worker | All checks passed | `PostGIS 3.3.7`, `pgvector 0.8.2`, `audit_append_only` trigger, `marg-private` (`24 MiB`), `marg_events` Realtime, expired-lease worker reclaim, `DuckDB 1.4.3` analytics |

### 8.2 Comprehensive Completeness & Consistency Failure-Mode Matrix

| # | Failure Mode | DPR Manifestation | MARG Guard / Detection | Deterministic Outcome |
|---|---|---|---|---|
| **FM-C01** | **Missing Required Volume** | Project manifest requires `drawing` or `boq`, but no active `parsed` source exists | `role not in source_roles` in `evaluate()` | `COVERAGE` emits `insufficient_evidence` (`Advisory`) |
| **FM-C02** | **Partial / Scanned Volume Masquerading as Parsed** | Required `boq` is an unreviewed scan (`status='partial'`) | `if source['status'] == 'parsed'` filter in `evaluate()` | Does **not** satisfy `COVERAGE`; flags unresolved regions |
| **FM-C03** | **BOQ Product Mismatch (`B01`)** | `130 × 4500 = 585000` vs declared `570000` (`E-02`); `1,25,000 × 10 = 12,00,000` (`IND-2`) | `abs(qty * rate - declared) > tolerance` in `numeric_check()` | `fail` (`Major`) with exact delta trace |
| **FM-C04** | **Rate-Only / Incomplete BOQ Row** | `Crossing BOQ.csv` item `12.3` provides `rate=8000` without `qty`/`amount` | `len(inputs) == 1 != 3` | `insufficient_evidence`; counted in `boq_coverage['insufficient']` |
| **FM-C05** | **Duplicate Column Header (`qty` & `quantity`)** | `T-01` or `conflict-boq.csv` has two quantity columns (`6` and `5`) | `unique=False` (`all(len(candidates)==1)` is `False`) | `insufficient_evidence`; preserves all operands for review |
| **FM-C06** | **Ambiguous Comma Decimal (`'3,50'`)** | Single comma without decimal point | `text.count(',') == 1 and '.' not in text` in `normalize()` | `(None, None)` → `status='unresolved'`, `insufficient_evidence` |
| **FM-C07** | **BOQ vs. Rate Analysis Drift (`B02`)** | `RW-502` BOQ `8,659` (p. 955) vs Analysis `9,020` (p. 1147) | Joined on `item_id`, `description`, `pay_unit` (`rate - analysis_rate`) | `fail` (`-361 INR/cum`, tol `0.01`) + spec verification warning |
| **FM-C08** | **Incompatible Unit or Spec in Rate Join** | BOQ `each`/`S1` vs Analysis `kg`/`S1` or `each`/`S2` | Equality check on normalized `pay_unit` & `specification` | `insufficient_evidence` (prevents apples-to-oranges comparison) |
| **FM-C09** | **Printed Rounding False Positive (`B03`/`B04`)** | Component quantities/rates rounded to 2 decimals | Exponent interval bound `|r|*dq + |q|*dr + dq*dr + da` | `pass` within exact rounding allowance; `fail` beyond bound |
| **FM-C10** | **Partial Component Table (`B04`)** | `'Unmapped resource'` inside rate-component breakdown | `complete = False` suppresses `component_count` | `B03` evaluates valid rows; `B04` emits `insufficient_evidence` |
| **FM-C11** | **Stale Excel `<v>` Formula Cache** | `.xlsx` cell `<c><f>2*3</f><v>6</v></c>` | `block.get('formula')` sets `usable=False, status='unresolved'` | Quarantined; downstream checks abstain |
| **FM-C12** | **OOXML Zip Bomb / Path Traversal** | Spoofed ZIP size header or `../invalid.csv` entry | `safe_zip()` streaming byte counter & path check | Archive marked `quarantined`; children cleared |
| **FM-C13** | **CSV Formula Injection on Export** | Cell starts with `=CMD()` | `csv_safe()` prepends `'` on `=`, `+`, `-`, `@` | Safe CSV export (`'=CMD()`) |
| **FM-C14** | **Premature Resolution After Regression** | `corrected` fixed `I`, then `r5` broke `I` again (`14`) | `passing_recheck()` checks active revision outcome | `can_resolve=False`; `POST /decisions` returns `409 Conflict` |

### 8.3 Large-Scale Batch Checkpointing, DuckDB Analytics & Export Integrity

Auditing complete 1,600+ page DPRs poses severe operational constraints on standard web servers: keeping full page renders and thousands of text blocks inside a single transactional JSON row bloats database state and exhausts worker memory. MARG solves this through three complementary scalability controls:
1. **Out-of-Band Compressed Batch Storage (`page_batches.py`):** When a PDF exceeds `120` pages, `extract_batches()` partitions the document into 24-page checkpoints (`68` batches on the 1,614-page NH999 master PDF), stores gzip-compressed evidence packets (`{identity}/extraction/{sha256}.gz`) in object storage, exposes lazy per-batch retrieval via `GET /api/v1/projects/{id}/sources/{sid}/batches/{first}`, and consolidates dense unassigned visual regions into bounded page summaries—keeping peak Python `tracemalloc` heap at **`80.94 MiB`**.
2. **In-Memory DuckDB Analytics (`GET /api/v1/projects/{id}/analytics`):** For rapid portfolio roll-ups across thousands of checks (`2,897` checks on NH999), `api.py:analytics()` aggregates outcome distributions (`pass`, `fail`, `insufficient_evidence`) using `DuckDB 1.4.3` (`SELECT outcome, count(*) FROM results GROUP BY outcome ORDER BY outcome`) with an automatic pure-Python fallback if DuckDB is omitted in minimal containers.
3. **Auditable Fact & Review Exports (`GET /api/v1/projects/{id}/exports/{kind}`):** Supports UTF-8-BOM-encoded `facts-r{n}.csv` (with `csv_safe()` neutralizing spreadsheet formula payloads) and `review-r{n}.json` (including active filters, `public_source` manifests, `observations`, and `checks`) for statutory NHAI scrutiny committee submissions.

### 8.4 Quantified Financial Exposure Across Evaluated DPR Findings

Aggregating the verified commercial findings across the NHAI evaluator smoke-test package (`04_boq_with_discrepancy.csv`), the `Synthetic_DPR_NH999_Master.pdf` excerpt (`RW-502`), and the `Sample_DPR_NH48E_Master.pdf` ground-truth benchmark illustrates the direct fiscal protection delivered by MARG's automated completeness and cost-consistency rules:

| Corpus & Finding | Rule Family | Printed / Declared Value | Audited / Computed Value | Quantified Discrepancy / Risk |
|---|---|---|---|---|
| **Evaluator Kit `E-02`** (`M35 structural concrete`) | `BOQ` (`B01`) | `₹5,70,000` (`130 × 4,500`) | `₹5,85,000` | **`-₹15,000`** under-statement in BOQ line extension |
| **Evaluator Kit `IND-2`** (`indian-boq.csv`) | `BOQ` (`B01`) | `₹12,00,000` (`1,25,000 × 10`) | `₹12,50,000` | **`-₹50,000`** line arithmetic error masked by `2,2,3` grouping |
| **NH999 `RW-502`** (`p. 955` vs `p. 1147`) | `B02` | `₹8,659 / cum` (BOQ) | `₹9,020 / cum` (Rate Analysis) | **`-361 INR/cum`** unit-rate divergence across 192 pages |
| **NH-48E `D073`–`D075`** (`RW-302`, `ST-704`, `ST-703`) | `B09` (Duplicates) | Double-counted lines in Vol V | Single physical scope | **`₹3,38,64,377`** (`~₹3.39 Cr`) direct duplicate inflation |
| **NH-48E `D092`–`D094`** (`CH-3`, `CH-6`, `CH-8`) | `B06` (Subtotals) | Printed chapter totals | Sum of chapter BOQ lines | **`+₹4,63,250`**, **`-₹12,87,400`**, **`+₹49,21,000`** roll-up errors |
| **NH-48E `D095`** (`Abstract of Cost`) | `B07` (Roll-Up) | `₹8,22,56,00,906` | `₹8,22,32,30,906` | **`₹23,70,000`** (`₹23.70 Lakh`) abstract-level drift |
| **NH-48E `D063`–`D064` & `D068`** | `B10` / `C01` | `LVUP-02`, `PUP-03`, & Utility Shifting omitted / `"TBD"` | Present in Schedule B & Vol VII (`720` utilities) | Unpriced structures and omitted utility-shifting budget |

---

## 9. Governance Impact & Conclusion

By uniting **package-level `COVERAGE`**, **row-level `boq_coverage`**, **Indian-locale `Decimal` BOQ arithmetic (`B01`)**, **multi-page embedded rate-analysis reconciliation (`B02`–`B04` with exact `dq`/`dr`/`da` rounding bounds)**, **Excel `<f>` formula quarantine**, and **lineage-rooted revision tracking**, MARG eliminates the blind spots that allow missing documents, silent arithmetic errors, and unbacked unit rates to pass NHAI DPR appraisal. Every finding is reproducible, anchored to exact PDF bounding boxes or spreadsheet cells, protected by optimistic concurrency and append-only audit logs, and ready for both standalone appraisal desks and multi-tenant NHAI cloud deployments.
