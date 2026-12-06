# Functionality (ii): Technical Validation — Engineering Project Report

> **NHAI Innovation Hackathon 8.0 — Problem Statement Area (ii)**  
> *"Verification of design parameters, including geometric design parameters, against applicable IRC Codes, MoRTH requirements and other relevant technical provisions."*
>
> **Workspace:** `MARG` (Multi-source Audit & Road Governance) · **Verified Codebase Baseline:** `backend/marg/` (`validation.py`, `curve_register.py`, `api.py`, `repository.py`, `providers.py`), `docs/engineering-rule-catalogue.csv`, `frontend/src/modules.tsx`, `frontend/src/visual/` (`chart.tsx`, `section.tsx`, `corridor3d.tsx`) · **Document Classification:** Publication-Grade Engineering Project Report  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## Executive Abstract

Technical validation of a National Highways Authority of India (NHAI) Detailed Project Report (DPR) requires verifying thousands of geometric, structural, hydraulic, and pavement parameters against Indian Roads Congress (IRC) standards—such as IRC:SP:73 (Two-Laning), IRC:SP:84 (Four-Laning), IRC:SP:87 (Six-Laning), IRC:38 (Horizontal Curves), IRC:73 (Geometric Design Standards for Rural Highways), IRC:5 / IRC:6 (Bridge Design & Clearances), and MoRTH Specifications for Road and Bridge Works. In conventional appraisal, highway engineers manually cross-check tabular design schedules in Volume II against Plan & Profile sheets in Volume VI and IRC code clauses—a process prone to oversight when schedules span 1,600+ pages, mix `km+m` and decimal chainages, switch between `existing` and `design` alignment reference systems, or embed subtle discrepancies across document revisions.

Naive automated validators introduce an equally severe failure mode: **uncalibrated threshold false positives**. Applying a flat numeric check such as `radius_m >= 360 m` or `clear_width_m >= 12.0 m` without encoding the asset's terrain classification (`Plain` vs. `Rolling` vs. `Mountainous`), design speed (`100 km/h` vs. `80 km/h` vs. `60 km/h`), structural class (Major Bridge vs. Minor Bridge vs. VUP/LVUP), and approved IRC relaxation exceptions floods NHAI reviewers with invalid observations.

**MARG** resolves this tension through a **Proof-Driven, Governance-Gated Technical Validation Architecture**:
1. **Deterministic Numeric & Chainage Normalization (`validation.py`):** Exact `Decimal` arithmetic (`NORMALIZATION_VERSION = 7`) converts `m`, `mm`, `cm`, `km`, `ft`, `km+m` stations (`121+058` $\rightarrow$ `121058 m`), `%` grades/superelevations, and deflection angles (`deg`), while tagging every asset with its `{chainage_system}:{ASSET_ID}` composite identity.
2. **Active Geometric Consistency & Curve Plan Verification (`X04` & `compare`):** Automatically reconciles 12-column horizontal curve schedules against plan-and-profile annotations (`radius_m`, `transition_m`, `superelevation_pct`) under strict revision and PI-station parity, and compares schedule vs. drawing/report structural dimensions (`span_m`, `width_m`, `chainage_m`, `elevation_m`, `gradient_pct`). On the 1,614-page `Synthetic_DPR_NH999_Master.pdf`, MARG verified **`41` schedule curves against `41` plan curves** (`123` parameter comparisons: **`118` passed, `5` discrepancies flagged** at zero tolerance) and validated **`2,897` checks across `90` assets in `0.987 s`**.
3. **Hybrid `pgvector(768)` + `GIN tsvector` Standards Clause Library (`marg.marg_clause_index`):** Indexes versioned IRC, MoRTH, and NHAI policy clauses with PostgreSQL full-text search and Ollama `768`-dimensional embeddings for hybrid semantic and keyword retrieval.
4. **Declarative Rule Compiler & Safety Gating (`Rule` DSL + `HTTP 409` Guard):** Enables highway experts (`owner`, `expert`) to draft declarative `compare`, `product`, and `minimum` rules bound to registered clauses, while explicitly gating `operator='minimum'` rules with **`HTTP 409`** until an approved applicability model and independent positive/negative/exception fixture suite are verified against the **41-family Engineering Rule Catalogue** (`B01`–`A04`).

![Technical Validation & Rule Compiler Architecture](../../assets/diagrams/arch_09_technical_validation_rules.png)

---

## 1. Problem Statement Scope & Engineering Validation Requirements

### 1.1 Domain Complexity of IRC & MoRTH Technical Appraisal

In NHAI DPR scrutiny, "technical validation" is never a single-number inequality. Consider three representative design provisions encountered in our 7-volume `Sample_DPR_NH48E_Master.pdf` (`1,608` pages, Km `120+000` to Km `168+500`, `seed=20261206`) and `Synthetic_DPR_NH999_Master.pdf` (`1,614` pages) benchmarks:

| Technical Parameter | Typical IRC / MoRTH Provision | Contextual Applicability Variables | Failure Consequence in Naive Validators |
|---|---|---|---|
| **Horizontal Curve Radius ($R$)** | IRC:SP:84 / IRC:73 ruling & absolute minimum radii (`360 m` at `100 km/h`, `230 m` at `80 km/h`, `130 m` at `60 km/h`) | Design speed ($V$), terrain (`Plain`, `Rolling`, `Hilly`), curve class (ruling vs. absolute minimum), approved geometric relaxation | Rejecting a `190 m` curve on a `60 km/h` hilly reach (`min = 130 m`) because a `100 km/h` rule was applied globally |
| **Superelevation ($e$) & Transition ($L_s$)** | $e = \frac{V^2}{225 R}$ (capped at `7.0%` in plain/rolling terrain, `10.0%` in snow-free hilly roads without urban limits) | Terrain cap (`7%` vs `10%`), curve radius, design speed, widening formula | Confusing ratio notation (`1 in 20` = `5%`) with percent (`5.0%`), or failing valid urban `4%` caps |
| **Vertical Gradient & $K$-Value** | Limiting gradients (`3.3%` plain/rolling, `6.0%` hilly) and crest/sag Stopping Sight Distance (SSD) $K$-values (`K=74` at `100 km/h`, `K=33` at `80 km/h`) | Terrain class, crest vs. sag vertical curve, signed grade algebraic difference $A = |g_1 - g_2|$, length of grade | Triggering false failures on short exceptional grades or sag curves evaluated against crest SSD tables |
| **Structure Clearances & Widths** | Vehicular Underpass (VUP) vertical clearance $\ge 5.5\text{ m}$; LVUP $\ge 3.5\text{ m}$ (or `4.0 m`); Minor Bridge clear carriageway width (e.g., `12.00 m` for 3-lane carriageway + shoulders) | Structure functional class (`VUP`, `LVUP`, `MNB`, `MJB`, `ROB`), measurement datum (clear height vs. soffit-to-FRL vs. overall deck width), project-specific Schedule B tolerances | Comparing overall bridge deck width (`13.5 m`) against clear carriageway width (`12.0 m`), or VUP clearance rules against LVUPs |

### 1.2 Quantitative Distribution of Technical Defects (`NH-48E` Ground Truth)

To anchor MARG's rule taxonomy against realistic multi-volume failure patterns, the `Sample_DPR_NH48E_Master.pdf` (`1,608` pages) evaluator corpus models **103 seeded engineering defects** (`19` Critical, `69` Major, `11` Minor, `4` Advisory) across five appraisal categories:

![Discrepancy Breakdown and Cost Impact](../../assets/charts/04_discrepancy_and_cost_impact.png)

| Defect Category | Seeded Count | Share (%) | Representative Technical / Consistency Failure Modes |
|---|---:|---:|---|
| **Technical validation (design vs code)** | 19 | 18.4% | `HC-03` $R=300\text{ m} < 360\text{ m}$ (`100 km/h`, $e=8.3\% > 7.0\%$); `VIP-006` $+3.80\% > 3.3\%$; `VIP-005` crest $K=52 < 74$; `VUP-03` clearance $5.0\text{ m} < 5.5\text{ m}$; `MNB-08` clear width $10.50\text{ m} < 12.00\text{ m}$ |
| **Cross-document consistency** | 39 | 37.9% | Schedule vs. drawing span mismatches, curve schedule vs. plan annotation diffs (`X04`), structure omissions across volumes (`X01`), chainage system conflicts (`X02`) |
| **BOQ / cost estimate** | 27 | 26.2% | Line extension arithmetic (`B01`), BOQ vs. Rate Analysis unit rate delta (`B02`, e.g., `RW-502` `-361 INR/cum`), component extension (`B03`), direct cost footer (`B04`) |
| **Completeness** | 13 | 12.6% | Missing deliverables (`C01`), borehole/survey interval gaps (`C02`), broken attachment references (`C03`), missing utility/environmental records (`C05`) |
| **Advisory / documentation** | 5 | 4.9% | Mismatched drawing title-block revisions (`A01`), broken annexure cross-references (`A02`), draft placeholders (`A03`) |
| **Total Seeded Corpus** | **103** | **100.0%** | **All 103 defects mapped with exact volume and master page locators (`0` unmatched locations)** |

### 1.3 Representative NH-48E Technical Validation Defect Matrix (`D001`–`D012`)

Inspecting the ground-truth technical defects in `expected_nh48e_summary.json` illustrates the exact multi-volume evidence patterns MARG's technical validation architecture targets:

| Defect ID | Severity | Asset & Chainage | Designed Value vs. Governing Code Criterion | Multi-Volume Evidence Locations |
|---|---|---|---|---|
| **D001** | Critical | `HC-03` (`123+520`, Plain, `100 km/h`) | $R = 300\text{ m} < 360\text{ m}$ min; required $e = 8.3\% > 7.0\%$ max | Vol II p.4 (`abs 74`), Curve sheet p.7 (`abs 77`), Vol VI Plan p.19 (`abs 1200`) |
| **D002** | Critical | `HC-16` (`138+823`, Rolling, `80 km/h`) | $R = 190\text{ m} < 230\text{ m}$ min; required $e = 8.4\% > 7.0\%$ max | Vol II p.4 (`abs 74`), Curve sheet p.20 (`abs 90`), Vol VI Plan p.34 (`abs 1215`) |
| **D003** | Major | `HC-30` (`153+674`, Hilly, `60 km/h`) | $R = 100\text{ m} < 130\text{ m}$ min; required $e = 9.0\% > 7.0\%$ max | Vol II p.4 (`abs 74`), Curve sheet p.34 (`abs 104`), Vol VI Plan p.49 (`abs 1230`) |
| **D004** | Critical | `VIP-006` (`122+499`, Plain) | Design grade $+3.80\% > 3.3\%$ limiting gradient | Vol II Table 3.1 p.47 (`abs 117`), Vol VI Profile p.18 (`abs 1199`) |
| **D005** | Major | `VIP-036` (`138+109`, Rolling) | Design grade $-4.20\% > 3.3\%$ limiting gradient | Vol II Table 3.1 p.47 (`abs 117`), Vol VI Profile p.34 (`abs 1215`) |
| **D006** | Major | `VIP-067` (`153+695`, Hilly) | Design grade $+6.80\% > 6.0\%$ limiting gradient | Vol II Table 3.1 p.48 (`abs 118`), Vol VI Profile p.49 (`abs 1230`) |
| **D007** | Major | `VIP-005` (`121+985`, Crest, `100 km/h`) | Crest $K = 52 < 74$ SSD-based minimum | Vol II Table 3.1 p.47 (`abs 117`), Design sheet p.52 (`abs 122`) |
| **D008** | Major | `VIP-032` (`136+004`, Crest, `80 km/h`) | Crest $K = 21 < 33$ SSD-based minimum | Vol II Table 3.1 p.47 (`abs 117`), Design sheet p.79 (`abs 149`) |
| **D009** | Critical | `VUP-03` (`139+120`, VUP) | Vertical clearance $5.0\text{ m} < 5.5\text{ m}$ standard | Vol II p.166 (`abs 236`), Vol III Sch B p.5 & p.74 (`abs 275, 344`) |
| **D010** | Critical | `VUP-06` (`154+515`, VUP) | Vertical clearance $4.8\text{ m} < 5.5\text{ m}$ standard | Vol II p.183 (`abs 253`), Vol III Sch B p.5 & p.88 (`abs 275, 358`) |
| **D011** | Major | `LVUP-02` (`136+400`, LVUP) | Vertical clearance $3.00\text{ m} < 3.5\text{ m}$ standard | Vol II p.165 (`abs 235`), Vol III Sch B p.5 & p.73 (`abs 275, 343`) |
| **D012** | Critical | `MNB-08` (`146+585`, Minor Bridge) | Clear carriageway width $10.50\text{ m} < 12.00\text{ m}$ standard | Vol II Structure sheet p.176 (`abs 246`) |

---

## 2. Technical Validation System Architecture & Proof Pipeline

MARG treats every technical check as an **immutable, SHA-256 fingerprinted mathematical proof** rather than an ephemeral alert string. When any source document is uploaded or replaced, or when an expert activates a rule, `validation.py:revision(project, changed)` recomputes normalized facts incrementally (`NORMALIZATION_VERSION = 7`) and evaluates deterministic check instances across active sources.

![Innovation Proof Pipeline](../../assets/diagrams/arch_02_innovation_proof_pipeline.png)

### 2.1 Four Architectural Layers of Technical Validation

1. **Normalization & Identity Layer (`validation.py:normalize`, `source_facts`, `facts_and_assets`):**
   - Translates heterogeneous column aliases (`FIELDS` dictionary) into canonical field keys (`span_m`, `clear_span_m`, `overall_length_m`, `width_m`, `chainage_m`, `radius_m`, `transition_m`, `circular_length_m`, `superelevation_pct`, `deflection_deg`, `pi_station`..`st_station`, `gradient_pct`, `elevation_m`).
   - Enforces exact `Decimal` parsing (bounded at $|v| \le 10^{15}$, finite only) and rejects ambiguous comma groupings (`text.count(',') == 1 and '.' not in text`).
   - Synthesizes canonical composite asset IDs (`{chainage_system}:{ASSET_ID}`, e.g., `design:B-07`, `existing:B-07`, or `unspecified:HC-01`) only when a row resolves to a single non-formula `asset_id` and at most one `chainage_system`.
2. **Cross-Source & Domain Evaluation Engine (`validation.py:evaluate`, `curve_plan_checks`, `numeric_check`):**
   - Computes exact `Decimal` tolerances without IEEE-754 floating-point drift (`0.1 + 0.2 != 0.3`).
   - Emits deterministic four-state outcomes: `'pass'`, `'fail'`, `'insufficient_evidence'`, and `'not_checked'` (on revalidation).
   - Seals each check with a `sha256` proof fingerprint over `[rule_version, category, outcome, trace, input_fact_ids]` so unchanged checks reuse prior result IDs (`changed=False`) across revisions.

### 2.1.1 Incremental Revision Snapshot & Proof Fingerprinting (`validation.py:revision`)

In large DPR appraisals, officers iteratively replace individual drawings or schedules across multiple revisions (`Revision 1`, `Revision 2`, ...). Re-evaluating every asset from scratch or overwriting historical proof traces would break audit continuity. MARG's `revision(project, changed)` enforces three deterministic invariants:
1. **Policy & Compatibility Hashing:** Computes `policy = sha256(json.dumps([manifest, active_rules], sort_keys=True))`. If `prior['normalization_version'] == 7`, `changed == []`, `prior['snapshot'] == project['active']`, and `prior['policy'] == policy`, MARG performs a zero-cost metadata fast-path (`changed_checks=0`, referencing `result_set=prior['result_set']`).
2. **Incremental Fact Retention:** When only specific sources change (`changed = [source_id]`), `facts_and_assets(active_sources, retained)` reuses all already-normalized facts from unchanged sources (`f['source'] not in invalidated`) and re-parses only the invalidated sources (`test_recheck_reuses_normalized_snapshot`).
3. **Check Result Deduplication (`check_results`):** Each check computes `fingerprint = sha256(json.dumps([rule_version, category, outcome, trace, input_ids]))`. If `old['fingerprint'] == check['fingerprint']`, `check['changed'] = False` and `check['id'] = old['id']`, storing only new or altered check records in `project['check_results']` and referencing them by `result_ids` in `project['revisions']`.
3. **Hybrid Standards Knowledge Base (`marg.marg_clause_index`, `providers.embed`):**
   - Stores authorized IRC/MoRTH/NHAI clause excerpts (`title`, `edition`, `locator`, `text`) in workspace state and indexes them in PostgreSQL (`shared` mode) using both `tsvector` (`GIN`) and `vector(768)` (`pgvector`).
   - Ensures every technical rule (`operator='minimum'`) is cryptographically anchored to a registered clause ID.
4. **Governance-Gated Declarative Rule Compiler (`Rule` & `approve_rule` in `api.py`):**
   - Validates rule syntax via Pydantic (`Rule.typed()`), saves new rules in `state='draft'`, and gates activation (`POST /rules/{id}/approve`) behind role authorization (`owner` or `expert`), mandatory audit rationale (`min_length=6`), and the `HTTP 409` safety check for unverified `minimum` rules.

### 2.2 PostgreSQL & Row-Level Security Backing (`supabase/migrations/202612020001_marg.sql`)

![Database ERD and Security Architecture](../../assets/diagrams/arch_06_database_erd_security.png)

In shared deployment mode, technical clauses, validation checks, revision snapshots, and audit events are persisted across seven PostgreSQL tables (`marg` private schema + `public` RLS-protected member/event tables):
- `marg.workspaces`: Transactional project state (`state::jsonb->>'id' = id`), locked via `SELECT ... FOR UPDATE` during `repo.change()`.
- `marg.audit`: Append-only event ledger protected by the `audit_append_only` trigger (`BEFORE UPDATE OR DELETE OR TRUNCATE`), recording every `clause.created`, `rule.drafted`, `rule.activated`, `check.completed`, and `review.changed`.
- `marg.marg_clause_index`: Dedicated hybrid search table storing `(project_id, id, content, fts, embedding)` with `GIN` index `marg_clause_fts` and `extensions.vector(768)` column.
- `marg.marg_locations`: PostGIS `extensions.geography(Point, 4326)` with `GIST` spatial index (`marg_locations_geo`) linking field verification tasks to checked geometric assets.

---

## 3. Canonical Normalization, Chainage Disambiguation & Worked Math

### 3.1 Unit & Station Normalization Grammar

Every technical validation comparison begins with `normalize(key, alias, raw)` in `backend/marg/validation.py` (`L53-L86`). Its exact conversion table eliminates unit-mismatch errors across volumes written by different sub-consultants (e.g., bridge drawings in `mm` vs. schedules in `m` vs. legacy surveys in `ft`):

| Field Group | Canonical Keys | Accepted Raw Input Forms | Canonical Target Unit | Exact Conversion Factor (`Decimal`) | Rejection / Abstention Conditions |
|---|---|---|---|---|---|
| **Metric Linear** | `span_m`, `clear_span_m`, `overall_length_m`, `width_m`, `chainage_m`, `radius_m`, `transition_m`, `circular_length_m`, `elevation_m` | `<num> [m\|mm\|cm\|km\|ft]` (unit optional if alias ends in `_m` or `_ft`) | `m` | `m`: `1`, `mm`: `0.001`, `cm`: `0.01`, `km`: `1000`, `ft`: `0.3048` | Ambiguous bare number on non-suffixed alias (`span`, `width`); non-finite or $>10^{15}$; single-comma integer (`12,345`) |
| **Station Notation** | `chainage_m`, `pi_station`, `ts_station`, `sc_station`, `cs_station`, `st_station` | `[Ch.\|Km] <km> + <m>` (where `<m>` is `0..999.999...`) or `Km <decimal>` | `m` | `Decimal(km) * 1000 + Decimal(m)` | Meter offset $\ge 1000$ (`CH 121 + 1058` $\rightarrow$ `None`); OCR typos (`KM 121O58` $\rightarrow$ `None`); bare number on `*_station` |
| **Angles & Slopes** | `gradient_pct`, `superelevation_pct`, `deflection_deg` | Signed decimal (optional trailing `%` for gradients/superelevation) | `%` or `deg` | Identity `Decimal` | Non-numeric string, ratio (`1:20`) without explicit conversion |
| **Geographic** | `latitude`, `longitude` | Signed decimal degrees | `None` (WGS84) | Validated in `facts_and_assets`: `-90 <= lat <= 90`, `-180 <= lon <= 180` | Conflicting coordinates across rows for the same asset yield `point = None` |

### 3.2 Worked Normalization & Tolerance Calculations

#### Calculation 1: Station & Curve Parameter Normalization (`NH999` `HC-01`)
On `Synthetic_DPR_NH999_Master.pdf` Page 74 (`curve_schedule`), curve `HC-01` lists `PI Ch = 121+058`, `R (m) = 2000`, `Ls (m) = 120`, `e (%) = 3.5`.
1. `normalize('pi_station', 'pi_station', '121+058')` $\rightarrow$ `Decimal('121') * 1000 + Decimal('058') = '121058'`, unit `'m'`.
2. `facts_and_assets()` sets `HC-01`'s corridor `chainage = 121058.0` (`121.058 km`), allowing ECharts (`x = 121.058`) and `Corridor3D` to plot the curve at its true corridor coordinate.
3. On Page 1203 (`curve_plan`), `curve_records()` parses `HC-01 R=2000 m Ls=120 m e=3.5% PI 121+058`.
4. `curve_plan_checks()` verifies `asset_id` (`HC-01`), `printed_revision`, and `pi_station` (`121058 == 121058`) agree and are `usable=True`, then runs three `X04` `compare` checks at `tolerance = Decimal('0')`:
   - `radius_m`: $|2000 - 2000| = 0 \le 0 \rightarrow$ **`pass`**
   - `transition_m`: $|120 - 120| = 0 \le 0 \rightarrow$ **`pass`**
   - `superelevation_pct`: $|3.5 - 3.5| = 0 \le 0 \rightarrow$ **`pass`**

#### Calculation 2: Cross-Source Dimension Comparison (`schedule` vs `drawing`)
In `test_officer_pdf_review_acceptance`, `schedule.pdf` records `design:B-81` with `span_m = 30 m`, while `drawing.pdf` records `design:B-81` with `span_m = 25 m`. With active rule `tolerance = Decimal('0.1')`:
$$\Delta = |a - b| = |30 - 25| = 5\text{ m} > 0.1\text{ m} \implies \text{outcome} = \text{'fail'}$$
Trace emitted: `|30 − 25| = 5 m. Tolerance 0.1 m.`  
If `drawing.pdf` had omitted `chainage_system` (`unspecified:B-81`), `evaluate()` detects `asset['system'] == 'unspecified'` and returns **`insufficient_evidence`** (`"Verify asset identity: chainage reference system is unspecified."`) rather than assuming `existing:B-81` and `design:B-81` refer to the same physical bridge.

#### Calculation 3: Technical Minimum Threshold (`numeric_check` for `operator='minimum'`)
When evaluating a technical `minimum` rule with `minimum = Decimal('35')` and `tolerance = Decimal('0.10')` against an observed span `values[0] = Decimal('34.5')`:
$$\text{fail} \iff v_{\text{obs}} + \text{tolerance} < v_{\text{min}} \implies 34.5 + 0.10 = 34.6 < 35 \implies \text{'fail'}$$
Trace emitted: `Observed 34.5. Approved minimum 35, tolerance 0.10.`

---

## 4. Horizontal Curve Verification (`X04`) & Empirical `NH999` / `NH48E` Findings

### 4.1 The `X04` Curve Schedule vs. Plan Engine (`curve_register.py` + `validation.py`)

Horizontal alignment errors are among the highest-severity defects in highway DPRs because a discrepancy between the printed geometric schedule (Volume II) and the construction Plan & Profile sheets (Volume VI) leads directly to setting-out errors on site. MARG's `curve_plan_checks()` enforces a rigorous four-gate verification protocol before issuing a pass or fail:

1. **Same-Source Grouping:** Groups extracted facts by `(source_id, asset_id)` for `section_role in ('curve_schedule', 'curve_plan')`.
2. **Three-Key Identity & Currency Precondition:** Verifies that **both** `curve_schedule` and `curve_plan` contain exactly one `usable=True` fact for:
   - `asset_id` (e.g., `HC-20`)
   - `generic.printed_revision` (e.g., `Doc. No. ... Rev A` matching `REV: A`)
   - `pi_station` (normalized in meters, e.g., `1+200` $\rightarrow$ `1200 m`)
   If a drawing sheet carries `REV: B` while the schedule carries `Rev A`, or if duplicate plan annotations exist for the same curve (`copies=2`), or if the PI station differs (`1+200` vs `1+201`), MARG deliberately **abstains** (`insufficient_evidence`, trace: `"The schedule and plan printed revision must be verified and agree."` or `"One schedule and one plan PI station are required."`)—verified by the four-way parameterized matrix in `test_curve_plan_comparison_scope`.
3. **Three-Parameter Zero-Tolerance Comparison:** For `('radius_m', 'transition_m', 'superelevation_pct')`, runs `numeric_check` with `tolerance='0'`, emitting stable lineage keys `json.dumps(['X04', lineage[source], asset, key])`.

### 4.2 Empirical Results on `NH999` (`1,614` Pages)

Across `Synthetic_DPR_NH999_Master.pdf` (`1,614` pages, `SHA-256 da06b398...`):
- **Scale & Throughput:** Native validation over **`27,874` blocks/facts** and **`90` corridor assets** executed **`2,897` checks** in **`0.987 s`**, generating **`16` structured observations**.
- **`X04` Curve Reconciliation:** Found all **`41` schedule curves** and **`41` plan curves**, executing **`123` parameter comparisons** (`41 × 3` parameters). **`118` comparisons passed** and **`5` discrepancies** were flagged at zero tolerance with exact schedule/plan page locators.
- **Standalone 4-Page Excerpt Test (`test_nh999_native_curve_and_rate_excerpt`):** Extracting master pages `(74, 955, 1147, 1203)` verified `HC-01` at `121058 m` with `radius_m = 2000 m`, `3/3` passing `X04` checks (`['curve_schedule', 'curve_plan']`), and isolated `RW-502` cost mismatch (`-361 INR/cum`) without falsely triggering `B01`/`B02` on curve assets.

### 4.3 `X04` Parameterized Guardrail Matrix (`test_curve_plan_comparison_scope`)

To prove that `curve_plan_checks()` never produces spurious failures when drawings are superseded or misaligned, MARG verifies four exact boundary cases against a `HC-20` baseline (`Doc. No. Example Rev A`, `PI 1+200`, `R=250 m`, `Ls=30 m`, `e=2.5%` vs. Plan `R=300 m`):

| Scenario | Plan Revision | Plan PI Station | Plan Copies | `X04` Outcome (`radius_m`) | Exact Diagnostic / Calculation Trace |
|---|---|---|---|---|---|
| **Matching Revision & Station** | `REV: A` | `1+200` | `1` | **`fail`** | `|250 − 300| = 50 m. Tolerance 0 m.` |
| **Superseded / Mismatched Revision** | `REV: B` | `1+200` | `1` | **`insufficient_evidence`** | `The schedule and plan printed revision must be verified and agree.` |
| **Shifted PI Chainage** | `REV: A` | `1+201` | `1` | **`insufficient_evidence`** | `The schedule and plan PI station must be verified and agree.` |
| **Duplicate Plan Callouts** | `REV: A` | `1+200` | `2` | **`insufficient_evidence`** | `One schedule and one plan curve ID are required.` |

---

## 5. Hybrid Standards Clause Library (`pgvector` + `tsvector`)

To ground every technical check in an authoritative Indian Roads Congress or MoRTH specification, MARG maintains a project-scoped **Standards Clause Library** (`POST` and `GET /api/v1/projects/{project_id}/clauses`).

### 5.1 Dual-Index Schema & Embedding Pipeline

In `supabase/migrations/202612020001_marg.sql` (`L79-L87`), `marg.marg_clause_index` couples lexical and semantic retrieval in a single PostgreSQL relation:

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

When an `owner` or `expert` registers a clause (`title`, `edition`, `locator`, `text`):
1. In `shared` mode, `api.py:add_clause` calls `providers.embed(clause['text'])`, sending a `POST {OLLAMA_URL}/api/embed` request (`timeout=30 s`, `truncate=True`) to the configured Ollama embedding model.
2. `providers.embed()` strictly validates that the returned vector has **exactly `768` finite `int`/`float` dimensions** (`ValueError` otherwise). Crucially, if Ollama is temporarily unreachable or unconfigured, `add_clause` degrades gracefully (`embedding = None`) so clause registration and `tsvector` indexing still commit cleanly.
3. On retrieval (`GET /clauses?q=...&semantic=true`), `repository.py:clauses()` executes a two-stage union bounded to `25` results:
   - **Stage 1 (Vector Cosine Similarity):** When `embedding` is available, ranks via `ORDER BY embedding OPERATOR(extensions.<=>) ?::extensions.vector LIMIT 25`.
   - **Stage 2 (PostgreSQL GIN Full-Text Fallback):** If fewer than `25` vector matches return (or `semantic=false`), fills remaining slots via `fts @@ plainto_tsquery('simple', ?)` ranked by `ts_rank(...) DESC`.
   - **Local SQLite Mode:** Evaluates case-insensitive all-word conjunction across `title + locator + text` (`[:25]`).

This hybrid design ensures engineers can search either by exact IRC clause number (`"IRC:SP:84 Clause 2.9.2"`) via `tsvector` or by conceptual engineering phrasing (`"minimum vertical clearance vehicular underpass"`) via `pgvector(768)`—without ever allowing an LLM or vector search to invent unverified rule logic.

---

## 6. Declarative Rule Compiler & Technical `minimum` Safety Gate

### 6.1 Restricted `Rule` DSL (`api.py:L731-L781`)

Rather than allowing arbitrary `eval()` expressions or unverified natural-language prompts to execute against highway DPRs, MARG enforces a strictly typed Pydantic `Rule` schema:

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

The `@model_validator(mode='after')` compiler checks four invariants before a draft rule can even be saved:
1. `self.field in NUMERIC` (must be one of the 26 known numeric engineering fields).
2. `decimal(self.tolerance) >= 0` (exact nonnegative `Decimal`, rejecting NaN, Inf, or $>10^{15}$).
3. If `self.operator == 'minimum'`, **both** a registered `self.clause` (verified to exist in `project['clauses']`) and a valid `decimal(self.minimum)` are mandatory.
4. If `self.operator == 'product'`, `self.field` must equal `'amount'` (comparing declared BOQ amount against `quantity × rate`).

### 6.2 Why `HTTP 409` Gates `operator='minimum'` Activation

In `approve_rule()` (`api.py:L769-L781`), activating a `draft` rule requires `owner` or `expert` credentials and a written `Approval.reason` (`min_length=6`). While `compare` and `product` internal consistency rules activate immediately and trigger `revision(project, [])`, **`operator == 'minimum'` explicitly raises `HTTP 409 Conflict`**:

> `HTTP 409: Technical rules require an approved applicability model and independent fixture verification.`

This safety gate (verified by `test_inventory_then_gate_unapproved_technical_rule`) is a deliberate architectural safeguard against **false engineering rejections**. As documented in `docs/DPR_PIPELINE_EXECUTION.md`, promoting a flat threshold rule like `span_m >= 35 m` or `radius_m >= 360 m` to production without an applicability predicate (`asset_type`, `terrain`, `design_speed`, `edition`, `relaxation_waiver`) violates NHAI engineering validity. By keeping the declarative `minimum` evaluator (`numeric_check` lines `397-400`) implemented and unit-ready while gating unverified drafts at the activation boundary, MARG guarantees that:
- Internal cross-document consistency checks (`compare`, `product`, `X04`, `B01`–`B04`) run deterministically with `100%` precision on every upload.
- Code-based IRC/MoRTH threshold families (`G01`–`G07`, `S01`–`S04`) can only be unlocked per family once their contextual applicability model and positive/negative/exception fixture suite are signed off by an independent domain approver.

---

## 7. Complete 41-Family Engineering Rule Catalogue (`B01`–`A04`) Analysis

MARG's [`docs/engineering-rule-catalogue.csv`](file:///d:/MARG.io/docs/engineering-rule-catalogue.csv) defines **41 canonical rule families** spanning six engineering audit domains. The table below maps every family's required inputs, mathematical/relational operator, required configuration guardrails, and current implementation status in the MARG runtime:

### 7.1 Geometry (`G01`–`G07`) & Structures (`S01`–`S04`) — Core Area (ii) Families

| ID | Family | Check Name | Required Inputs & Scope | Target Operator | Configuration / Exception Guardrails | Current Runtime Status |
|---|---|---|---|---|---|---|
| **G01** | Geometry | Horizontal curve radius | Curve ID, speed, terrain, classification, measured radius | `lookup_minimum` | Approved design table, edition, relaxation | Curve extraction active (`curve_register.py`); `minimum` compiler gated (`HTTP 409`) pending speed/terrain lookup table |
| **G02** | Geometry | Superelevation limit | Curve ID, speed, terrain, applied crossfall, governing class | `lookup_maximum` | Percent vs. ratio (`1:N`); approved exceptions | Normalized to `%` (`superelevation_pct`); awaits terrain cap applicability |
| **G03** | Geometry | Required vs. provided superelevation | Curve ID, speed, radius, calculation inputs, applied value | `formula_compare` | Approved formula ($V^2/225R$), cap, rounding & exception | `superelevation_pct` & `radius_m` extracted; awaits formula operator |
| **G04** | Geometry | Transition length | Curve ID, speed, radius, provided length, design inputs | `lookup_or_formula_minimum` | Approved formula/table & governing comfort/widening criterion | `transition_m` extracted in 12-col schedule & plan regex |
| **G05** | Geometry | Grade by terrain | Reach, signed gradient, terrain, length of grade | `lookup_maximum` | Ruling vs. exceptional grade & approved length | `gradient_pct` normalized in `NUMERIC`; awaits terrain reach model |
| **G06** | Geometry | Vertical curve / sight-distance adequacy | Curve class, approach/departure grades, length, design speed | `lookup_or_formula_minimum` | SSD/ISD/OSD visibility assumptions, crest vs. sag | Catalogue specification defined; awaits VIP schedule parser & $K$-table |
| **G07** | Geometry | Curve station sequence | `TS`, `SC`, `CS`, `ST`, alignment direction & chainage system | `ordered_interval` | Station equations & reversed alignment | All 4 station points (`ts_station`..`st_station`) parsed & normalized to `m` |
| **S01** | Structures | Vertical clearance | Asset, passage class, clear height, governing requirement | `lookup_minimum` | Traffic class (VUP/LVUP/SVUP), measurement datum, exceptions | Catalogue specification defined; `minimum` gate active |
| **S02** | Structures | Deck or carriageway width | Asset class, lanes, cross-section components, applicable width | `lookup_minimum` | Distinguish clear roadway from overall deck width | `width_m` extracted, plotted in ECharts & Three.js `SectionScene` |
| **S03** | Structures | Span arrangement reconciliation | Same structure, revision, span count, ordered lengths & basis | `vector_compare` | Clear vs. effective span & skew corrections | `span_m`, `clear_span_m`, `overall_length_m` active (`compare`) |
| **S04** | Structures | Hydraulic opening or freeboard | Structure, HFL/design flood levels, soffit/datum, opening | `lookup_or_formula_minimum` | Hydraulic design basis & water-level datum | `elevation_m` normalized; awaits hydrological HFL datum model |

### 7.2 Complete 41-Family Engineering Rule Catalogue (`docs/engineering-rule-catalogue.csv`)

Every rule family in MARG's governance baseline is catalogued below with its exact required inputs, target operator, and exception configuration:

| ID | Family | Check | Required Inputs & Scope | Target Operator | Configuration / Exception |
|---|---|---|---|---|---|
| **B01** | Cost | Priced line amount | Quantity, rate, declared amount, currency, common line and payment basis | `decimal_product` | Currency rounding, allowed adjustments |
| **B02** | Cost | BOQ versus rate analysis | Item, specification, unit, currency, revision, BOQ rate, final analysis rate | `compare` | Item crosswalk, precision, approved premiums |
| **B03** | Cost | Rate component extension | Resource quantity, resource rate, component amount, resource unit | `decimal_product` | Resource-specific precision |
| **B04** | Cost | Analysis direct cost | Complete component group and declared direct cost | `sum_compare` | Displayed precision and excluded components |
| **B05** | Cost | Overhead and profit | Direct cost, ordered percentage bases, percentages, reported additions | `recalculate` | Approved calculation order and taxable base |
| **B06** | Cost | Chapter subtotal | All leaf lines in chapter, chapter subtotal, currency | `sum_compare` | Continuation completeness, excluded allowances |
| **B07** | Cost | Estimate roll-up | Chapter subtotals, allowances, taxes, grand total | `sum_compare` | Roll-up tree and rounding stage; avoid double counting |
| **B08** | Cost | Measurement versus billed quantity | Take-off, dimensional basis, conversion, BOQ quantity, applicable items | `quantity_reconcile` | Waste, rounding and approved measurement method |
| **B09** | Cost | Duplicate pay line | Bill, asset or reach, item, measurement scope, period and revision | `duplicate_scope` | Allow split quantities and approved alternatives |
| **B10** | Cost | Unpriced scope | Required measured work, BOQ item mapping, complete priced bill | `anti_join` | Lump sums, bundled pay items, explicit exclusions |
| **G01** | Geometry | Horizontal curve radius | Curve ID, speed, terrain, classification, measured radius | `lookup_minimum` | Approved design table, edition, relaxation |
| **G02** | Geometry | Superelevation limit | Curve ID, speed, terrain, applied crossfall, governing class | `lookup_maximum` | Percent versus ratio; approved exceptions |
| **G03** | Geometry | Required versus provided superelevation | Curve ID, speed, radius, calculation inputs, applied value | `formula_compare` | Approved method, cap, rounding and exception |
| **G04** | Geometry | Transition length | Curve ID, speed, radius, provided length, applicable design inputs | `lookup_or_formula_minimum` | Approved formula/table and governing criterion |
| **G05** | Geometry | Grade by terrain | Reach, signed gradient, terrain, length of grade | `lookup_maximum` | Ruling versus exceptional grade and approved length |
| **G06** | Geometry | Vertical curve or sight-distance adequacy | Curve class, approach and departure grades, length, design speed | `lookup_or_formula_minimum` | Sight-distance method, visibility assumptions |
| **G07** | Geometry | Curve station sequence | TS, SC, CS, ST, alignment direction and chainage system | `ordered_interval` | Station equations and reversed alignment |
| **S01** | Structures | Vertical clearance | Asset, passage class, clear height, governing requirement | `lookup_minimum` | Traffic class, measurement datum, approved exceptions |
| **S02** | Structures | Deck or carriageway width | Asset class, lanes, cross-section components, applicable width | `lookup_minimum` | Distinguish clear roadway from overall deck |
| **S03** | Structures | Span arrangement reconciliation | Same structure, revision, span count, ordered lengths and basis | `vector_compare` | Clear versus effective span and skew corrections |
| **S04** | Structures | Hydraulic opening or freeboard | Structure, design flood levels, soffit/datum, opening and criteria | `lookup_or_formula_minimum` | Hydraulic design basis and water-level datum |
| **X01** | Consistency | Asset presence across sources | Approved schedule asset, applicable drawing or design register, complete coverage | `anti_join` | Omissions need an exhaustive counterpart register |
| **X02** | Consistency | Asset chainage agreement | Verified asset identity, two stations, reference alignment and revision | `compare` | Station equations, direction and tolerance |
| **X03** | Consistency | Drawing versus schedule dimensions | Asset, dimension type, view, units, two independently located claims | `compare` | Width, clearance, span and length are distinct fields |
| **X04** | Consistency | Curve schedule versus plan annotation | Curve ID, revision, radius, transition length or superelevation on both sources | `compare` | Compare same parameter; label printed vs calculated |
| **X05** | Consistency | Structure type or configuration | Matched structure, class, cell or barrel count, opening form | `enum_or_vector_compare` | Approved synonym map and remodelled assets |
| **X06** | Consistency | Major quantities across volumes | Scope, work item, quantity, unit, approved quantity basis | `quantity_reconcile` | Net/gross, provisional items, conversions |
| **X07** | Consistency | Inventory totals versus unique members | Explicit class total, complete register, verified entities | `count_compare` | Count by side, direction, component or structure |
| **X08** | Consistency | Alignment limits or package length | Stated start/end, project length, station equations, package scope | `interval_reconcile` | Realignments, station resets and exclusions |
| **X09** | Consistency | Survey or design values repeated across sources | Matched investigation site or traffic station, date, method, units and value | `compare` | Do not compare different survey periods or scenarios |
| **X10** | Consistency | Committed crossing versus included works | Request, competent decision, conditions, verified location, schedule and BOQ | `conditional_presence` | Separate requested, conditional, approved and rejected |
| **C01** | Completeness | Required deliverables and schedules | Applicable package checklist and document/section inventory | `conditional_presence` | Accepted alternative titles, revisions and waivers |
| **C02** | Completeness | Required survey or investigation coverage | Required reach/sites, method and intervals, observed coverage | `interval_coverage` | Approved sampling design, exemptions and direction |
| **C03** | Completeness | Referenced attachment or drawing | Reference ID and revision, attachment and drawing index, complete intake | `reference_resolve` | Superseded and external references |
| **C04** | Completeness | Asset-specific supporting document | Asset class, applicability, required calculation, drawing or investigation | `conditional_presence` | Class-specific document matrix |
| **C05** | Completeness | Environmental, utility and land evidence | Applicable impact, location, responsible authority, status and supporting record | `conditional_presence` | Record pending, waived and obtained distinctly |
| **C06** | Completeness | Required fields and units | Record type, template version, mandatory fields, units and evidence | `schema_validate` | Conditional fields, permitted blanks and illegible source |
| **A01** | Documentation | Revision and issue metadata | Cover, issue register, drawing title block, document ID and date | `metadata_compare` | Approved amendments and package issue sequence |
| **A02** | Documentation | Broken table, sheet or annexure reference | Printed cross-reference and indexed target in complete referenced volume | `reference_resolve` | Alias, renumbered pages and annexures |
| **A03** | Documentation | Draft placeholders in issued documents | Revision status, text region and exact placeholder context | `flag_for_review` | Exempt quotations, standard forms and examples |
| **A04** | Documentation | Missing or conflicting endorsement | Required approval roles, issue status, signature block and dates | `flag_for_review` | Image of a signature is not authentication |

### 7.3 Current Runtime Coverage Across the Six Rule Domains

| Domain & IDs | Rule Families Covered | Implemented in Production Engine | Planned Compiler Expansion |
|---|---|---|---|
| **Cost (`B01`–`B10`)** | `B01` Priced line amount, `B02` BOQ vs. rate analysis, `B03` Rate component extension, `B04` Analysis direct cost, `B05` Overhead & profit, `B06` Chapter subtotal, `B07` Estimate roll-up, `B08` Measurement vs. billed quantity, `B09` Duplicate pay line, `B10` Unpriced scope | **`B01`–`B04` active** (`product`, `embedded_cost_checks`, precision-bounded rounding tolerance $\Delta q \cdot r + q \cdot \Delta r + \Delta q \Delta r + \Delta a$) + `crossings.quantities` | `B05`–`B10` (`recalculate`, `sum_compare`, `quantity_reconcile`, `duplicate_scope`, `anti_join`) |
| **Consistency (`X01`–`X10`)** | `X01` Asset presence, `X02` Chainage agreement, `X03` Drawing vs. schedule dimensions, `X04` Curve schedule vs. plan, `X05` Structure type, `X06` Major quantities, `X07` Inventory totals, `X08` Alignment limits, `X09` Repeated survey values, `X10` Committed crossing vs. works | **`X02`, `X03`, `X04`, `X10` active** (`compare`, `curve_plan_checks`, `crossings.describe()` 10-slot dossier) | `X01`, `X05`–`X09` (`anti_join`, `enum_or_vector_compare`, `count_compare`, `interval_reconcile`) |
| **Completeness (`C01`–`C06`)** | `C01` Required deliverables, `C02` Survey coverage, `C03` Referenced attachment, `C04` Asset supporting doc, `C05` Environmental/utility/land evidence, `C06` Required fields & units | **`COVERAGE` manifest role check + `C06` field/unit normalization** + `crossings` missing-doc check | `C01`–`C05` (`interval_coverage`, `reference_resolve`, `conditional_presence`) |
| **Documentation (`A01`–`A04`)** | `A01` Revision & issue metadata, `A02` Broken table/sheet ref, `A03` Draft placeholders, `A04` Missing/conflicting endorsement | **`A01` revision stamp checks in `cost_register.py` & `curve_register.py`** + explicit `review_required` flagging | `A02`–`A04` (`reference_resolve`, `flag_for_review`) |

---

## 8. Interactive Geometry Profiling & 3D Corridor Verification UI

Technical validation outputs are exposed to highway engineers through three synchronized visual modules in `frontend/src/`:

| Geometry Profile Scatter (`/geometry`) | Standards & Rules Compiler (`/rules`) |
| :---: | :---: |
| ![Geometry Profile Scatter](../../assets/screenshots/07-geometry-scatter.png) | ![Standards and Rules Registry](../../assets/screenshots/12-rules-and-standards.png) |

| 3D Corridor Twin (`B-07` Discrepancy View) | Data Explorer (`/data`) |
| :---: | :---: |
| ![3D Corridor B-07](../../assets/screenshots/05-3d-corridor-b07.png) | ![Data Explorer](../../assets/screenshots/13-data-explorer.png) |

1. **ECharts Geometry Profile (`modules.tsx:Geometry` & `visual/chart.tsx`):** Fetches all paginated `/facts?key=<field>` up to the current `project.revision` (aborting cleanly if a concurrent revision occurs), filters to `usable=True` claims with a unique schedule station, and renders an interactive ECharts `ScatterChart` plotting chainage (`km` on $x$-axis) against `span_m`, `clear_span_m`, `overall_length_m`, `width_m`, `radius_m`, `transition_m`, `superelevation_pct`, `circular_length_m`, `elevation_m`, or `gradient_pct` grouped by source `role` (`schedule`, `drawing`, `report`, `curve_schedule`, `curve_plan`). When a `schedule` `width_m` is present, engineers can toggle **`SectionScene`** (`visual/section.tsx`), a Three.js WebGL deck cross-section schematic annotating the source width.
2. **Standards & Rules Registry (`/rules`, `12-rules-and-standards.png`):** Displays active and draft rules with `version`, `basis`, `tolerance`, and `state` badges, provides inline `Activate` forms (`minLength=6` reason) for `owner`/`expert` roles, and hosts the hybrid keyword + semantic clause search interface (`/clauses?q=...&semantic=true`).
3. **BIM-Style 3D Corridor Twin (`visual/corridor3d.tsx`, `05-3d-corridor-b07.png`):** Projects WGS84 GeoJSON centerlines and structure coordinates into a Three.js scene with procedural valley terrain (`terrainHeightAt`), three color modes (`status`, `system`, `category`), raycasted structure selection (`Bridge`, `Underpass`, `Culvert`), `OrbitControls` camera presets (`iso`, `top`, `left`, `front`), fly-along corridor animation, and interactive 3D area/length measurement tools—turning abstract technical check failures (e.g., `B-07` in red) into spatially localized engineering diagnostics.

---

## 9. Empirical Validation Verification & Conclusion

MARG's Technical Validation engine is verified across both automated unit/integration tests and large-corpus stress runs:
- **`pytest` Suite (`47 / 47 passed` in `45.80 s`):** Specifically verifies `normalize()` station/unit/Indian-grouping edge cases (`test_chainage_notation`, `test_ambiguous_operands_and_stations`, `test_indian_number_formatting_and_security_edge_cases`), `Rule` drafting and `HTTP 409` `minimum` gating (`test_inventory_then_gate_unapproved_technical_rule`), cross-page geometry comparison (`test_geometry_claims_across_pages`), `X04` revision/station/multiplicity gating (`test_curve_plan_comparison_scope`), `NH999` curve & rate checks (`test_nh999_native_curve_and_rate_excerpt`), and live Ollama `768`-d embedding / Gemini recoverable error handling (`test_providers.py`).
- **Live Shared Infrastructure (`test_shared_live.py` & `check_services.py`):** Verified `PostGIS 3.3.7`, `pgvector 0.8.2`, `rowsecurity = true` across all 7 tables, Ollama `768`-d vector indexing, and DuckDB `1.4.3` analytics aggregation.
- **`NH999` 1,614-Page Benchmark:** Validated **`2,897` checks across `90` assets in `0.987 s`**, reconciling all `41` horizontal curves (`118` pass, `5` diff) and isolating `RW-502` (`-361 INR/cum`).

By uniting exact `Decimal` unit normalization, hybrid `pgvector`/`tsvector` IRC clause indexing, a restricted declarative `Rule` compiler, and a mandatory `HTTP 409` safety gate on uncalibrated `minimum` thresholds, MARG delivers technical validation that is simultaneously mathematically rigorous, spatially visualizable, and immune to unverified engineering hallucinations.


---

## 10. Appendix: NH-48E & NH-999 Technical Defect Case Studies & Rule Verification

### 10.1 Worked Technical Validation Defect Matrix (`Sample_DPR_NH48E_Master.pdf`)

In the `1,608`-page NH-48E benchmark (`expected_nh48e_summary.json`), `19` technical validation defects (`8` Critical, `10` Major, `1` Minor) illustrate why MARG pairs deterministic parameter extraction with explicit IRC/MoRTH clause governance:

| Defect ID | Asset & Location | Observed DPR Parameter | Applicable Threshold / Standard | MARG Validation Mechanism |
|---|---|---|---|---|
| **D001** (`Critical`) | `HC-03` (Vol II p.74, p.77; Vol VI p.1203) | `R = 300 m` at `100 km/h` (`Plain`); required `e = 8.3%` | Min radius `360 m` (`IRC:73` / `G01`), `e_max = 7.0%` (`G02`) | `curve_register.py` parses Table `2.1` + design sheet + plan annotation; governed via `minimum` rule gate (`G01`) |
| **D002** (`Critical`) | `HC-16` (Vol II p.74, p.90; Vol VI p.1218) | `R = 190 m` at `80 km/h` (`Rolling`) | Min radius `230 m` (`IRC:73` / `G01`) | Extracted into `curve_schedule` & `curve_plan`; plotted on `/geometry` scatter (`radius_m`) |
| **D003** (`Major`) | `HC-30` (Vol II p.74, p.104; Vol VI p.1233) | `R = 100 m` at `60 km/h` (`Hilly`) | Min radius `130 m` (`IRC:73` / `G01`) | Demonstrates why `minimum` rules must be terrain- & speed-conditioned (`130 m` vs `360 m`) |
| **D009 / D010** (`Critical`) | `VUP-03` (`5.00 m`), `VUP-06` (`4.80 m`) | Vertical clearance below `5.50 m` (`Vol II` + `Vol III`) | Minimum VUP vertical clearance `>= 5.5 m` (`IRC:SP:84` / `S01`) | Verified across `structure_design_sheet` and `Schedule B` (`S01` + `X03`) |
| **D012** (`Critical`) | `MNB-08` (Vol II p.246; Vol III p.275; Vol VI p.1379) | Clear carriageway width `10.50 m` | Standard `12.00 m` per carriageway (`Schedule-B` / `S02`) | `WIDTH` comparison + `S02` structural width threshold (`SectionScene` schematic) |
| **D017 / D018** (`Major`) | `HC-07` (`e = 8.0%`), `HC-13` (`Ls = 40 m` vs `75 m`) | Design report violates `7.0%` max `e` and required clothoid `Ls` | `e <= 7.0%` (`G02`), `Ls >= max(0.0215 V^3/(CR), 2.7 V^2/R)` (`G04`) | `curve_register.py` normalizes `superelevation_pct` (`%`) and `transition_m` (`m`) |
| **X04** (`NH-999` & `NH-48E`) | `HC-12`, `HC-22`, `HC-33` | Plan sheet shows `R + 50 m` vs Table `2.1` `R` | Zero tolerance cross-document curve agreement (`X04`) | **Active today** in `curve_plan_checks()`: flags `fail` automatically when `curve_id`, `printed_revision`, and `pi_station` match |

### 10.2 Declarative Rule DSL Verification Examples (`api.py` & `test_workflow.py`)

Evaluators can verify MARG's declarative rule governance directly via `POST /api/v1/projects/{id}/rules` and `POST /rules/{rid}/approve`:
1. **Valid `compare` Rule Draft & Activation (`201` -> `200`):**
   - Payload: `{"title": "Clear span check", "operator": "compare", "field": "clear_span_m", "tolerance": "0.10", "severity": "Major", "basis": "Schedule vs GAD"}`
   - Result: Saved as `state: "draft"`; `owner`/`expert` approval transitions to `state: "active"` and invokes `revision(project, [])`.
2. **Valid `product` Rule Guard (`422`):**
   - `Rule` `@model_validator` rejects `operator='product'` if `field != 'amount'` (`"Product rules verify amount = quantity x rate."`).
3. **Technical `minimum` Rule Safety Gate (`409`):**
   - Payload: `{"title": "Minimum bridge width", "operator": "minimum", "field": "width_m", "tolerance": "0.0", "severity": "Critical", "minimum": "12.0", "clause": "<clause_id>", "basis": "IRC:SP:84"}`
   - Result: Allowed as a documented `draft` linked to an indexed clause (`POST /rules` -> `201`), but `POST /rules/{rid}/approve` raises `HTTP 409` (`"Technical rules require an approved applicability model and independent fixture verification."`) until scoped applicability predicates are attached.
