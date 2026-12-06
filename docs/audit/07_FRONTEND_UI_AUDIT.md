# Frontend UI, Visualization & Accessibility Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

Verified via live headless Chromium browser testing (`browser` subagent) against the Next.js production export (`serve -s out -l 5173`) connected to shared FastAPI (`http://127.0.0.1:8000`) and Supabase Auth.

## 1. Route & Module Verification Matrix

| Route | Desktop (1440×900) | Mobile (390×844) | Interactive Controls & Visualizations | Console / Network Errors |
| --- | --- | --- | --- | --- |
| `/` | Verified | Verified (post-fix) | 120-frame scroll animation, mission carousel, CTA links | 0 errors |
| `/about`, `/working` | Verified | Verified | 3 quality pillar tabs + 6 operational stage tabs (`aria-selected`) | 0 errors |
| `/projects` | Verified | Verified | Supabase Auth sign-in, `Western Bypass Audit` card | 0 errors |
| `.../overview` | Verified | — | KPI cards (`9`, `11`, `3`, `1`), Corridor schematic canvas, coverage list, observations table | 0 errors |
| `.../documents` | Verified | — | Replaced `GAD Bridge Register.pdf` with `revised-gad.csv`, worker poll -> Rev 2 | 0 errors |
| `.../corridor` | Verified | — | Schematic, MapLibre + deck.gl interactive map, B-07 Cytoscape evidence graph | 0 errors |
| `.../model` | Verified | — | Three.js 3D corridor, presets (`ISO`/`TOP`/`LEFT`/`FRONT`), filters, Properties panel | 0 errors |
| `.../crossings` | Verified | — | U-04/U-09/U-11 dossiers, U-04 vector dimension SVG, commercial preview (`₹144000`) | 0 errors |
| `.../data` | Verified | — | 159 facts paginated 50/page, `B-07` search filtered to 2 records | 0 errors |
| `.../geometry` | Verified | — | ECharts scatter (`span_m`, `width_m`), 3D width schematic toggle | 0 errors |
| `.../cost` | Verified | — | 4 BOQ checks (`E-01`, `E-02` fail ₹15,000 diff, `E-03`, `12.3`) | 0 errors |
| `.../observations` | Verified | — | Proof `<dialog>`, trace `5 m`, PDF page image + orange bbox, `Confirmed` decision | 0 errors |
| `.../evidence` | Verified | — | 9 sources, PDF preview toggle (`460×650` PNG) | 0 errors |
| `.../rules` | Verified | — | 3 active rules, clause library search | 0 errors |
| `.../revisions` | Verified | — | Rev 1 (27 checks) -> Rev 2 (7 changed checks) | 0 errors |
| `.../reports` | Verified | — | Revision appraisal pack filters & JSON/CSV exports | 0 errors |
| `.../admin` | Verified | — | Owner role membership & append-only audit timeline | 0 errors |
| `.../field` | Verified | Verified | Task assignment, `site-photo.png` upload, consent, photo preview, `Verified` review | 0 errors |

## 2. Visual & Data Integrity Defects Found and Fixed

1. **Mobile (`390×844`) Floating Header Overlap (`landing.css`)**: `.marg-nav-pill` overlapped `"MARG"` by `22.38 px`. Fixed responsive sizing/padding; re-verified in browser at `390×844` with **`25.34 px` clean gap** and zero horizontal overflow (`375.2 px <= 390 px`).
2. **Fabricated Fallback Dimensions in 3D Properties (`corridor3d.tsx`)**: When a structure lacked `span_m` or `width_m` facts (e.g. `U-04`), the Properties panel displayed default geometry sizes (`16 m`, `12 m`). Fixed to show **`Not recorded`**; verified in browser for `U-04` (`Not recorded`) and `B-07` (`30 m (Schedule) vs 30 m (Drawing)`).
3. **3D Corridor Idle Re-render Loop & Incomplete Fact Pagination (`corridor3d.tsx`, `corridor3d-data.ts`)**: Eliminated continuous 30fps React state updates when camera/labels are unchanged, paginated `/facts` beyond 200 items, disposed `GridHelper`, and excluded non-spatial BOQ/take-off items (`E-01`, `E-02`, `E-03`, `12.3`) from 3D highway alignment pins.
4. **Chainage-Only Schematic Fallback (`overview.tsx`)**: Added a labelled linear chainage schematic renderer to `RouteCanvas` when a project has chainage assets without GeoJSON/lat-lon coordinates.
5. **Client Banner Pre-Validation (`app.tsx`)**: Added client-side 5 MiB / MIME validation before creating a project so invalid banner uploads do not fail after project creation.
