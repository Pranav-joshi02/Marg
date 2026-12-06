# MARG — Presentation & Documentation Functioning Documentation (Frontend, Visualization & UX Engineering Manual)

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**System:** Multi-source Audit & Road Governance (MARG)  
**Criterion:** 04 — Presentation & Documentation (Frontend & Visualization Reference)  
**Live Deployment:** `https://marg.24070579.workers.dev/`  
**Scope:** Next.js `16.5.0` static SPA shell (`app.tsx`), 121-frame WebP scroll diorama (`landing.tsx`), Three.js 3D Corridor Twin (`corridor3d.tsx`, `corridor3d-data.ts`), MapLibre + deck.gl (`map.tsx`), ECharts (`chart.tsx`), Cytoscape (`graph.tsx`), GSAP `RouteCanvas` (`overview.tsx`), Crossing SVG & Proof Drawer (`crossings.tsx`, `review.tsx`), IndexedDB Field PWA (`field.tsx`, `offline.ts`), Exports (`api.py`), Accessibility (`prefers-reduced-motion`, `390×844`), and Static Edge Delivery (`wrangler.jsonc`, `nginx.conf`).

---

## 1. Static Next.js 16 SPA & 15-View Governance Shell (`frontend/src/app.tsx`)

MARG compiles as a zero-SSR static bundle (`Next.js 16.5.0`, Turbopack `874 ms`, TypeScript `3.5 s`, static export `174 ms`, `34` output chunks totaling `4,750,716` bytes / `~4.53 MiB`) deployed behind Cloudflare Workers (`frontend/wrangler.jsonc`) or Nginx (`frontend/nginx.conf`), with client-side navigation managed by React Router DOM.

![MARG Frontend SPA and 3D Corridor Twin Architecture](../assets/diagrams/arch_07_frontend_spa_3d_twin.png)

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

### 1.1 Route Topology & Lazy Visualization Code-Splitting

`App()` (`frontend/src/app.tsx` lines 292–299) partitions public narrative routes from authenticated governance routes:
- **Public Narrative Routes:** `/` (`LandingPage`), `/about` (`AboutPage`), `/working` (`WorkingPage`) wrapped in `MarketingChrome`.
- **Console Routes (`ConsoleRoutes`):** `/projects` (`ProjectList` console mode), `/field` (`ProjectList` field-only mode), and `/projects/:id/:view?` (`Shell` -> `ProjectShell`).

Inside `ProjectShell`, the 15 workspace views map statically to modular views while heavy graphics engines (`map.tsx`, `chart.tsx`, `graph.tsx`, `section.tsx`, `corridor3d.tsx`) are lazy-imported via `React.lazy()` (`frontend/src/modules.tsx` lines 10–14) so initial dashboard load avoids downloading Three.js, MapLibre, ECharts, or Cytoscape until requested:

```tsx
const MapView = lazy(() => import('./visual/map'))
const Chart = lazy(() => import('./visual/chart'))
const EvidenceGraph = lazy(() => import('./visual/graph'))
const SectionScene = lazy(() => import('./visual/section'))
const Corridor3D = lazy(() => import('./visual/corridor3d'))

const views = {
  overview: Overview, crossings: Crossings, documents: Documents,
  corridor: Corridor, model: Model3D, data: Facts,
  geometry: Geometry, cost: Cost, observations: Observations,
  evidence: Evidence, rules: Rules, revisions: Revisions,
  field: FieldWorkspace, reports: Reports, admin: Admin,
}
```

### 1.2 Session Lifecycle, Offline Fallback & Realtime Synchronization

`ConsoleRoutes` and `ProjectShell` (`app.tsx` lines 180–289) handle dual-mode authentication and live updates cleanly:
1. **Supabase Auth vs. Local Mode:** When `supabase` is `undefined` (`MARG_MODE=local`), `ready` initializes `true` and `user` defaults to `'local-reviewer'`. In `shared` mode, `supabase.auth.onAuthStateChange` manages JWT sessions, presents `Login` (email/password or `POST /api/v1/auth/demo-session`) on `401`, and wipes IndexedDB offline queues (`clearOffline()`) upon `SIGNED_OUT` after warning if pending captures exist.
2. **Summary Payload Optimization (`Shell`):** Keys `ProjectShell` on `${id}:${summary}` where `summary = view === 'overview' || view === 'observations'`, requesting `/projects/${id}?summary=true` on overview/observations so large DPR workspaces defer full `/facts` loading until `data`, `geometry`, or `model` is opened.
3. **Offline Graceful Degradation (`reload()`):** If `request()` throws a network error (not `ApiError`), `ProjectShell` queries `cachedTasks(user)` from IndexedDB and populates a read-accessible offline project shell (`"Offline. Showing the last saved task list."`).
4. **Supabase Realtime + Visibility Polling:**
   ```tsx
   const interval = window.setInterval(() => {
     if (navigator.onLine && !document.hidden) void reload()
   }, 30000)
   const channel = supabase?.channel(`marg:${id}`)
     .on('postgres_changes', {
       event: 'INSERT', schema: 'public', table: 'marg_events', filter: `project_id=eq.${id}`,
     }, () => { void reload() })
     .subscribe()
   ```
5. **Role-Scoped UI Isolation:** When `project.role === 'field'`, `ProjectShell` hides Workspace/Governance sidebar groups, suppresses global search, and redirects non-`field` views via `<Navigate to={`${path}/field`} replace />`. The `Administration` nav item is hidden unless `['owner', 'officer', 'auditor'].includes(project.role)`.

![MARG Workspace Overview Dashboard](../assets/screenshots/02-overview-dashboard.png)

### 1.3 Client Transport, Bearer Auth Injection & `uploadForm()` (`frontend/src/lib/api.ts`)

All frontend HTTP communication routes through `frontend/src/lib/api.ts` (`request`, `raw`, `post`, `uploadForm`, `download`), enforcing consistent auth headers, error normalization (`ApiError`), and transparent proxy fallback during static SPA preview:

1. **Supabase Client Gate (`api.ts` lines 3–6):**
   ```ts
   const url = process.env.NEXT_PUBLIC_SUPABASE_URL
   const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
   const presentation = process.env.NEXT_PUBLIC_PRESENTATION_MODE === '1'
   export const supabase = !presentation && url && key ? createClient(url, key) : null
   ```
   When `NEXT_PUBLIC_PRESENTATION_MODE === '1'` or Supabase env variables are absent, `supabase` evaluates to `null`, bypassing client-side auth flows cleanly for local/presentation deployments.
2. **Transparent Preview Fallback (`localApiFallback()`):** When running the static export via `npx serve -s out -l 5173` on `localhost:5173` or `127.0.0.1:5173` without an Nginx `/api/` reverse proxy, `raw()` and `uploadForm()` detect HTML `index.html` fallback responses (`contentType.includes('text/html')`) or `5xx` errors and automatically retry directly against `http://${hostname}:8000/api/v1${path}`.
3. **Byte-Accurate Multipart Progress (`uploadForm()`):** Uses `XMLHttpRequest` (`sendXhr()`) rather than `fetch()` so `xhr.upload.onprogress` feeds exact upload transfer fractions (`0.0..1.0`) into `DprParsingLoader` during multi-megabyte DPR submissions.
4. **Blob Download Lifecycle (`download()`):** Fetches authenticated binary responses via `raw(path)`, constructs a temporary `URL.createObjectURL(blob)`, triggers an `<a download>` click, and schedules `URL.revokeObjectURL(url)` after `20,000 ms` to avoid premature revocation on slow browsers.

### 1.4 Project Banner Hashing, Authenticated Blob Rendering & XSS/CSP Guardrails

`frontend/src/components/project-banner.tsx` guarantees visually distinct corridor cards without server-side image generation overhead or SVG XSS exposure:
- **Deterministic Preset Hashing (`fallbackBanner(projectId)`):** Computes a polynomial rolling hash (`hash = (hash * 31 + charCode) >>> 0`) across `projectId` modulo 6 curated civil-engineering presets (`civil-dome.svg`, `crane-mixer.svg`, `engineering-desk.svg`, `skyline-airlift.svg`, `blueprint-site.svg`, `drafting-tools.svg`).
- **Authenticated Custom Banner Loading (`ProjectBannerArt`):** If `banner` begins with `/projects/` (indicating an uploaded custom asset stored in `marg-private`), `ProjectBannerArt` fetches the binary via `raw(resolved, { signal })` with the user's Bearer JWT, creates a scoped `objectUrl`, revokes it on unmount, and falls back gracefully to `fallbackBanner(projectId)` on error.
- **Server-Side SVG Sanitization & CSP (`api.py` lines 268–317):** Rejects banners > 5 MiB (`HTTP 413`), verifies raster images with Pillow `image.verify()`, rejects non-UTF-8 or dangerous SVG substrings (`<script`, `javascript:`, `onload=`, `onerror=`, `<foreignobject`), and serves `/projects/{id}/banner` with `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'`.

---

## 2. 121-Frame Scroll-Driven Isometric Landing Diorama (`frontend/src/landing.tsx`)

The landing sequence transforms scroll depth across `.cinema-track` (`3780 px` desktop scroll track) into continuous inspection of a 121-frame isometric highway construction sequence (`frame_0001.webp` through `frame_0121.webp`, `1280×720`, `6,426,614` bytes total).

![MARG 121-Frame Scroll-Driven Landing Diorama](../assets/screenshots/01-landing-diorama-scroll.png)

### 2.1 Multi-Stride Progressive Loader & Priority Windowing

To prevent network waterfall congestion while ensuring instant first paint and stutter-free scrubbing (`landing.tsx` lines 10–28, 353–430):
- **`PRELOAD_ORDER` Generation:** Seeds `[0, 120]`, then appends indices in decreasing power-of-two strides `[16, 8, 4, 2, 1]` so coarse keyframes across the entire 121-frame timeline load before dense adjacent frames.
- **Bounded Queue (`MAX_CONCURRENT_LOADS = 6`):** `pump()` enforces `pending.size < 6`. Whenever scroll moves to `desired`, `pump()` first enqueues the `localWindow` (`desired`, `desired ± 1`, ..., `desired ± 8`) before advancing `preloadCursor` along `PRELOAD_ORDER`.
- **Async Off-Main-Thread Decode:** Each `HTMLImageElement` sets `image.decoding = 'async'` and invokes `image.decode()` before committing into `framesRef.current[index]` and triggering immediate redraw if `Math.abs(index - currentFrameRef.current) <= 2`.

### 2.2 Exponential Frame Smoothing & Sub-Frame `globalAlpha` Blending

`stepAnimation(timestamp)` (`landing.tsx` lines 317–344) decouples noisy wheel/touch scroll events from 60fps canvas rendering:

```tsx
const dt = Math.min(Math.max((timestamp - prevTime) / 1000, 0.001), 0.05)
const smoothing = 1 - Math.exp(-13 * dt)
currentFrameRef.current = current + diff * smoothing
```

- **Time-Constant Smoothing:** The exponential decay factor $1 - e^{-13 \Delta t}$ settles smoothly across 60 Hz, 120 Hz, and variable-refresh displays without frame-rate dependence, stopping the `requestAnimationFrame` loop automatically when `Math.abs(diff) < 0.015`.
- **Reduced Motion Short-Circuit:** If `window.matchMedia('(prefers-reduced-motion: reduce)').matches` is `true`, `currentFrameRef.current` snaps immediately to `targetFrameRef.current` with zero interpolation frames.
- **Sub-Frame Optical Cross-Fade & Draw Deduplication (`drawFrame()`):**
  - Quantizes fractional frame offsets (`frac = clamped - baseIdx`) and blends `baseImg` + `nextImg` via `ctx.globalAlpha = frac` when `0.04 < frac < 0.96`.
  - Computes `drawKey` (`baseIdx * 100 + Math.round(frac * 20)` when blending, `roundedIdx * 100` otherwise) and skips redundant canvas repaints when `drawKey === lastDrawnKeyRef.current`.
  - Falls back to `findNearestLoaded(roundedIdx)` if a target frame is still in flight, eliminating blank/white canvas flashes during rapid scrollbar drags.
- **Responsive Cover vs. Contain Scaling & Radial Vignette:**
  - Uses `coverScale` on desktop aspect ratios (`1.25 <= viewAspect <= 2.05`) and `containScale * 0.98` on narrow/mobile viewports (`390×844`) over `#e8e7de` studio background, adding a soft radial gradient edge blend whenever `Math.abs(viewAspect - imgAspect) > 0.08`.
- **Intro Typography Fade:** `updateIntroOpacity()` fades `.cinema-intro-note` linearly across frames `2..12` (`clamp(1 - (frameFloat - 2) / 10, 0, 1)`) with GPU-composited `translate3d(0, (1 - fade) * -20px, 0)`.

### 2.3 Worked Scroll-to-Frame Mapping & Preload Scheduling Math

The scroll synchronization handler (`onScroll`, `landing.tsx` lines 460–468) maps DOM scroll position into continuous frame indices:

```tsx
const rect = track.getBoundingClientRect()
const scrollable = Math.max(1, track.offsetHeight - window.innerHeight)
const progress = clamp(-rect.top / scrollable, 0, 1)
targetFrameRef.current = progress * (TOTAL_FRAMES - 1)  // [0 .. 120]
```

1. **Desktop Scroll Calibration (`1440×900`):** With `.cinema-track` measured at `3780 px` height and `window.innerHeight = 900 px`, `scrollable = 2880 px`, corresponding to **`24.0 px` of vertical scroll per frame** (`2880 / 120`).
2. **Exponential Smoothing Convergence:** With `smoothing = 1 - Math.exp(-13 * dt)` at `60 Hz` (`dt = 1/60 ≈ 0.01667 s`), each frame advances `1 - e^{-0.2167} ≈ 19.48%` of the remaining delta, reaching `< 0.5%` residual error within ~`24` frames (`~400 ms`) while stopping `requestAnimationFrame` cleanly whenever `Math.abs(diff) < 0.015`.
3. **High-DPI Canvas Scaling:** `syncSize()` caps `dpr = Math.min(window.devicePixelRatio || 1, 2)` and scales the backing bitmap (`pw = Math.round(rect.width * dpr)`, `ph = Math.round(rect.height * dpr)`), capping GPU fill-rate on 3x mobile displays (`390×844`) to 2x while preserving crisp vector-like edge rendering (`imageSmoothingQuality = 'high'`).

---

## 3. Three.js 3D Corridor Twin Internals (`corridor3d.tsx` & `corridor3d-data.ts`)

`Corridor3D` provides an interactive BIM-style 3D inspection environment accessible both embedded inside `Corridor` (`/corridor?mode=3d`) and full-screen via `Model3D` (`/model`).

![Three.js 3D Corridor Twin Focusing on Bridge B-07](../assets/screenshots/05-3d-corridor-b07.png)

### 3.1 Data Transformation & Equirectangular Projection (`corridor3d-data.ts`)

On mount or revision change, `Corridor3D` paginates `/facts?limit=200&offset=...` up to `2,000` facts and fetches `/crossings?summary=true`, passing `(project, facts, crossings)` into `buildCorridorSceneData()`:
1. **Metric Local Projection (`projectPoints()`):**
   - Computes centroid `(cLng, cLat)` across all GeoJSON `LineString`/`MultiLineString` vertices and located assets.
   - Scales longitude degrees by `EARTH_R_LAT * Math.cos(cLat * Math.PI / 180)` (`EARTH_R_LAT = 111,320 m`) and latitude degrees by `-EARTH_R_LAT` (mapping north to `-Z` in Three.js right-handed coordinates).
   - Normalizes half-extent `maxExtent` onto `targetHalfSpan = 140` world units (`metersPerUnit = Math.max(1, maxExtent / 140)`).
2. **Linear Chainage & Non-Spatial BOQ Filtering (`corridor3d-data.ts` lines 238–272):**
   - Excludes non-spatial BOQ/take-off items lacking chainage, GPS point, or crossing match so `E-01`..`12.3` cost rows do not clutter the 3D roadway.
   - If GeoJSON alignment lines are absent, synthesizes a world polyline from sorted asset coordinates or deterministic spline fallback (`sampleAlongPolyline()`), computing tangential structure yaw (`Math.atan2(dx, dz)`).
3. **Audit Tone Precedence (`resolveTone()`):**
   - `'fail'` (active observation or failed check) > `'field'` (unverified field task) > `'partial'` (`insufficient_evidence`) > `'pass'` > `'neutral'`.

### 3.2 Procedural Terrain, Multi-Layer Roadway & Structure Geometry (`corridor3d.tsx`)

1. **Vertex-Colored Valley/Ridge Terrain (`buildTerrainGeometry()`):** Constructs a `360×280` `PlaneGeometry(360, 280, 72, 56)` rotated onto XZ, evaluates `terrainHeightAt(x, z, centerline)` per vertex to depress river/cross-drainage valleys under bridges while elevating outer embankments, interpolates vertex colors across `#cfd5d9` -> `#dfe3e6` -> `#edf0f2`, and recomputes vertex normals.
2. **Swept Catmull-Rom Road Ribbons (`buildRoadRibbon()`):** Samples `110` steps along `THREE.CatmullRomCurve3`, computes lateral normal vectors (`up × tangent`), and builds triangle-indexed meshes for shoulders (`halfWidth = 5.4`), carriageway (`halfWidth = 3.6`, `y + 0.14`), median (`halfWidth = 0.55`, `y + 0.22`), and `#dc2626` edge lines.
3. **Parametric Structural Primitives (`createStructureGroup()`):**
   - **Bridge:** Elevated deck (`BoxGeometry(wid, 1.35, len)`) supported by twin piers extending down to `terrainHeightAt()`.
   - **Underpass:** Crossing roof slab + dual vertical abutment walls (`BoxGeometry(1.1, 4.2, len * 0.72)`).
   - **Culvert:** Embedded box culvert mesh.
   - **Beacon Pins & Selection Halos:** Every structure displays a vertical stem + emissive sphere pin (`SphereGeometry`) and a wireframe cyan bounding box (`#0ea5e9`) when selected.
4. **Explicit GPU Resource Disposal:** Tracks every created `BufferGeometry` and `Material` (including `GridHelper` geometries/materials) in `disposable[]` and invokes `.dispose()` on scene rebuild and unmount (`corridor3d.tsx` lines 486, 577–579), preventing WebGL memory leaks across filter toggles.

### 3.3 Raycasting, 3D Measurement & Idle Re-Render Elimination

- **Raycasting (`handleStageClick()`):** Converts pointer client coordinates to Normalized Device Coordinates (`[-1, 1]`). In `measureMode`, intersects `surfacePickablesRef` (terrain, roadway, structures) and appends up to 12 vertices to `measurePts`, computing `polylineLengthMeters()` (2 points) or Shoelace `polygonAreaMeters()` (3+ points) scaled by `model.metersPerUnit`. Otherwise, intersects `pickablesRef` and traverses `.parent` until `userData.structureId` is found.
- **3D-to-2D Callout Projection & Signature Diffing (`tick()`, lines 613–664):** Projects up to 10 visible callouts (`proj.project(camera)`) every 2nd animation frame (`frameCount % 2 === 0`). By rounding screen coordinates (`Math.round`) and comparing string signatures (`sig !== lastCalloutSig`, `msig !== lastMeasureSig`) before calling `setCallouts` or `setMeasureScreen`, **stationary scenes emit 0 React state updates/sec** instead of ~30/sec.
- **Honest "Not recorded" Properties Drawer:** Displays `activeStructure.label`, `kind`, `station(chainage)`, `system`, `TONE_LABELS[tone]`, span/width facts (explicitly printing **`Not recorded`** when absent), active observations, field tasks, GPS coordinates, and cross-module deep links.
- **Camera Presets, Fly-Along & PNG Export:** Supports `ISO`, `TOP`, `LEFT`, `FRONT` camera snaps, Orbit vs. Pan mouse mode, `flyAlong` curve traversal (disabled when `reduced` is `true`), `takeSnapshot()` PNG download, and a WebGL `try/catch` fallback message.

### 3.4 Scene Graph Hierarchy, Lighting Rig & Camera Preset Coordinates (`corridor3d.tsx`)

`Corridor3D` configures a deterministic studio lighting and camera rig (`corridor3d.tsx` lines 397–505) tailored for high-contrast civil-engineering readability against `#eef2f4` daylight background and atmospheric depth fog (`THREE.Fog('#eef2f4', 220, 480)`):

| Scene Component / Parameter | Exact Configuration (`corridor3d.tsx`) | Functional Rationale |
| :--- | :--- | :--- |
| **Perspective Camera** | `FOV = 44°`, `near = 0.5`, `far = 900`, initial `(95, 76, 118)` | Avoids wide-angle perspective distortion while framing 280-unit corridors cleanly |
| **OrbitControls Bounds** | `dampingFactor = 0.08` (`!reduced`), `maxPolarAngle = π * 0.48`, `minDistance = 18`, `maxDistance = 380` | Prevents camera from clipping below ground terrain plane |
| **Three-Point Lighting** | `HemisphereLight('#ffffff', '#94a3b8', 1.45)` + Sun `DirectionalLight('#fffdf8', 1.35)` at `(110, 160, 80)` + Cool Fill `('#bae6fd', 0.45)` at `(-90, 60, -80)` | Separates bridge pier undersides from terrain contours without harsh shadow acne |
| **Camera Preset Offsets** (`snapCamera`) | `iso`: `(+95, +72, +115)`, `top`: `(0, +185, +0.01)`, `left`: `(-165, +38, 0)`, `front`: `(0, +32, +165)` relative to `activeStructure.position` | Instant orthographic-style elevation/plan inspection around any selected structure |
| **Fly-Along Curve Step** | `flyT = (flyT + 0.0014) % 1`; camera `(pos.x + 28, pos.y + 24, pos.z + 32)` looking at `curve.getPointAt((flyT + 0.08) % 1)` | Smooth continuous corridor flyover (~12 s full sweep at 60fps); suppressed when `reduced=true` |
| **Terrain Relief Equation** (`terrainHeightAt`) | `nearestRoadY - 4.2 - valleyDrop + wave * 0.45 + outerRise` | Carves natural valleys (`valleyDrop <= 5.5`) beneath corridor bridges so piers anchor realistically |

---

## 4. Geo-Spatial, Graph, Chart & Schematic Visualizers

### 4.1 MapLibre GL + deck.gl Geospatial Overlay (`frontend/src/visual/map.tsx`)

- Initializes `maplibregl.Map` on a vector marine-slate canvas (`#153748`) with `NavigationControl({ showCompass: true })` and attaches a `@deck.gl/mapbox` `MapboxOverlay`.
- Renders GeoJSON `alignment` (`line-width: 3`, `#54e5d5`) and `source-points` (`circle-radius: 4`, `#eaf5ff`), overlaid with a pickable deck.gl `ScatterplotLayer<LocatedAsset>` (`id: 'source-assets'`, `radiusUnits: 'pixels'`, `10 px` / `#ffaf63` when selected, `7 px` / `#3ddfd0` otherwise) with interactive click selection and automatic `fitBounds(..., { padding: 48, maxZoom: 14, duration: 0 })`.

### 4.2 Cytoscape Provenance Dependency Graph (`frontend/src/visual/graph.tsx`)

- Builds directed `breadthfirst` dependency graphs (`asset -> observation -> source`) for the selected asset, color-coded by node type (`asset`: `#087e83`, `finding`: `#d97838`, `source`: `#506f9c`) with curved bezier arrows (`#99b0bf`).
- Paginates findings in windows of **20 observations per page** (`pages = Math.max(1, Math.ceil(observations.length / 20))`) with `Previous`/`Next` controls and an accessible HTML summary list underneath, preventing graph layout overlap on assets with dozens of checks.

![Corridor Interactive Map and Cytoscape Evidence Graph](../assets/screenshots/09-corridor-map-graph.png)

### 4.3 ECharts Geometry Scatter & 3D Width Schematic (`chart.tsx`, `section.tsx`, `modules.tsx`)

- `Geometry` (`modules.tsx` lines 68–120) streams `/facts?key={kind}&limit=200&offset=...` until all facts for the active `project.revision` are loaded (aborting cleanly if revision changes mid-pagination) across 10 engineering dimensions (`span_m`, `clear_span_m`, `overall_length_m`, `width_m`, `radius_m`, `transition_m`, `superelevation_pct`, `circular_length_m`, `elevation_m`, `gradient_pct`).
- `Chart` (`chart.tsx`) uses tree-shaken `echarts/core` with `ScatterChart`, `CanvasRenderer`, `ResizeObserver`, `aria: { enabled: true }`, and `animation: !reduced && !matchMedia('(prefers-reduced-motion: reduce)').matches`.
- `SectionScene` (`section.tsx`) mounts an on-demand 230 px-tall Three.js box + dimension-line schematic illustrating the schedule's cross-section width (`width_m`) with full WebGL resource cleanup on close.

![Geometry Profile ECharts Scatter Plot](../assets/screenshots/07-geometry-scatter.png)

### 4.4 Overview `RouteCanvas` & Chainage-Only Fallback (`frontend/src/overview.tsx`)

- Renders a high-DPI (`min(devicePixelRatio, 2)`) HTML5 2D canvas over a `#153748`–`#0a2332` blueprint grid.
- When `project.geojson` or `asset.point` coordinates exist, projects alignments with `longitudeScale = Math.cos((north + south) * Math.PI / 360)` and animates alignment drawing via `gsap.to(progress, { t: 1, duration: 0.65, ease: 'power2.out' })` (snapping immediately to `t = 1` under `reduced` or `prefers-reduced-motion`).
- When GPS/GeoJSON coordinates are omitted, automatically switches to a **linear chainage schematic** (`KM X+YYY` formatted via `station()`) plotting every chainage-bearing asset proportionally along `[minCh..maxCh]`, color-coded `#ffae65` for affected assets and `#67e0d1` for clean assets.

---

## 5. Proof-Carrying Adjudication, Crossings & Evidence Inspection UX

![MARG Proof-Carrying Observation Lifecycle](../assets/diagrams/arch_12_observation_lifecycle.png)

### 5.1 Modal `<dialog>` Proof Drawer (`frontend/src/review.tsx`)

In `Observations` (`review.tsx`), clicking **"Inspect proof"** opens a native accessible `<dialog className="proof-dialog">` containing:
1. **Deterministic Trace & Rule Rationale:** Displays `observation.check.title`, severity badge (including any `severity_override`), rule basis, and exact arithmetic trace (e.g., Bridge `B-07`: `30 m` Schedule vs `25 m` GAD = `5 m` variance).
2. **Input Fact Provenance & Inline PDF Crop Overlay:** For each input fact, displays source document name, role, locator, raw string, normalized value, and fetches `/sources/{source_id}/evidence/{block_id}/preview` to render the exact PDF page PNG overlaid with the normalized bounding box (`[left, top, right, bottom]` scaled to canvas/image dimensions).
3. **Adjudication State Machine (`POST /observations/{id}/decisions`):** Allows `owner`/`officer` roles to submit `'confirmed'`, `'rejected'`, `'clarification_requested'`, or `'resolved'` decisions with written justification and optional severity override, appending an immutable entry to `observation.history` and `marg.audit`.

![Bridge B-07 Proof Dialog with PDF Crop Highlight](../assets/screenshots/03-b07-proof-dialog-pdf.png)

### 5.2 Evidence Inspector & `DprParsingLoader` (`frontend/src/review.tsx`)

- **Evidence Inspector (`Evidence`):** Filters blocks per source (`offset`, `block`, `unresolved`), toggles `460×650` PNG page previews (`GET /sources/{sid}/evidence/{bid}/preview`), and allows officers to manually map or dismiss flagged coverage regions (`unmapped columns`, `embedded image`, `unassigned visual region`, `OCR candidate`) via `POST /sources/{sid}/evidence/{bid}/review`.
- **Upload & Async Job Progress (`Documents` + `DprParsingLoader`):** Combines XHR upload byte progress (`uploadForm` -> `6%..36%`) with 2-second `/jobs/{job_id}` polling (`36%..92%` -> `100%`) across 4 human-readable phases, transitioning seamlessly to `reload()` upon `state === 'completed'`.

![Source Evidence Inspector with Page Preview](../assets/screenshots/11-evidence-inspector.png)

![Revisions Lineage View](../assets/screenshots/10-revisions-lineage.png)

### 5.3 Crossing Appraisal & Vector SVG Dimension Viewer (`frontend/src/crossings.tsx`)

- Tracks 10 structured provenance slots (`request`, `decision`, `mapping`, `schedule`, `drawing`, `takeoff`, `boq`, `omission`, `exclusion`, `response`) per grade-separated structure (`U-04`, `U-09`, `U-11`).
- `Picker` debounces `/facts` queries by `180 ms` (`evidence_only=true`, paginated 20/page). When a `generic.dimension candidate` is selected, `Drawing` renders an inline `<svg role="img">` vector diagram plotting `dimension.context` lines (`#8297a3`), the measured witness bar (`#087e83`, `strokeWidth="2"`), circular endpoints, and extracted label value.
- `POST /crossings/{case_id}/preview` calculates live non-mutating commercial BOQ impacts (`₹144,000` verified on `U-04` in Chromium testing).

### 5.4 Complete 15-View API & State Dependency Matrix

Every view inside `ProjectShell` declares strict REST API dependencies, pagination limits, and role guards:

| View Key | Source Component | Primary Endpoints Consumed | Client Pagination / Cap | Mutation Triggers (`reload()`) |
| :--- | :--- | :--- | :--- | :--- |
| `overview` | `Overview` (`overview.tsx`) | `GET /projects/{id}?summary=true` | Top summary KPIs & active findings | `POST /validation-runs` |
| `documents` | `Documents` (`review.tsx`) | `GET /projects/{id}`, `GET /jobs/{job_id}` | `20` files / upload, `2 s` poll | `POST /uploads` (`uploadForm` XHR) |
| `corridor` | `Corridor` (`modules.tsx`) | `GET /projects/{id}`, `MapView`, `Corridor3D`, `EvidenceGraph` | Cytoscape `20` obs/page | Asset URL query param (`?asset=...`) |
| `model` | `Model3D` (`corridor3d.tsx`) | `GET /facts?limit=200`, `GET /crossings?summary=true` | Up to `2,000` facts; `10` 3D callouts | Snapshot PNG export |
| `crossings` | `Crossings` (`crossings.tsx`) | `GET /crossings`, `GET /crossing-candidates`, `GET /facts`, `GET /evidence` | `20` candidate facts/page | `POST /crossings`, `.../review`, `.../preview` |
| `data` | `Facts` (`review.tsx`) | `GET /projects/{id}/facts?offset=...&limit=100` | `50` rows/page UI | Search & filter query params |
| `geometry` | `Geometry` (`modules.tsx`) | `GET /projects/{id}/facts?key={kind}&limit=200` | `50` rows/page source table | Field selector (`span_m`, `width_m`, etc.) |
| `cost` | `Cost` (`modules.tsx`) | `project.checks` (`boq:*`, `B01`–`B04`), `project.boq_coverage` | `CheckTable` `50` checks/page | Links to `data?source=...` |
| `observations` | `Observations` (`review.tsx`) | `GET /projects/{id}?summary=true`, `GET /observations`, `GET .../preview` | Server-paginated observation list | `POST /observations/{oid}/decisions` |
| `evidence` | `Evidence` (`review.tsx`) | `GET /sources/{sid}/evidence`, `GET .../preview`, `GET .../original` | Paginated blocks + `460×650` PNG | `POST /sources/{sid}/evidence/{bid}/review` |
| `rules` | `Rules` (`modules.tsx`) | `GET /clauses?q=...&semantic=...`, `project.rules` | Top `25` hybrid clause results | `POST /clauses`, `POST /rules`, `.../approve` |
| `revisions` | `Revisions` (`modules.tsx`) | `GET /projects/{id}/revisions/{number}` | `CheckTable` `50` checks/page | Snapshot comparison |
| `reports` | `Reports` (`modules.tsx`) | `GET /exports/review`, `GET /exports/facts` | Client `download()` Blob URL | Severity & state filter selectors |
| `admin` | `Admin` (`modules.tsx`) | `GET /projects/{id}/events`, `GET /projects/{id}/analytics` | Latest `250` audit events | `POST /projects/{id}/members` (`owner`) |
| `field` | `FieldWorkspace` (`field.tsx`) | `GET /field-evidence/{pid}/image`, IndexedDB `marg-field` | Max `12` offline captures / `48 MiB` | `POST /field-tasks`, `.../evidence`, `.../review` |

---

## 6. Mobile `390×844` Field PWA, Offline IndexedDB & Accessibility

### 6.1 IndexedDB Offline Queue & Synchronization (`frontend/src/lib/offline.ts`)

`offline.ts` implements a promise-wrapped IndexedDB client (`indexedDB.open('marg-field', 2)`) with two object stores:
- **`captures` Store (`keyPath: 'id'`):** Indexed by `'user'` and compound `['user', 'project']`. Stores `{ user, project, task, id, file, captured, notes, location }`.
- **`tasks` Store (`keyPath: 'id'`):** Indexed by `'user'`. Caches assigned tasks for offline mobile rendering (stripping sensitive target coords/notes per `field.tsx` lines 73–74).

| Guardrail / Bound | Enforced Value | Code Location |
| :--- | :--- | :--- |
| **Max Single Photo Size** | `24 MiB` (`24 * 1024 * 1024` B) | `field.tsx` line 96 |
| **Max Offline Outbox Queue Count** | `12` pending captures per user | `field.tsx` line 99 |
| **Max Offline Outbox Total Size** | `48 MiB` (`48 * 1024 * 1024` B) | `field.tsx` line 99 |
| **Geolocation Timeout & Precision** | `enableHighAccuracy: true`, `timeout: 12000 ms`, `maximumAge: 0` | `field.tsx` line 88 |
| **Explicit Field Consent Flag** | `payload.set('consent', 'true')` | `offline.ts` line 64 |
| **Sign-Out Queue Protection** | Prompts confirmation if `pending.length > 0`; calls `clearOffline()` on `SIGNED_OUT` | `app.tsx` lines 252, 277–279 |

When connectivity restores (`window.addEventListener('online', connectivity)`), `sync()` uses a ref mutex (`sendingRef.current`) to upload each queued capture sequentially via `sendCapture()`, discarding each item from IndexedDB only after HTTP success and calling `reload()` to refresh server task state.

![Mobile 390x844 Field Evidence Capture Interface](../assets/screenshots/08-field-mobile.png)

### 6.2 Responsive Breakpoints & `prefers-reduced-motion` Implementation

- **CSS Breakpoints (`landing.css`, `styles.css`):** Responsive layout rules trigger at `1120px`, `1024px`, `900px`, `860px`, `820px`, `650px`, and `640px`. Following pre-submission audit remediation, `.marg-brand-float` and `.marg-nav-pill` maintain a **`25.34 px` clean separation** at `390×844` with zero horizontal overflow (`375.2 px <= 390 px`).
- **Multi-Layer Motion Suppression:**
  1. React `<MotionConfig reducedMotion={reduced ? 'always' : 'user'}>` (`app.tsx` line 215).
  2. Topbar interactive toggle (`Motion auto` / `Motion off`, persisted in `localStorage.getItem('marg-motion')`).
  3. CSS `@media (prefers-reduced-motion: reduce)` and `.app.reduce-motion` (`styles.css` line 237).
  4. Procedural JS checks in `landing.tsx` (`stepAnimation`), `overview.tsx` (`RouteCanvas`), `chart.tsx` (ECharts `animation`), and `corridor3d.tsx` (`controls.enableDamping` & `flyAlong`).

---

## 7. Archival Exports, Static Edge Hosting & Documentation Matrix

### 7.1 Formula-Safe Exports (`backend/marg/api.py` lines 948–971)

- **CSV Formula Injection Neutralization (`csv_safe()`):**
  ```python
  def csv_safe(value):
      text = str(value if value is not None else '')
      return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text
  ```
  Applied to every field in `GET /api/v1/projects/{id}/exports/facts`, streaming UTF-8-SIG `facts-r{revision}.csv`.
- **JSON Appraisal Review Pack (`exports/review`):** Emits `review-r{revision}.json` containing `{ project, generated_at, revision, filters, sources, observations, checks }` filtered by `severity`, `state`, and `asset`.

### 7.2 Cloudflare Workers & Nginx Static Delivery (`wrangler.jsonc`, `nginx.conf`)

- **Cloudflare Workers (`frontend/wrangler.jsonc`):**
  ```json
  {
    "name": "marg",
    "compatibility_date": "2026-12-01",
    "assets": {
      "directory": "./out",
      "not_found_handling": "single-page-application"
    }
  }
  ```
  Routes every React Router deep link (`/projects/.../model`, `/about`, `/working`) cleanly to `index.html` at the edge.
- **Nginx Docker Container (`frontend/nginx.conf`):** Serves `/_next/static/` with `Cache-Control: public, max-age=31536000, immutable`, sets `no-cache` on `index.html`, `sw.js`, and `manifest.webmanifest`, proxies `/api/` to `backend:8000` with `proxy_read_timeout 300s` and `client_max_body_size 25m`.

### 7.3 Documentation & Engineering Traceability Matrix

![MARG System Architecture Overview](../assets/diagrams/arch_01_system_overview.png)

| Documentation / Audit Artifact | Purpose & Verified Coverage |
| :--- | :--- |
| `MARG_PRD.md` & `MARG_Complete_Service_Specifications.md` | Authoritative PRD, guarantees `G1`–`G5`, and complete service specs `S01`–`S14` |
| `docs/engineering-rule-catalogue.csv` | Complete catalog of `41` deterministic rule families (`B01`–`B10`, `G01`–`G07`, `S01`–`S04`, `X01`–`X10`, `C01`–`C06`, `A01`–`A04`) |
| `docs/audit/07_FRONTEND_UI_AUDIT.md` | Full 18-route Chromium verification (`1440×900` + `390×844`) and 5 resolved UI bugs |
| `docs/audit/08_ANIMATION_AUDIT.md` & `09_MOBILE_PWA_AUDIT.md` | Scroll canvas, reduced-motion, mobile header gap (`25.34 px`), and IndexedDB offline verification |
| `docs/audit/11_PERFORMANCE_BENCHMARKS.md` | Turbopack `874 ms`, TypeScript `3.5 s`, export `174 ms`, `34` chunks (`4,750,716` B), NH-999 `173.446 s` benchmark |
| `docs/audit/14_HACKATHON_EVALUATION.md` | Evidence-based capabilities & qualification readiness summary across all 4 hackathon criteria |
| `docs/hackathon-dossier/06_evaluator_testing_kit/` | Reproducible `1,608`-page `Sample_DPR_NH48E_Master.pdf` + `Ground_Truth_Answer_Key_NH48E.xlsx` (`103` defects) |

---

## 8. Browser Testing Runbook & Frontend Failure-Mode Matrix

### 8.1 Build, Audit & Live UI Verification Commands

| Check | Command | Verified Result |
| :--- | :--- | :--- |
| **TypeScript & Static Export Build** | `cd frontend && npm run build` | Compiled in `874 ms`, TypeScript `3.5 s`, static export `174 ms`, `34` chunks (`4,750,716` B) |
| **Production Security Audit** | `cd frontend && npm audit --omit=dev --json` | `0` vulnerabilities across all production dependencies |
| **Static SPA Preview Server** | `npx serve -s frontend/out -l 5173` | Serves full 15-view console + `/`, `/about`, `/working` with SPA fallback |
| **Cloudflare Edge Deployment** | `cd frontend && npx wrangler deploy` | Deployed to `https://marg.24070579.workers.dev/` |

### 8.2 Frontend Failure-Mode & Graceful Recovery Matrix

| Component / Module | Failure Condition | Automated Detection | Fallback / User Experience |
| :--- | :--- | :--- | :--- |
| **`LandingPage` (`landing.tsx`)** | Slow network / partial frame decode during rapid scrub | `!loadedSetRef.current.has(idx)` | `findNearestLoaded()` paints nearest decoded WebP frame; zero white/black flashes |
| **`Corridor3D` (`corridor3d.tsx`)** | Browser lacks WebGL or context lost | `try { new THREE.WebGLRenderer(...) } catch` | Displays accessible `<Empty>` guidance directing user to Schematic or Interactive Map |
| **`MapView` (`map.tsx`)** | Missing GeoJSON & asset points, or WebGL map error | `!hasGeometry` or `map.on('error')` | Shows `"No geographic coordinates were supplied."` or inline `role="alert"` fallback |
| **`RouteCanvas` (`overview.tsx`)** | DPR lacks GIS lat/lon coordinates (`!Number.isFinite(west)`) | Coordinate bounding box check | Automatically renders horizontal `KM X+YYY` chainage schematic with status markers |
| **`FieldWorkspace` (`field.tsx`)** | GPS hardware timeout / permission denied (`getCurrentPosition` error) | Geolocation error callback (`12,000 ms` timeout) | Clears `location`, surfaces `"Location unavailable. Add a note and submit for manual review."` |
| **`ProjectShell` (`app.tsx`)** | Offline network loss while opening assigned field workspace | `!(cause instanceof ApiError)` | Loads `cachedTasks(user)` from IndexedDB and displays offline status banner |
| **`Documents` (`review.tsx`)** | Worker fails ingestion (`update.state === 'failed'`) | Poll `GET /jobs/{job_id}` returns `'failed'` | Dismisses `DprParsingLoader`, preserves form state, renders backend reason in `role="alert"` |
