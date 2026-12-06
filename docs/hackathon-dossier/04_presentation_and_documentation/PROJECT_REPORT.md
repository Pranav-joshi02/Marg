# MARG — Presentation & Documentation Project Report (NHAI Innovation Hackathon 8.0)

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**Project:** Multi-source Audit & Road Governance (MARG)  
**Criterion:** 04 — Presentation & Documentation (`20` Marks Weight)  
**Live Presentation Endpoint:** `https://marg.24070579.workers.dev/`  
**Frontend Stack:** Next.js `16.5.0` (Static Export / Turbopack), React Router DOM, Three.js (`corridor3d.tsx`), MapLibre GL + deck.gl (`map.tsx`), ECharts (`chart.tsx`), Cytoscape (`graph.tsx`), GSAP (`overview.tsx`), Motion (`landing.tsx`), IndexedDB PWA (`offline.ts`)  

---

## 1. Executive Summary

Technical accuracy in highway DPR appraisal fails in practice if reviewing officers, domain experts, project directors, and field engineers cannot **see, trace, verify, and act upon** findings within seconds. Traditional governance portals bury engineering discrepancies inside multi-megabyte tabular PDFs or generic issue trackers devoid of spatial context, forcing officers to cross-reference Page 412 of a GAD volume against Row 88 of a BOQ spreadsheet manually.

**MARG (Multi-source Audit & Road Governance)** treats **presentation clarity, visual proof traceability, and engineering documentation** as first-class architectural primitives rather than cosmetic wrappers:

1. **Cohesive Public-to-Console Narrative (`landing.tsx`, `about-working.tsx`):** Introduces highway governance via a scroll-scrubbed **121-frame WebP isometric highway construction diorama** (`frame_0001.webp`–`frame_0121.webp`, `1280×720`, `6,426,614` bytes total) driven by exponential frame smoothing, adaptive `cover`/`contain` viewport scaling, and progressive priority loading (`MAX_CONCURRENT_LOADS = 6`), transitioning cleanly into `/about`, `/working`, and the authenticated governance console (`/projects`).
2. **15-View Governance Command Center (`frontend/src/app.tsx`):** Organizes the entire DPR lifecycle into 15 specialized, lazy-chunked SPA routes—spanning `overview`, `documents`, `corridor`, `model` (3D Corridor), `crossings`, `data`, `geometry`, `cost`, `observations`, `evidence`, `rules`, `revisions`, `reports`, `admin`, and mobile-first `field` operations—with real-time synchronization via Supabase `marg_events`.
3. **Interactive Three.js 3D Corridor Twin (`corridor3d.tsx`) & Multi-Modal Visual Suite:** Renders DPR alignments as navigable 3D highway corridors over procedural valley/ridge terrain with color modes for **Audit Status**, **Chainage System** (`design` vs `existing` vs `unspecified`), and **Structure Category**, complemented by 2D **MapLibre + deck.gl** geospatial overlays (`map.tsx`), **Cytoscape** provenance dependency graphs (`graph.tsx`), **ECharts** chainage geometry scatter profiles (`chart.tsx`), and **GSAP** linear schematic fallbacks (`overview.tsx`).
4. **Proof-Carrying Adjudication & Evidence Inspection (`review.tsx`):** Every discrepancy opens a modal `<dialog>` proof drawer displaying exact raw vs. normalized dimensions, deterministic `Decimal` calculation traces, side-by-side PDF page crops with highlighted bounding boxes, and an immutable officer decision workflow (`machine_proposed` -> `confirmed` / `rejected` / `clarification_requested` / `resolved`).
5. **Accessibility, Mobile `390×844` Ergonomics & Edge Delivery:** Enforces `prefers-reduced-motion` across CSS and JS animation loops, provides an interactive workspace `Motion auto` / `Motion off` toggle, delivers offline-resilient mobile field evidence capture via IndexedDB (`marg-field` v2), compiles in `874 ms` (Turbopack) into `34` static chunks (`4,750,716` bytes / `~4.53 MiB`) with **`0` production npm audit vulnerabilities**, and is backed by **14 complete service specifications (`S01`–`S14`)** and **17 verified audit reports (`docs/audit/`)**.

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

---

## 2. Public Narrative & 121-Frame Scroll-Driven Diorama (`landing.tsx`)

### 2.1 Engineering Communication Through Interactive Spatial Storytelling

A recurring failure of hackathon and enterprise prototypes is an abrupt, jarring jump from a generic marketing banner into a dense spreadsheet UI. MARG's landing experience (`frontend/src/landing.tsx`, `/about`, and `/working`) acts as a calibrated technical briefing for NHAI evaluators and regional officers:
- **Sticky Cinema Track (`.cinema-track`):** Scrubs across **`121` pre-rendered WebP frames** (`frame_0001.webp` through `frame_0121.webp`) as the user scrolls, illustrating the progressive reconstruction of a highway viaduct corridor from raw alignment terrain to audited governance overlay.
- **Immediate Hero Framing & Scannability:** Overlays `.cinema-intro-note` (*"Highway DPR verification, from schedule to field."*) on initial paint, smoothly fading and translating upward (`fade = clamp(1 - (frameFloat - 2) / 10, 0, 1)`) after frame 2 so the visual transformation takes center stage without obscuring typography.
- **Interactive Mission Carousel & Stakeholder Matrix:** Pairs a 4-slide mission deck (`Our Mission`, `Zero Silent Drops`, `Human-Verified Decisions`, `Field-to-Office Sync`) with 6 chamfered capability cards and a 4-role governance breakdown (`Project Administrators`, `DPR Consultants`, `Officers & Domain Experts`, `Field Engineers & Auditors`).

![MARG 121-Frame Scroll-Driven Landing Diorama](../assets/screenshots/01-landing-diorama-scroll.png)

### 2.2 Frame Delivery Engineering & Bandwidth Optimization

Rather than embedding a heavy multi-megabyte MP4 `<video>` that exhibits keyframe-seeking stalls on reverse scroll and inconsistent mobile codec decoding, `landing.tsx` orchestrates deterministic HTML5 `<canvas>` scrubbing over **`121` WebP frames (`1280×720`, `6,426,614` bytes total)**:
- **Multi-Stride Preload Order (`PRELOAD_ORDER`):** Loads frame `0` and frame `120` first, followed by strides `16 -> 8 -> 4 -> 2 -> 1`, ensuring rapid coarse-to-fine scrub coverage even on throttled 4G connections.
- **Bounded Concurrency & Local Window Priority:** Caps simultaneous image fetches at `MAX_CONCURRENT_LOADS = 6` while prioritizing an immediate `±8` frame neighborhood around the user's active scroll position.
- **Sub-Frame Optical Cross-Fade:** When scroll rests between integer frames (`frac > 0.04 && frac < 0.96`), `drawFrame()` composites `baseImg` and `nextImg` using `ctx.globalAlpha = frac`, delivering 60fps fluid motion without increasing frame storage beyond 121 assets.
- **Nearest-Loaded Fallback & Responsive Aspect Adaptation:** If rapid scrolling outpaces network decode, `findNearestLoaded()` displays the closest decoded frame (`canvas` never flashes white or black). On wide desktop viewports (`1.25 <= viewAspect <= 2.05`), `coverScale` fills the viewport edge-to-edge; on portrait mobile (`390×844`), `containScale * 0.98` with a radial studio vignette (`#e8e7de`) guarantees construction machinery remains uncropped.

### 2.3 Brand Identity, Project Banner Hygiene & `/about` / `/working` Briefing Architecture

MARG's public presentation routes (`/`, `/about`, `/working`) and portfolio selector (`/projects`) establish visual continuity between highway drafting aesthetics and strict security hygiene:
- **Interactive Pillar & Stage Briefing (`about-working.tsx`):** Explains MARG's four guarantees (`G1 · Inventory`, `G2 · Validation`, `G3 · Traceability`, `G4–G5 · Governance`), three concrete corridor showcases (`Bridge B-07 Span Reconciliation`, `Crossing Appraisal & Take-Off`, `Offline-Ready Field Verification`), 12 supported highway engineering domains, and accessible `aria-selected` tabs covering quality pillars and the 6-stage operational workflow.
- **Project Portfolio Banners (`project-banner.tsx`, `api.py`):** New corridor projects support either deterministic auto-assigned SVG banners (`default_banner(project_id)`), six curated civil engineering presets (`/banners/engineering-desk.svg`, `blueprint-site.svg`, `drafting-tools.svg`, `civil-dome.svg`, `skyline-airlift.svg`, `crane-mixer.svg`), or custom banner uploads (`POST /api/v1/projects/{id}/banner`).
- **Pre-Upload Client & Server Banner Sanitization:** `ProjectList` (`app.tsx` lines 110–115) validates `<= 5 MiB` and `.svg`/`.png`/`.jpg` MIME types prior to creating a project. On the backend, `validate_banner_image()` (`api.py` lines 268–290) verifies raster images via Pillow `image.verify()`, rejects binary/non-UTF-8 SVGs, blocks active scripting payloads (`<script`, `javascript:`, `onload=`, `onerror=`, `<foreignobject`), and serves uploaded banners with a strict sandbox header: `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'`.

---

## 3. Next.js 16 SPA & 15-View Governance Workspace (`app.tsx`)

MARG's application shell (`frontend/src/app.tsx`) compiles via Next.js `16.5.0` static export (`output: 'export'`) and routes client navigation through React Router DOM, separating heavy visualization libraries into lazy-loaded code chunks (`React.lazy` + `Suspense`) so initial bundle load stays fast across all devices.

![MARG Frontend SPA and 3D Corridor Twin Architecture](../assets/diagrams/arch_07_frontend_spa_3d_twin.png)

### 3.1 Complete 15-View Workspace Architecture

| Route Segment | Module Component | Core Governance Responsibility & Primary Visualizations |
| :--- | :--- | :--- |
| `overview` | `Overview` (`overview.tsx`) | Executive KPI cards, `RouteCanvas` GSAP alignment schematic (with chainage-only fallback), source coverage diagnostics, active observations table |
| `documents` | `Documents` (`review.tsx`) | Multi-file upload (up to 20 files / 24 MiB), `supersedes` replacement revisions, `DprParsingLoader` progress + 2 s `jobs/{job_id}` polling |
| `corridor` | `Corridor` (`modules.tsx`) | Tri-mode alignment viewer (`Schematic`, `Interactive map` via MapLibre + deck.gl, `3D Model`), chainage register, asset-scoped Cytoscape evidence graph |
| `model` | `Model3D` (`modules.tsx` -> `corridor3d.tsx`) | Full-viewport Three.js 3D Corridor Twin with camera presets (`ISO`, `TOP`, `LEFT`, `FRONT`), color/discipline filters, Properties drawer, 3D measurement |
| `crossings` | `Crossings` (`crossings.tsx`) | Grade-separated crossing dossiers (`U-04`, `U-09`, `U-11`), vector SVG dimension extraction viewer, commercial BOQ impact draft preview |
| `data` | `Facts` (`review.tsx`) | Server-paginated explorer (`50` rows/page via `/facts`), instant search by asset/key/source, direct provenance links into Evidence Inspector |
| `geometry` | `Geometry` (`modules.tsx`) | ECharts scatter profile (`span_m`, `clear_span_m`, `width_m`, `radius_m`, `superelevation_pct`, `gradient_pct`) by chainage & role + 3D width schematic |
| `cost` | `Cost` (`modules.tsx`) | BOQ coverage telemetry (`received`, `evaluated`, `insufficient`, `arithmetic active/inactive`) & itemized `Decimal` arithmetic check table |
| `observations` | `Observations` (`review.tsx`) | Filterable discrepancy queue + modal `<dialog>` Proof Drawer with calculation trace, PDF crop bounding box, and adjudication state machine |
| `evidence` | `Evidence` (`review.tsx`) | Source-by-source inspection, unresolved visual regions, inline `460×650` PNG page preview, and region-to-fact manual assignment |
| `rules` | `Rules` (`modules.tsx`) | Rule registry (`compare`, `product`, `minimum`), dual-control draft rule approval (`POST /rules/{id}/approve`), hybrid pgvector + FTS clause library |
| `revisions` | `Revisions` (`modules.tsx`) | Immutable revision timeline comparing source snapshots and changed check outcomes (`Rev 1` -> `Rev 2`) |
| `reports` | `Reports` (`modules.tsx`) | Filtered Revision Appraisal Pack (`review-r{n}.json`) and formula-safe Facts Register (`facts-r{n}.csv`) download center |
| `admin` | `Admin` (`modules.tsx`) | Member RBAC assignment (`owner` only), ephemeral DuckDB verification summary, and immutable `marg.audit` timeline |
| `field` | `FieldWorkspace` (`field.tsx`) | Mobile-first geotagged inspection photo capture, GPS accuracy check, IndexedDB offline outbox (`marg-field`), and officer verification review |

![MARG Workspace Overview Dashboard](../assets/screenshots/02-overview-dashboard.png)

### 3.2 Payload Trimming, Realtime Sync & Role-Locked Navigation

- **Summary Query Optimization (`app.tsx` lines 174–192):** When viewing `overview` or `observations`, `ProjectShell` appends `?summary=true` to `GET /api/v1/projects/{id}`, keeping initial payload sizes lean on multi-thousand-fact DPRs while deferring full `/facts` pagination to `data`, `geometry`, and `model`.
- **Dual-Channel Live Updates:** `ProjectShell` subscribes to Supabase Realtime (`postgres_changes` on `public.marg_events` filtered by `project_id=eq.{id}`) for instant multi-user refresh when a background worker commits a revision or an officer confirms a finding, backed by a visibility-aware 30-second fallback poll (`if (navigator.onLine && !document.hidden)`).
- **Strict Field Isolation:** When `project.role === 'field'`, `ProjectShell` automatically hides non-field navigation groups, disables global fact search, and redirects any non-field route to `${path}/field`, keeping the mobile site UI uncluttered and enforcing client-side parity with backend `HTTP 403` RBAC restrictions.

### 3.3 Progressive Ingestion Telemetry (`DprParsingLoader`) & Multi-Stage Feedback

Because multi-thousand-page DPR extractions in `shared` mode execute asynchronously in leased background workers, silent spinning indicators erode officer trust. `Documents` (`frontend/src/review.tsx` lines 13–147) pairs XMLHttpRequest upload progress (`uploadForm`) with 2-second job-status polling (`GET /api/v1/projects/{id}/jobs/{job_id}`) to drive `DprParsingLoader` through four explicit engineering phases (`phaseForPercent()`):

| Progress Range | Operational Phase Label | User-Visible Diagnostic Detail |
| :--- | :--- | :--- |
| `0% – 34%` | `Uploading DPR package` | Byte-accurate upload transfer progress (`6 + fraction * 30%`) & package integrity verification |
| `35% – 61%` | `Reading pages, tables & drawings` | Transitions to `Processing DPR sources · pass {attempt}` while worker runs 24-page checkpointed batches |
| `62% – 83%` | `Linking corridor assets & chainages` | Normalizes chainage systems (`design` vs `existing` vs `unspecified`) and matches structure identifiers |
| `84% – 100%` | `Running cross-document checks` | Evaluates deterministic rules, assembles traceable proofs, and snaps to `100%` (`Revision {n} ready`) on completion |

If the worker reports `state === 'failed'`, `Documents` clears the progress overlay immediately and surfaces the exact backend error inside an accessible `role="alert"` notice banner rather than hanging indefinitely.

---

## 4. Three.js 3D Corridor Twin (`corridor3d.tsx`) & Spatial Engineering Visuals

### 4.1 Bridging Linear Chainage & 3D BIM Appraisal

Highway engineers think in **chainage stations (`KM 12+400`) and structural elevations**, not raw JSON tables. `frontend/src/visual/corridor3d.tsx` and `corridor3d-data.ts` transform extracted DPR facts, GeoJSON alignments, crossing appraisals, and field tasks into an interactive BIM-style Three.js corridor twin:

![Three.js 3D Corridor Twin Focusing on Bridge B-07](../assets/screenshots/05-3d-corridor-b07.png)

1. **Deterministic Equirectangular Projection & Chainage Fallback (`corridor3d-data.ts`):**
   - Projects WGS-84 `(lng, lat)` coordinates onto local metric `(X, Z)` axes centered at `(cLng, cLat)` with cosine latitude correction (`EARTH_R_LAT = 111,320 m`), normalized into a `±140`-unit world bounding box (`metersPerUnit = max(1, maxExtent / 140)`).
   - When a DPR lacks GeoJSON coordinates, it synthesizes a smooth corridor spline from sorted asset chainages (`sampleAlongPolyline`) and filters out non-spatial BOQ/take-off items (`E-01`..`12.3`) so only physical structures populate the alignment.
2. **Procedural Terrain, Multi-Layer Road Ribbon & Parametric Structures:**
   - Generates a `72×56` vertex-colored terrain mesh (`buildTerrainGeometry()`) whose deterministic elevation profile (`terrainHeightAt()`) carves realistic valleys beneath viaduct piers and rises along outer embankments.
   - Sweeps three `CatmullRomCurve3` roadway ribbons (`buildRoadRibbon()`): shoulders (`halfWidth = 5.4`), dark asphalt carriageway (`halfWidth = 3.6`, `y + 0.14`), median (`halfWidth = 0.55`, `y + 0.22`), plus red edge lines.
   - Instantiates distinct parametric 3D assemblies per `StructureKind`: **Bridges** (elevated deck + twin piers extending to ground elevation), **Underpasses** (roof slab + dual abutment walls), and **Culverts** (embedded box), crowned with beacon pins (`SphereGeometry` + stem) and wireframe selection halos.
3. **Three Governance Color Modes & Faceted Filtering:**
   - **Audit Status (`status`):** Red (`#e12d24`) for Discrepancy/Fail, Amber (`#f59e0b`) for Insufficient Evidence, Green (`#2e9e5b`) for Verified Pass, Blue (`#2563eb`) for Field Inspection, Slate (`#94a3b8`) for Neutral.
   - **Chainage System (`system`):** Visually separates `design` (`#0f766e`), `existing` (`#2563eb`), and `unspecified` (`#f59e0b`) chainage references—immediately exposing mixed-datum errors.
   - **Structure Category (`category`):** Color-codes `Bridge`, `Underpass`, `Culvert`, and `Roadway`.
4. **Interactive Measurement, Raycasting, Honest Properties & Export:**
   - Supports Orbit vs. Pan navigation, `ISO`/`TOP`/`LEFT`/`FRONT` camera presets, **Auto-Fly Along Alignment**, terrain/wireframe/label toggles, and click-to-measure **3D distance (`~ X.XX m`) or polygon area (`~ X.XX m²`)** via `THREE.Raycaster` against `surfacePickablesRef`.
   - Clicking any structure opens the floating dark **Properties** inspector showing span claims, width, active observations, field tasks, and deep links to `observations`, `data`, `crossings`, and `field`—explicitly displaying **`Not recorded`** (verified for `U-04`) whenever facts are absent rather than fabricating placeholder dimensions.
   - Includes a one-click **PNG Snapshot** exporter (`renderer.domElement.toDataURL('image/png')`).

### 4.2 Geo-Spatial, Graph & Quantitative Profile Visualizations

MARG pairs the 3D twin with three specialized analytical visualizers so every engineering discipline uses the ideal representation:

1. **MapLibre GL + deck.gl Geospatial Corridor (`frontend/src/visual/map.tsx`):** Overlays GeoJSON alignment lines and point markers on a high-contrast marine-navy vector canvas (`#153748`), topped by a GPU-accelerated `ScatterplotLayer` (`@deck.gl/mapbox`) highlighting selected assets (`radius 10 px`, `#ffaf63`) vs. corridor structures (`radius 7 px`, `#3ddfd0`) with hover tooltips and automatic `fitBounds`.
2. **Cytoscape Provenance Dependency Graph (`frontend/src/visual/graph.tsx`):** Renders directed `breadthfirst` lineage graphs (`asset -> finding -> source document`) paginated in windows of **20 observations** so dense structures remain legible and interactive without canvas clutter.

![Corridor Interactive Map and Cytoscape Evidence Graph](../assets/screenshots/09-corridor-map-graph.png)

3. **ECharts Geometry Scatter Profile (`frontend/src/visual/chart.tsx`):** Plots chainage (`km`) against normalized structural values (`m` or `%`) grouped by document role (`schedule`, `drawing`, `report`, `alignment`), using `CanvasRenderer` with built-in ECharts `aria: { enabled: true }` descriptions, paginated `/facts` fetching (`limit=200`), and an optional inline 3D width schematic (`section.tsx`).

![Geometry Profile ECharts Scatter Plot](../assets/screenshots/07-geometry-scatter.png)

### 4.3 Worked Spatial Projection & Rendering Performance Calculations

MARG's 3D Twin (`corridor3d.tsx`, `corridor3d-data.ts`) and 121-frame diorama (`landing.tsx`) balance architectural fidelity with constrained browser CPU/GPU budgets:

1. **Equirectangular Metric Projection (`projectPoints()`):**
   - Given a corridor spanning $\Delta\lambda = 0.25^\circ$ longitude and $\Delta\phi = 0.18^\circ$ latitude centered at $\phi_c = 18.75^\circ\text{ N}$ (typical NHAI Pune/Khed–Shirur corridor latitude):
     $$\cos(\phi_c) = \cos(18.75^\circ) \approx 0.94693$$
     $$\Delta X_{\text{total}} = 0.25 \times 111,320 \times 0.94693 \approx 26,353\text{ m}, \quad \Delta Z_{\text{total}} = 0.18 \times 111,320 \approx 20,038\text{ m}$$
   - Half-extent `maxExtent` $= 13,176.5\text{ m}$ maps into the fixed `targetHalfSpan = 140` Three.js world units, yielding:
     $$\text{metersPerUnit} = \max\left(1, \frac{13,176.5}{140}\right) \approx 94.12\text{ m/unit}$$
   - When an officer clicks two bridge piers separated by $1.85$ world units in Measurement Mode, `polylineLengthMeters()` recovers $1.85 \times 94.12 = 174.12\text{ m}$ directly in real-world meters, while `polygonAreaMeters()` applies the Shoelace formula scaled by $\text{metersPerUnit}^2$.
2. **Idle 3D Re-Render Elimination (`corridor3d.tsx` lines 613–664):**
   - Originally, projecting 10 floating HTML callouts inside the `requestAnimationFrame` loop (`60 Hz` / throttled `frameCount % 2 === 0` at `30 Hz`) triggered 30 full React tree reconciliations per second even when the user was not orbiting the camera.
   - By quantizing projected screen coordinates with `Math.round` and comparing concatenated string signatures (`sig !== lastCalloutSig`, `msig !== lastMeasureSig`), **stationary camera React re-renders drop from `~30/sec` to `0/sec`**, preserving smooth `OrbitControls` interaction on integrated laptop GPUs.
3. **Scroll Diorama Bandwidth Savings (`landing.tsx`):**
   - Pre-rendering 121 frames at `1280×720` WebP totals `6,426,614` bytes (`~53.1 KiB`/frame average, ranging from `6,082` B on initial `frame_0001.webp` to `90,040` B on dense viaduct `frame_0120.webp`).
   - During a full desktop scroll sweep (`1440×900`), the multi-stride priority queue (`MAX_CONCURRENT_LOADS = 6`, `±8` local window) delivers smooth forward and reverse scrubbing by loading only `44` active frames (~2.3 MiB transferred) on first pass instead of forcing upfront download of an entire multi-megabyte video container.

---

## 5. Proof-Carrying Observations & Evidence Inspection UX

MARG's core presentation differentiator is that **no discrepancy is ever presented as an ungrounded alert**. Every finding follows a governed, traceable lifecycle (`arch_12_observation_lifecycle.png`) from deterministic rule evaluation to officer sign-off.

![MARG Proof-Carrying Observation Lifecycle](../assets/diagrams/arch_12_observation_lifecycle.png)

### 5.1 Side-by-Side Proof Dialog (`review.tsx`)

Clicking **"Inspect proof"** on any observation (for example, `B-07` Schedule vs. GAD Span Reconciliation) opens a native modal `<dialog className="proof-dialog">` displaying:
- **Deterministic Calculation Trace:** Exact formula and delta (e.g., `|30 - 25| = 5 m > 0 m` tolerance for Bridge B-07).
- **Multi-Source Fact Inputs:** Direct links to every input fact's document name, role, raw text, normalized `Decimal` value, and exact locator (`Schedule row 7` vs `GAD Sheet 4`).
- **Inline Rendered PDF Page Image + Bounding Box Highlight:** Fetches the extracted PNG page crop and overlays an orange bounding box around the cited figure or table cell so officers verify visually in one glance without opening desktop PDF viewers.
- **Governed Decision Form:** Officers record `confirmed`, `rejected`, `clarification_requested`, or `resolved` decisions alongside optional severity overrides and mandatory written justification (`minLength`), creating an immutable versioned history entry and audit event.

![Bridge B-07 Proof Dialog with PDF Crop Highlight](../assets/screenshots/03-b07-proof-dialog-pdf.png)

### 5.2 Evidence Inspector & Revision Lineage Views

- **Evidence Inspector (`review.tsx`):** Allows officers to audit every source's extracted blocks, filter specifically for `unresolved` coverage flags (`unmapped columns`, `embedded image`, `unassigned visual region`, `OCR candidate`), toggle inline `460×650` PNG page previews, and manually assign or dismiss flagged regions.
- **Revisions Lineage (`modules.tsx`):** Visualizes how uploading a corrected drawing (`revised-gad.csv` or `corrected-drawing.pdf`) advances `Revision 1` -> `Revision 2`, isolating the exact subset of checks whose outcome changed (`7` changed checks in the Western Bypass browser test; `1/5` changed checks in `test_officer_pdf_review_acceptance`).

![Source Evidence Inspector with Page Preview](../assets/screenshots/11-evidence-inspector.png)

![Revisions Lineage View](../assets/screenshots/10-revisions-lineage.png)

### 5.3 Crossing Appraisal & Commercial Draft Presentation (`crossings.tsx`)

Grade-separated crossings (VUPs, LVUPs, PUPs, and flyovers) frequently trigger scope creep or omissions between public consultation commitments, Structure Schedules, GAD drawings, and BOQ abstracts. MARG's **Crossing Appraisal** module (`frontend/src/crossings.tsx`) renders a unified 10-slot provenance dossier (`request`, `decision`, `mapping`, `schedule`, `drawing`, `takeoff`, `boq`, `omission`, `exclusion`, `response`) per crossing case (`U-04`, `U-09`, `U-11`):
- **Vector SVG Witness-Line Preview (`Drawing` component):** When an officer selects a `generic.dimension candidate` extracted from a CAD/vector PDF (`dimensions.py`), `Picker` fetches the geometric segment coordinates (`line: [x1, y1, x2, y2]`, `label`, `context`) and renders an inline `<svg role="img">` vector diagram highlighting the dimension bar (`#087e83`) and circular endpoints against muted context lines (`#8297a3`).
- **Live Commercial Draft Preview (`POST /crossings/{case_id}/preview`):** Without mutating committed BOQ state, officers can preview the cost impact of candidate concrete/earthwork dimensions (`₹144,000` verified in the Western Bypass `U-04` browser audit) alongside direct provenance links back to `.../evidence?source=...&block=...`.
- **Cost & BOQ Discrepancy Table (`Cost` in `modules.tsx`):** Surfaces exact arithmetic mismatches with `Decimal` precision (e.g., `E-02` `₹15,000` discrepancy) together with explicit coverage counters (`received`, `evaluated`, `insufficient`, `arithmetic active/inactive`).

---

## 6. Accessibility, Motion Safety & Mobile `390×844` Field Ergonomics

### 6.1 `prefers-reduced-motion` & Assistive Compliance

MARG enforces rigorous motion safety and WCAG-aligned keyboard/screen-reader semantics across both marketing pages and the operational workspace:
- **Workspace-Wide Motion Toggle (`app.tsx`):** Wraps the entire console in `<MotionConfig reducedMotion={reduced ? 'always' : 'user'}>` controlled by a persistent topbar toggle (`Motion auto` / `Motion off`, stored in `localStorage.getItem('marg-motion')`) that also applies `.reduce-motion` CSS overrides.
- **OS `prefers-reduced-motion` Synchronization:** Checked natively inside `landing.tsx` (`stepAnimation()` snaps directly to `targetFrameRef.current` with zero easing frames), `overview.tsx` (`RouteCanvas` initializes `progress.t = 1`, skipping GSAP draw-in tweens), `chart.tsx` (sets ECharts `animation: false`), `corridor3d.tsx` (disables `OrbitControls` damping and blocks `flyAlong` camera motion), and `styles.css` (`@media (prefers-reduced-motion: reduce)`).
- **Semantic Landmarks & Live Regions:** Provides a `"Skip to workspace"` link (`#main`), `aria-pressed` states on filter/toggle buttons, `role="alert"` and `role="status"` on `useAction()` feedback notices, `role="img"` + descriptive `aria-label` attributes on `<canvas>`/`<div>` visualizations, and ECharts `aria: { enabled: true }`.

### 6.2 Mobile `390×844` Ergonomics & Offline-First Field PWA (`field.tsx`, `offline.ts`)

Field engineers inspecting remote highway culverts and bridge piers often operate on `390×844` smartphones with intermittent 3G/4G coverage. MARG's mobile interface is purpose-built and browser-verified for this environment:
- **Responsive Mobile Header & Zero-Overflow Layout:** Verified at `390×844` in headless Chromium (`07_FRONTEND_UI_AUDIT.md`, `08_ANIMATION_AUDIT.md`) with a **`25.34 px` clean gap** between the floating brand mark and navigation pill and zero horizontal page overflow (`375.2 px <= 390 px`).
- **Offline Task Caching & Capture Outbox (`frontend/src/lib/offline.ts`):** Uses IndexedDB (`marg-field` v2) with `user` and `['user', 'project']` compound indexes to cache assigned tasks locally (`tasks` store) and queue site inspection photos (`captures` store) with GPS coordinates, horizontal accuracy (`±m`), ISO timestamps, and explicit field consent (`consent=true`), bounded to **12 queued captures / 48 MiB total** (and 24 MiB max per photo) with automatic background synchronization on the browser `online` event.

![Mobile 390x844 Field Evidence Capture Interface](../assets/screenshots/08-field-mobile.png)

### 6.3 End-to-End Chromium Verification & Presentation Failure-Mode Matrix

Every public route and all 15 workspace views were verified in live headless Chromium (`1440×900` desktop and `390×844` mobile) against the production Next.js `16.5.0` static export wired to shared FastAPI + Supabase Auth (`docs/audit/07_FRONTEND_UI_AUDIT.md`):

| Route | Viewports Verified | Interactive Controls & Visual Output Verified | Console / Network Errors |
| :--- | :--- | :--- | :--- |
| `/` | `1440×900`, `390×844` | 121-frame WebP scroll scrub (`3780 px` track), mission carousel, `25.34 px` clean mobile header gap | `0` errors |
| `/about`, `/working` | `1440×900`, `390×844` | 3 quality pillar tabs + 6 operational stage tabs (`aria-selected`) | `0` errors |
| `/projects` | `1440×900`, `390×844` | Supabase Auth login, synthetic `Western Bypass Audit` project card + SVG banners | `0` errors |
| `.../overview` | `1440×900` | KPI cards (`9`, `11`, `3`, `1`), GSAP `RouteCanvas` schematic, coverage diagnostics, active findings | `0` errors |
| `.../documents` | `1440×900` | Replaced `GAD Bridge Register.pdf` with `revised-gad.csv`, job poll -> Revision 2 | `0` errors |
| `.../corridor` | `1440×900` | Schematic, MapLibre + deck.gl `ScatterplotLayer`, B-07 Cytoscape evidence graph | `0` errors |
| `.../model` | `1440×900` | Three.js 3D twin (`ISO`/`TOP`/`LEFT`/`FRONT`), filters, Properties panel (`Not recorded` on `U-04`) | `0` errors |
| `.../crossings` | `1440×900` | `U-04`/`U-09`/`U-11` dossiers, `U-04` vector SVG dimension preview, commercial preview (`₹144,000`) | `0` errors |
| `.../data` | `1440×900` | `159` facts paginated 50/page; `B-07` query filtered cleanly to 2 records | `0` errors |
| `.../geometry` | `1440×900` | ECharts scatter (`span_m`, `width_m`), 3D width schematic toggle | `0` errors |
| `.../cost` | `1440×900` | 4 BOQ checks (`E-01`, `E-02` fail `₹15,000` diff, `E-03`, `12.3`) | `0` errors |
| `.../observations` | `1440×900` | `<dialog>` proof drawer, trace `5 m`, PDF page image + orange bbox, `Confirmed` decision | `0` errors |
| `.../evidence` | `1440×900` | 9 sources, inline `460×650` PNG page preview toggle | `0` errors |
| `.../rules` | `1440×900` | 3 active rules, hybrid clause library search | `0` errors |
| `.../revisions` | `1440×900` | Revision 1 (`27` checks) -> Revision 2 (`7` changed checks) | `0` errors |
| `.../reports` | `1440×900` | Appraisal pack filters & `review-r{n}.json` / `facts-r{n}.csv` downloads | `0` errors |
| `.../admin` | `1440×900` | Owner member list, DuckDB summary, append-only `marg.audit` event timeline | `0` errors |
| `.../field` | `1440×900`, `390×844` | Task assignment, `site-photo.png` upload, consent, photo preview, `Verified` review | `0` errors |

#### Presentation & Client Resilience Failure-Mode Matrix

| Failure Mode | Frontend Component | Graceful Fallback / Guardrail |
| :--- | :--- | :--- |
| **WebGL context unavailable / blocked** | `corridor3d.tsx`, `section.tsx`, `map.tsx` | `try/catch` around `THREE.WebGLRenderer` / `Map` renders accessible fallback guidance directing users to the 2D `RouteCanvas` schematic and Chainage Register |
| **Network loss during mobile field capture** | `field.tsx`, `offline.ts` | Queues photo + GPS metadata in IndexedDB `marg-field` v2 (up to `12` captures / `48 MiB`), caches assigned tasks for offline display, auto-syncs on `window` `'online'` event |
| **Missing GPS coordinates on DPR alignment** | `overview.tsx`, `corridor3d-data.ts` | `RouteCanvas` switches cleanly to a labelled linear chainage schematic (`KM X+YYY`); `buildCorridorSceneData` synthesizes a sorted-chainage spline |
| **Missing `span_m` or `width_m` facts in 3D twin** | `corridor3d.tsx` | Properties inspector explicitly prints **`Not recorded`** rather than fabricating placeholder engineering dimensions |
| **OS or user reduced-motion preference** | `app.tsx`, `landing.tsx`, `chart.tsx`, `overview.tsx` | Disables Framer/Motion animations, snaps 121-frame diorama immediately, disables GSAP/ECharts/OrbitControls damping and 3D fly-along |
| **Stale browser session / user sign-out on shared device** | `app.tsx` (`ConsoleRoutes`) | Prompts before discarding queued offline captures; `clearOffline()` wipes `captures` and `tasks` IndexedDB stores on `SIGNED_OUT` |

---

## 7. Archival Exports, Frontend Build Footprint & Documentation Suite

### 7.1 Export Governance (`csv_safe` & JSON Review Pack)

MARG ensures appraisal outcomes survive beyond the web UI via two deterministic export artifacts (`GET /api/v1/projects/{project_id}/exports/{kind}`):
1. **Facts Register (`facts-r{revision}.csv`):** UTF-8-SIG CSV containing `revision`, `key`, `raw`, `value`, `unit`, `status`, `asset`, `source_name`, `source`, and `locator`. Every field passes through `csv_safe()` (`backend/marg/api.py` lines 948–950), escaping leading `=`, `+`, `-`, or `@` characters with a leading single quote (`'`) to prevent spreadsheet formula-injection attacks.
2. **Revision Appraisal Review Pack (`review-r{revision}.json`):** Self-contained JSON dossier filtered by `severity`, `state`, and `asset`, bundling project metadata, active/historical `sources`, filtered `observations` (with full decision audit trail), and all deterministic `checks`.

### 7.2 Production Build & Dependency Hygiene (`11_PERFORMANCE_BENCHMARKS.md`)

| Metric | Verified Measurement | Verification Tool / Command |
| :--- | :--- | :--- |
| **Turbopack Compilation** | `874 ms` | `npm run build` (Next.js `16.5.0`) |
| **TypeScript Type Check** | `3.5 s` (0 errors) | `npm run build` |
| **Static Site Export** | `174 ms` (`frontend/out/`) | `npm run build` |
| **Production Chunk Footprint** | `34` static JS/CSS files totaling `4,750,716` bytes (`~4.53 MiB`) | `frontend/out/_next/static/` |
| **Landing Frame Sequence** | `121` WebP frames (`1280×720`), `6,426,614` bytes (`~6.13 MiB`) | `frontend/public/frames/` |
| **Production Dependency Audit** | **`0` vulnerabilities** (`info: 0, low: 0, moderate: 0, high: 0, critical: 0`) | `npm audit --omit=dev --json` |
| **Secret Leakage Scan** | `0` server secrets (no Gemini, Service Role, or DB keys in `src/` or `out/`) | `10_SECURITY_AUDIT.md` |

### 7.3 Comprehensive Documentation Traceability Corpus

MARG's presentation is reinforced by a complete, audit-verified engineering documentation set spanning product specification, service contracts, testing kits, and independent verification logs:
- **Product Requirements & Architecture (`MARG_PRD.md`, `MARG_Complete_Service_Specifications.md`, `docs/DELIVERY.md`):** Formalizes all 14 services (`S01`–`S14`), 41 engineering rule families (`docs/engineering-rule-catalogue.csv`), and user guarantees (`G1`–`G5`).
- **17 Evidence-Backed Audit Reports (`docs/audit/00`–`17`):** Independently document service health, requirement traceability, PostgreSQL/RLS isolation, API tests, AI isolation, desktop/mobile UI verification, animation profiling, security controls, benchmarks, bug fixes, and final hackathon evaluation.

### 7.4 Evaluator Testing Kit & Ground-Truth Traceability (`Sample_DPR_NH48E_Master.pdf`)

To enable NHAI Hackathon evaluators to audit MARG against realistic multi-volume highway submissions without proprietary third-party data restrictions, the dossier includes a deterministic synthetic DPR generator and ground-truth verification kit under `docs/hackathon-dossier/06_evaluator_testing_kit/`:
- **Reproducible 7-Volume NH-48E Master DPR (`generator/run_all.py`, `seed=20261206`):** Generates `Sample_DPR_NH48E_Master.pdf` spanning **`1,608` pages** across 7 realistic engineering volumes (`Vol I`: 70p, `Vol II`: 200p, `Vol III`: 166p, `Vol IV`: 508p, `Vol V`: 237p, `Vol VI`: 319p, `Vol VII`: 108p) with **`0` sparse/one-liner pages** (`<120` body chars = `0`).
- **Ground-Truth Answer Key (`Ground_Truth_Answer_Key_NH48E.xlsx` & `expected_nh48e_summary.json`):** Documents **`103` seeded engineering defects** across severity tiers (**`19` Critical**, **`69` Major**, **`11` Minor**, **`4` Advisory**) with **`0` unmatched locations**, enabling automated precision/recall auditing across multi-volume PDFs, schedules, GADs, and BOQ abstracts.
- **Officer Acceptance Fixture Suite (`fixtures/officer-review/labels.json`):** Paired with `evaluate_parsing.py`, verifies `100%` precision and recall on native PDFs (`sample_gad.pdf` `6/6` in `0.141 s`, `schedule.pdf` `2/2` in `0.251 s`, `drawing.pdf` `1/1` in `0.120 s`, `corrected-drawing.pdf` `1/1` in `0.135 s`) and **`0` unflagged misses** on mixed and scanned documents (`mixed-report.pdf` `2.902 s`, `scanned-drawing.pdf` `21.212 s`).

| Documentation Artifact | Target Audience | Verified Scope & Grounding |
| :--- | :--- | :--- |
| `MARG_PRD.md` & `MARG_Complete_Service_Specifications.md` | NHAI Technical Committee & System Architects | Complete `S01`–`S14` service specifications, `G1`–`G5` guarantees, rubric mapping |
| `docs/engineering-rule-catalogue.csv` | Bridge, Highway & Cost Domain Experts | All `41` deterministic rule families (`B01`–`B10`, `G01`–`G07`, `S01`–`S04`, `X01`–`X10`, `C01`–`C06`, `A01`–`A04`) |
| `docs/audit/00`–`17` | Independent Verification & Security Auditors | Live PostgreSQL/RLS checks, 47/47 `pytest` logs, Chromium desktop + mobile UI/animation/security audits |
| `docs/hackathon-dossier/01`–`04` | Hackathon Jury & Deployment Engineers | Criterion-aligned Project Reports & Functioning Manuals with architecture diagrams & screenshots |
| `docs/hackathon-dossier/06_evaluator_testing_kit/` | Evaluators & QA Teams | `1,608`-page `Sample_DPR_NH48E_Master.pdf` (`103` defects) + `Ground_Truth_Answer_Key_NH48E.xlsx` |

---

## 8. Technical Readiness Matrix & Known Boundaries

![MARG Frontend SPA and 3D Digital Twin Architecture](../assets/diagrams/arch_07_frontend_spa_3d_twin.png)

Every claim in this dossier aligns strictly with capabilities verified in code, live Supabase/Ollama/Gemini services, and browser/regression testing (`docs/audit/14_HACKATHON_EVALUATION.md`):

| Criterion | Rubric Weight | Verified Strengths | Open Qualification & Expansion Scope |
| :--- | :---: | :--- | :--- |
| **01 · Innovation** | 30 | Proof-carrying observations, `Decimal` arithmetic + `insufficient_evidence` abstention, chainage system isolation, vector dimension extraction + commercial preview, incremental revision fingerprinting | `S04` CAD limited to horizontal witness-line PDFs + DXF; `S08` minimum rules gated; `S07` ready for authorized IRC/MoRTH corpus |
| **02 · Feasibility** | 30 | Dual SQLite + live Supabase (Auth, RLS, Storage, PostGIS, pgvector, Realtime), leased worker + reclaim, 47/47 `pytest` pass, 1,614-page NH-999 run, Chromium desktop + mobile checks | Image-only scan auto-recall is `0%` (routed cleanly to manual review); physical HTTPS smartphone GPS test & non-synthetic NHAI DPR corpus pending |
| **03 · Scalability & Sustainability** | 20 | 24-page checkpointed batching (`80.94 MiB` peak heap on 1,614p), `0.173 s` revision reuse, zero-LLM core, Docker/Render/Cloudflare portability | Full-state JSON serialization on `workspaces.state`, per-request `/auth/v1/user` RTT, Ollama VPC reachability for embeddings |
| **04 · Presentation & Documentation** | 20 | Governance command-center UI, 121-frame WebP landing diorama, `25.34 px` clean mobile header gap, Three.js/MapLibre/deck.gl/ECharts/Cytoscape visuals, 14 service specs + 17 audit reports + 20-doc PDF dossier (`>= 20` pages each) | Optional physical smartphone capture video & live public HTTPS Playwright walkthrough recording |

### 8.1 UI & Presentation Defects Discovered and Fixed Prior to Submission

Transparent documentation of defects caught and resolved during pre-submission Chromium auditing demonstrates engineering maturity:
1. **Mobile (`390×844`) Floating Header Overlap (`landing.css`):** `.marg-nav-pill` overlapped `"MARG"` by `22.38 px`; fixed responsive pill sizing and padding, re-verified at `390×844` with **`25.34 px` clear gap**.
2. **Fabricated Fallback Dimensions in 3D Properties (`corridor3d.tsx`):** Structures missing `span_m`/`width_m` facts previously rendered default dimensions (`16 m`, `12 m`); fixed to report **`Not recorded`** explicitly (verified on `U-04`).
3. **3D Corridor Idle Re-render Loop (`corridor3d.tsx`):** Eliminated ~30fps redundant React state updates on stationary cameras by diffing rounded screen callout signatures before calling `setCallouts` / `setMeasureScreen`.
4. **Chainage-Only Schematic Fallback (`overview.tsx`):** Added linear chainage rendering to `RouteCanvas` when a DPR supplies chainage assets without GeoJSON/lat-lon coordinates.
5. **Client Banner Pre-Validation (`app.tsx`):** Enforced 5 MiB and SVG/PNG/JPEG MIME checks prior to `POST /projects` so invalid banners fail cleanly before project creation.

---

## 9. Presentation & Documentation Roadmap

1. **Pre-Demo Jury Readiness:** Record a 3-minute end-to-end field capture walkthrough on a physical HTTPS smartphone connected to `https://marg.24070579.workers.dev/`, demonstrating live GPS geofence validation and real-time `marg_events` dashboard updates.
2. **Interactive PDF/CAD Overlay Viewer Enhancement:** Extend the `evidence` and `observations` `<dialog>` drawer with synchronized zoom/pan vector PDF rendering so officers can inspect dense multi-span GAD sheets directly inside the browser drawer without downloading originals.
3. **Signed Appraisal Certificate Export:** Complement `review-r{n}.json` and `facts-r{n}.csv` with a deterministic HTML-to-PDF printable Appraisal Certificate summarizing confirmed/resolved findings, officer justifications, and immutable `marg.audit` sequence hashes for statutory NHAI committee sign-off.

---

## 10. Conclusion

MARG elevates highway DPR appraisal from fragmented PDF hunting into an **evidence-first visual governance command center**. By uniting a **121-frame WebP scroll narrative**, a **15-view lazy-chunked Next.js 16 SPA**, a **Three.js 3D Corridor Twin** backed by **MapLibre/deck.gl, ECharts, and Cytoscape**, **proof-carrying `<dialog>` inspections**, **offline mobile field capture**, and **`0`-vulnerability static edge hosting**, MARG ensures every engineering discrepancy is immediately visible, mathematically verifiable, and institutionally defensible.
