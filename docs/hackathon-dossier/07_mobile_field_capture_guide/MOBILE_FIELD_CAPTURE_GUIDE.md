# MARG Mobile Field Photo Capture, Offline PWA & QR Quick-Access Guide

> **Document Scope:** Complete Mobile Phone Field Evidence Architecture, Live Website Routes, Scannable QR Access Cards, Camera & GPS Acquisition, Offline `IndexedDB` Outbox Synchronization, PostGIS Geofencing, and Officer Verification Workflow  
> **Live Mobile Field Entry Route (Workspace-Aware):** [`https://marg.24070579.workers.dev/field`](https://marg.24070579.workers.dev/field)  
> **Live Multi-Workspace Portfolio Route:** [`https://marg.24070579.workers.dev/projects`](https://marg.24070579.workers.dev/projects)  
> **In-App Per-Workspace Deep-Link Pattern:** `/projects/<project_id>/field?task=<task_id>` (generated live via **Phone capture QR** inside `FieldWorkspace`)  
> **Primary Implementation Files:** [`frontend/src/field.tsx`](file:///d:/MARG.io/frontend/src/field.tsx), [`frontend/src/lib/qr.ts`](file:///d:/MARG.io/frontend/src/lib/qr.ts), [`frontend/src/lib/offline.ts`](file:///d:/MARG.io/frontend/src/lib/offline.ts) (`73L`), [`frontend/src/app.tsx`](file:///d:/MARG.io/frontend/src/app.tsx), [`frontend/public/manifest.webmanifest`](file:///d:/MARG.io/frontend/public/manifest.webmanifest), [`frontend/public/sw.js`](file:///d:/MARG.io/frontend/public/sw.js), [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py) (`L341-L364`, `L803-L921`)  
> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

---

## 1. Direct Mobile Website Routes & Instant QR Code Access

National Highway Detailed Project Report (DPR) appraisal does not end inside an office PDF viewer. When automated cross-document reconciliation detects an unresolved span conflict (such as Bridge `B-07` at Km `12+400` showing `30 m` in the Structure Schedule versus `25 m` in Revision 1 GAD drawings) or a disputed village crossing underpass (`U-04` at Km `18+910`), the reviewing NHAI officer needs to dispatch an assigned field engineer to the physical highway chainage and collect time-stamped, location-tagged photographic evidence on an ordinary smartphone.

MARG already exposes dedicated, responsive mobile web routes compiled into the production Single-Page Application (SPA) hosted at **`https://marg.24070579.workers.dev/`** and backed by the Progressive Web App (PWA) manifest at `frontend/public/manifest.webmanifest`. No separate native iOS App Store or Google Play binary is required: scanning either verified QR code below opens the mobile field interface directly in Android Chrome or iOS Safari.

### 1.1 Scannable QR Code Cards (ISO/IEC 18004 ECC-M Verified)

Both QR cards below were generated deterministically via [`docs/hackathon-dossier/tools/generate_qr.py`](file:///d:/MARG.io/docs/hackathon-dossier/tools/generate_qr.py) using Byte-mode ISO/IEC 18004 encoding at Error Correction Level `M` (`15%` damage tolerance) and independently decoded back to their exact HTTPS target strings using OpenCV's `QRCodeDetector.detectAndDecode()`.

| Mobile Field Workspaces (`/field`) | Corridor Portfolio Console (`/projects`) |
| :---: | :---: |
| ![MARG Mobile Field Workspaces QR](../assets/diagrams/qr_field_workspaces.png) | ![MARG Corridor Workspace Portfolio QR](../assets/diagrams/qr_projects_portfolio.png) |

### 1.2 Exact Route Inventory & Dynamic Per-Workspace Resolution

In shared multi-tenant deployments (`MARG_MODE=shared`, Supabase PostgreSQL) as well as custom consultant projects, every corridor receives its own unique UUID (`uuid5(NAMESPACE_URL, f'marg-demo:{user}')` for isolated user demos or `uuid4()` via `POST /api/v1/projects`). Hardcoding a single static project UUID (`00000000-0000-4000-8000-000000000001`) inside a printed PDF fails in shared mode because each engineer's workspace UUID depends on their account and active package. Therefore, MARG separates static entry QR codes from **live workspace-specific QR codes**:

| Mobile URL Path | Router Target (`app.tsx`) | Project ID Resolution | Authentication Behavior | Recommended Use Case |
|---|---|---|---|---|
| **`/field`** (Static QR #1) | `<RouterRoute path="/field" element={list(true)} />` -> `ProjectList(field=true)` | Calls `GET /api/v1/projects`, loads the user's actual corridor workspaces, and links every card directly to `/projects/${card.id}/field`. | Presentation mode: zero login (`local-reviewer`). Shared mode: signs in via Supabase or `Continue as Demo Officer`, then lists only assigned workspaces (or serves cached tasks from `IndexedDB` when offline). | **Primary Static QR & PWA Entry.** Never fails with `"Workspace not found"`; adapts automatically to the signed-in account's active workspaces. |
| **`/projects`** (Static QR #2) | `<RouterRoute path="/projects" element={list(false)} />` -> `ProjectList(field=false)` | Lists all accessible workspaces and allows selecting `Field evidence` or opening a workspace's dynamic **Phone capture QR**. | Same session flow as `/field`; dedicated `'field'` role members still route into `/projects/${card.id}/field`. | **Multi-Workspace Portfolio Switcher.** Lets officers switch between `NH-48E` and `Western Bypass Corridor` on mobile or desktop. |
| **`/projects/:uuid/field?task=:tid`** (In-App **Phone capture QR**) | `Shell` -> `ProjectShell` -> `FieldWorkspace` (`qrMatrix()` in `frontend/src/lib/qr.ts`) | Encodes `${window.location.origin}/projects/${project.id}/field?task=${task.id}` directly inside `FieldWorkspace` when **Phone capture QR** is clicked. | Validates membership in `project['members']` and selects the exact assigned task (`params.get('task')`) automatically upon scan. | **Workspace-Dependent Deep-Link.** Open any workspace on desktop, pick an assigned task, and scan the live on-screen QR straight to that assignment! |
| **`/projects/00000000-0000-4000-8000-000000000001/field`** (Legacy Fallback) | `ProjectShell` fallback + `api.py` `overview()` | On `local` mode (`not repo.pg`), `overview()` auto-seeds `DEMO_ID`. On `shared` mode, if `DEMO_ID` returns `404` while `cards.length > 0`, `ProjectShell` redirects seamlessly to the user's active workspace (`cards[0].id/field`). | Protects older bookmarks cleanly across restarts without leaving users stranded (`All workspaces` button included on error). | Legacy local-only shortcut with automatic shared-mode recovery. |

![Mobile Field Capture, Offline PWA & Geofenced Review Architecture](../assets/diagrams/arch_13_mobile_field_pwa_qr.png)

### 1.3 Why Dual-Route QR Provisioning Matters in Shared vs. Presentation Environments

A subtle architectural detail in [`backend/marg/api.py`](file:///d:/MARG.io/backend/marg/api.py) explains why MARG publishes two complementary QR routes instead of a single hard-coded URL:

1. **In Presentation / Local Mode (`MARG_MODE=local`, `render.yaml`):** `repo.pg` is `None`. `seed_demo(user)` pins the synthetic demo corridor ID to `DEMO_ID = '00000000-0000-4000-8000-000000000001'`, and `overview()` ensures `seed_demo(user)` runs even on direct deep-links (`api.py`).
2. **In Shared Multi-Tenant Mode (`MARG_MODE=shared`, Supabase PostgreSQL) & Dynamic Workspaces:** Each authenticated user receives an isolated corridor keyed by `str(uuid5(NAMESPACE_URL, f'marg-demo:{user}'))` plus random `uuid4()` IDs for newly created packages. Scanning Static QR #1 (`/field`) dynamically displays the signed-in user's assigned workspaces, while clicking **Phone capture QR** inside any open workspace generates an exact, workspace-dependent QR code (`${origin}/projects/${project.id}/field?task=${task.id}`) in-browser using [`frontend/src/lib/qr.ts`](file:///d:/MARG.io/frontend/src/lib/qr.ts) — so field engineers always land directly on the matching corridor and task.

---

## 2. End-to-End Mobile Field Capture Workflow

Before examining individual client/server modules, the operational sequence below traces every interaction from initial officer triage on desktop through smartphone capture on site and back to proof verification.

### 2.1 Step-by-Step Operational Loop

1. **Step 1 — Discrepancy Triage or Task Assignment (`Desktop / Field Console`):**
   - On desktop (`/observations` or `/field`), an `owner`, `expert`, or `reviewer` (`EDITOR`) either raises an observation (`needs_verification`) or uses the `Assign field verification` panel in `FieldWorkspace` (`field.tsx` L117-L129).
   - The officer specifies `Title`, selects `Asset` (or enters `Latitude` / `Longitude` directly), sets geofence `Radius (m)` (default `100 m`, bounds `10..50000 m`) and `Max GPS accuracy (m)` (default `30 m`, bounds `5..5000 m`), and enters the assignee user identifier (`Assignee`).
   - On creation (`POST /api/v1/projects/{id}/field-tasks`), MARG links the target point to `asset['point']` when explicit coordinates are omitted (`api.py` L819) and persists the task in `state='assigned'`.
2. **Step 2 — Phone Launch via QR Code or PWA Icon (`Smartphone Browser`):**
   - The field engineer either scans the universal `/field` QR code (or the workspace-specific **Phone capture QR** displayed on the reviewing officer's screen for `/projects/{id}/field?task={tid}`), or taps the installed **"MARG Field"** home-screen PWA icon (`start_url: '/field'`).
   - `ProjectShell` executes `cacheTaskList({ id: \`${user}:${project.id}\`, user, project: card, tasks: project.tasks })` whenever tasks load online (`field.tsx` L58-L60), guaranteeing the assignment list remains browsable even if cellular reception drops completely inside a tunnel, cutting, or remote valley chainage.
3. **Step 3 — Selecting Assignment & Locking Device GPS (`locate()`):**
   - The engineer taps a task card (e.g., `Inspect bridge approach`) under `Assigned tasks` (`field.tsx` L131-L139). Because `<form key={task.id}>` is keyed by `task.id` (`L151`), switching tasks clears any stale preview or partially filled notes from another structure.
   - Tapping **`Get location`** invokes `navigator.geolocation.getCurrentPosition` with `enableHighAccuracy: true`, `timeout: 12000` (`12 s`), and `maximumAge: 0` (rejecting cached stale fixes). A status banner reports `Location fixed within ±X m.` (`L74-L76`).
4. **Step 4 — Hardware Camera Capture (`capture="environment"`):**
   - Tapping the dashed `.drop` zone (`Take or select a photo`) triggers `<input name="photo" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" required />` (`field.tsx` L154).
   - On iOS Safari and Android Chrome, `capture="environment"` opens the rear hardware camera directly. The client enforces a `24 MiB` (`24 * 1024 * 1024` bytes) size guard immediately upon selection and renders an in-memory thumbnail via `URL.createObjectURL(file)` (`ImagePreview`, `L11-L19`).
5. **Step 5 — Field Notes, Informed Consent & Outbox Submission (`capture()`):**
   - The engineer may record contextual notes (`maxLength={2000}`) explaining capture conditions or GPS obstructions (for example, `"Pier P2 under deck soffit; satellite multipath ±45 m"`).
   - The mandatory consent checkbox (`I consent to submit this photo and any acquired location for project review.`) must be ticked before the primary submit button unlocks.
   - Submitting generates a client-side `crypto.randomUUID()` `capture_id`, appends the record to `IndexedDB` `'marg-field'` v2 (`captures` store), and:
     - **If `navigator.onLine === true`:** Button text reads `Queue and sync`; MARG immediately triggers `sync()`, uploading `FormData` via `POST .../field-tasks/{task.id}/evidence` and removing the item from the outbox on `201`.
     - **If `navigator.onLine === false`:** Button text reads `Save to outbox`; the binary `File` blob, notes, consent, `captured` timestamp, and `location` fix remain safely persisted on the device until the browser fires a window `'online'` event (`L42-L47`) or the user taps `Sync now`.
6. **Step 6 — Officer Review & Geofence Appraisal (`Verify photo` / `Request recapture`):**
   - Uploaded photos appear under `Submitted photos` with an automatically calculated geofence badge (`Within geofence · 0.0 m`, `Boundary uncertain · 95.0 m`, `Outside geofence · 111.0 m`, or `Location unverified`), pixel dimensions (`128 × 128` or camera resolution), and `notes`.
   - Officers (`EDITOR`) fetch the private image stream via `GET /api/v1/projects/{id}/field-evidence/{photo_id}/image` (passing the Bearer JWT or local session) and submit a binding decision (`Verify photo` or `Request recapture` with mandatory `reason`). Verified tasks lock (`task['state'] = 'verified'`) against further uploads (`HTTP 409`).

| Desktop Field Operations (`1440×900`) | Mobile Field Capture PWA (`390×844`) |
| :---: | :---: |
| ![Field Desktop Console](../assets/screenshots/15-field-desktop.png) | ![Field Mobile PWA](../assets/screenshots/08-field-mobile.png) |

---

## 3. Client Routing, RBAC Role Isolation & Responsive Mobile CSS

MARG avoids maintaining two incompatible frontends (one desktop React app and one separate mobile app). Instead, a single responsive Next.js 16.5 / React 19 SPA (`frontend/src/app.tsx` + `frontend/src/styles.css`) serves desktop officers, corridor 3D analysts, and mobile site engineers through role-aware routing and breakpoint containment.

### 3.1 Portfolio-Level vs. Project-Level Route Resolution (`frontend/src/app.tsx`)

Inspecting `ConsoleRoutes` (`app.tsx` L284-L289) reveals four nested route patterns inside the authenticated/presentation workspace:

```tsx
<Routes>
  <RouterRoute path="/projects" element={list(false)} />
  <RouterRoute path="/field" element={list(true)} />
  <RouterRoute path="/projects/:id/:view?" element={<Shell cards={cards} user={user} signOut={signOut} />} />
  <RouterRoute path="*" element={<Navigate to="/projects" replace />} />
</Routes>
```

Notice how `ProjectList` (`app.tsx` L103-L163) adapts cleanly when entered via `/field`:
- **Heading & Controls:** Switches page title from `"Project portfolio"` to `"Field workspaces"` and subtitle to `"Open a project to access your inspection assignments."` (`L133`). Hides desktop-centric `"New project"` creation clutter while keeping a clean `"Console"` toggle button for officers on phones.
- **Direct Card Routing (`L154`):** Every project tile sets its target path programmatically:
  ```tsx
  to={`/projects/${card.id}/${field || card.role === 'field' ? 'field' : 'overview'}`}
  ```
  Even when a senior engineer with `owner` permissions scans the `/field` QR card, tapping any corridor opens that corridor directly into `/field` rather than the KPI overview dashboard. Conversely, if a member provisioned with `role === 'field'` taps the main `/projects` bookmark, MARG still routes them straight to `/field`.

### 3.2 Mandatory Role Containment Inside `ProjectShell` (`app.tsx` L197-L234)

Inside `ProjectShell`, client navigation honors least-privilege governance before even touching the API:

- **`fieldOnly` Guard (`L202`, `L209`):**
  ```tsx
  const fieldOnly = project.role === 'field'
  if (fieldOnly && activeView !== 'field') return <Navigate to={`${path}/field`} replace />
  ```
  If an account whose project membership is `'field'` manually edits the phone URL bar from `/projects/{id}/field` to `/projects/{id}/cost` or `/projects/{id}/admin`, `ProjectShell` redirects immediately back to `${path}/field`.
- **Navigation Filtering (`L219`):** Navigation groups in `NAV` (`L17-L22`: `Project`, `Documents & Proof`, `Crossings & 3D`, `Governance`, `Field operations`) are filtered cleanly:
  `const groups = fieldOnly ? NAV.filter(group => group.items.some(([id]) => id === 'field')) : NAV`
  Dedicated field engineers see only the `Field operations` drawer item, eliminating cognitive overload on small screens while keeping desktop analysts' 15 workspace modules intact.
- **Realtime + Polling Synchronization (`L174-L194`):** Whether open on a field phone or an office monitor, `ProjectShell` maintains live state through both a 30-second fallback interval (`setInterval(() => void refresh(), 30000)`) and instant WebSocket push via Supabase Realtime channel `marg:${id}` listening on `public.marg_events` (`postgres_changes` filter `project_id=eq.${id}`). An officer desktop session updates automatically seconds after a phone outbox finishes syncing.

### 3.3 Mobile CSS Engineering & Breakpoint Containment (`frontend/src/styles.css`)

Mobile responsiveness is governed explicitly across three breakpoints (`1120px`, `900px`, and `650px`) in `frontend/src/styles.css`:

| Breakpoint | CSS Rule (`styles.css`) | Mobile UX Effect Verified at `390×844` |
|---|---|---|
| `<= 900px` (`L215-L222`) | `.sidebar { transform: translateX(-100%); }` & `.workspace { margin-left: 0; }` | Collapses the `202px–240px` fixed desktop sidebar off-canvas and frees 100% horizontal width for touch cards; reveals `.topbar .menu-button` (`Hamburger`) with modal `.scrim` overlay (`#10263f88`). |
| `<= 650px` (`L223-L236`) | `.overview-grid, .two-panels, .form-grid { grid-template-columns: minmax(0, 1fr); gap: 8px; }` | Forces the two-column desktop split (`Assigned tasks` left + `Capture photo` right, `.two-panels` at `L138`) into a clean vertical single-column mobile flow so task details and camera buttons never squish below readable widths. |
| `<= 650px` (`L227`) | `.global-search, .motion-control { display: none; }` | Removes non-essential topbar controls on narrow phone screens; resolved defect `UI-01` (`12_BUG_AND_FIX_REGISTER.md`) eliminating a prior `22.38 px` overlap with the `"MARG"` brand mark (verified `25.34 px` clean gap). |
| `<= 650px` (`L233`) | `.sidebar nav a, .btn { min-height: 42px; }` | Guarantees WCAG / Android Material (`>= 42 px`) finger touch targets on every button (`Get location`, `Queue and sync`, `Sync now`, `Discard`). |
| Global (`L129-L130`, `L170`) | `.drop` (`border: 1px dashed #78aeb3`, `background: #f1f8f8`) & `.photo-preview` (`max-height: 350px; object-fit: contain`) | Renders a high-contrast tap zone and bounds high-resolution smartphone camera previews (`12 MP+`) cleanly within the viewport without pushing submit controls off-screen. |

---

## 4. Camera Capture Mechanics, Blob Preview & File Integrity (`field.tsx`)

Let's trace the exact client implementation in [`frontend/src/field.tsx`](file:///d:/MARG.io/frontend/src/field.tsx) (`L11-L174`) that bridges mobile OS hardware cameras with deterministic backend ingestion.

### 4.1 Native Hardware Camera Invocation vs. WebRTC `getUserMedia`

MARG deliberately uses a styled native HTML5 file input with explicit capture hint (`field.tsx` L154):

```tsx
<label className="drop">
  <Camera size={22} />
  <strong>{file?.name || 'Take or select a photo'}</strong>
  <input
    name="photo"
    type="file"
    accept="image/jpeg,image/png,image/webp"
    capture="environment"
    required
    onChange={event => setFile(event.target.files?.[0])}
  />
</label>
```

Why does an engineering governance platform prefer `<input type="file" capture="environment" accept="image/jpeg,image/png,image/webp" />` over a custom full-screen `navigator.mediaDevices.getUserMedia()` canvas stream?

1. **Full Sensor Resolution & Native ISP Autofocus:** Custom WebRTC `<video>` snapshots typically cap at `720p–1080p` video frames and lack smartphone telephoto/wide switching, hardware HDR, macro focus on bridge bearings/cracks, and night-mode exposure. Native camera intent captures clean full-sensor JPEG/PNG/WebP stills capable of revealing spalling concrete, rebar exposure, or chainage marker boards clearly during officer inspection.
2. **Zero Long-Lived Camera Stream Permissions:** Web browsers on Android and iOS handle one-shot camera permissions natively without keeping a background video stream open, dramatically reducing phone battery drain on full-day highway corridor surveys.
3. **Graceful Cross-Device Fallback:** On a rugged laptop or desktop workstation during evaluator demos (`15-field-desktop.png`), browsers ignore `capture="environment"` and smoothly open the OS file picker restricted cleanly to `.jpg`, `.png`, and `.webp` images.

### 4.2 Client-Side Size Pre-Validation & Memory-Safe Object URL Previews

Smartphones today capture `12 MP` to `48 MP` photos, and corrupted or RAW camera exports can exceed transfer ceilings. Before writing anything to `IndexedDB`, `capture()` (`field.tsx` L81-L108) enforces:

- **24 MiB Upper Bound (`LIMIT = 24 * 1024 * 1024`, `L6`):**
  ```ts
  if (file.size > LIMIT) return action.fail('Photo exceeds 24 MiB.')
  ```
  Matching backend `config.MAX_BYTES` (`24 MiB`), oversized binaries fail fast on the phone without wasting cellular data or blowing up outbox storage.
- **Deterministic Preview Memory Cleanup (`ImagePreview`, `L11-L19`):**
  Both the live form preview (`L27-L31`) and outbox thumbnails (`ImagePreview`) create blob URLs via `URL.createObjectURL(file)` inside a `useEffect` and pair every allocation with `return () => URL.revokeObjectURL(url)`. Selecting 10 photos in a row will not leak native image memory inside Mobile Safari's constrained WebContent process.
- **Notes & Mandatory Consent Binding (`L156-L157`):**
  The capture form requires an explicit `checkbox` (`I consent to submit this photo and any acquired location for project review.`) plus optional field `notes` (`maxLength={2000}`). Without `consent === 'true'`, both client HTML5 form validation and server FastAPI validation (`HTTP 422`) refuse ingestion.

---

## 5. High-Accuracy GPS Acquisition & Time-Synchronization Guards

Geotagging highway evidence requires more than reading arbitrary numbers from EXIF headers—which can be stripped automatically by messaging apps, turned off in privacy settings, or trivially altered on disk. Instead, MARG acquires live coordinates directly through the W3C Geolocation API at capture time and cross-checks timestamp freshness on the server.

### 5.1 Client Geolocation Configuration (`locate()`, `field.tsx` L70-L79)

When the field engineer taps **`Get location`**:

```ts
function locate() {
  if (!navigator.geolocation) return setLocationMessage('Location access is not available in this browser.')
  setLocationMessage('Requesting device location…')
  navigator.geolocation.getCurrentPosition(
    pos => {
      setLocation({
        latitude: pos.coords.latitude,
        longitude: pos.coords.longitude,
        accuracy: pos.coords.accuracy,
        timestamp: pos.timestamp,
      })
      setLocationMessage(`Location fixed within ±${Math.round(pos.coords.accuracy)} m.`)
    },
    () => setLocationMessage('Location unavailable. You can still submit the photo with a note.'),
    { enableHighAccuracy: true, timeout: 12000, maximumAge: 0 },
  )
}
```

Key design choices embedded in those three option flags:
1. **`enableHighAccuracy: true`:** Instructs iOS CoreLocation and Android FusedLocationProvider to engage multi-constellation GNSS (GPS/GLONASS/Galileo/NavIC where supported) rather than coarse cell-tower triangulation (`±500–2000 m`), which would fail the default `max_accuracy: 30 m` threshold.
2. **`maximumAge: 0`:** Prohibits the browser from returning a cached coordinate from an earlier highway intersection 2 km back. Every tap forces a fresh fix tied to the current structure site.
3. **`timeout: 12000` (`12 seconds`):** Balances GNSS cold-start acquisition against site impatience. Under dense tree cover, urban flyover decks, or deep rock cuttings where GPS fails or is denied, MARG never blocks safety-critical visual documentation: it displays `"Location unavailable. You can still submit the photo with a note."` and permits submission as `location: 'unverified'` so the officer reviews the discrepancy explicitly.

### 5.2 Temporal Coupling & Clock-Skew Bounds

Upon form submission (`capture()` `L91-L103`), MARG captures `captured = new Date().toISOString()` and serializes `located = new Date(item.location.timestamp).toISOString()` (`offline.ts` L67). Two strict temporal invariants are enforced by `backend/marg/api.py`:

| Guard Condition | Exact Formula (`api.py`) | HTTP Status / Outcome | Rationale |
|---|---|---|---|
| **Timezone-Aware Metadata** | `captured.utcoffset() is None or (located and located.utcoffset() is None)` (`L851`) | `HTTP 422` (`Consent and timezone-aware capture metadata are required.`) | Prevents naive local timestamps (`IST` vs `UTC`) from causing silent `5.5-hour` drift in capture-to-fix comparisons. |
| **Future Clock Guard** | `(captured - datetime.now(timezone.utc)).total_seconds() > 300` (`L853`) | `HTTP 422` (`Capture date is in the future.`) | Allows `<= 5 min` benign client NTP skew while blocking post-dated uploads. |
| **Capture-vs-GPS Freshness** | `abs((captured - located).total_seconds()) > 60` (`L829`) | Persisted cleanly as **`location = 'unverified'`** (`distance = None`) | Rejects reusing a valid GPS fix obtained hours earlier at the camp office to claim presence at Km `12+400`. Forces the engineer to tap `Get location` within 60 seconds of capturing. |

---

## 6. Progressive Web App (PWA) Installation & Service Worker Caching

Highway construction corridors frequently pass through low-connectivity rural sections, forest patches, and culvert trenches where `4G`/`5G` bars disappear. To ensure the `/field` camera UI boots even with airplane-mode connectivity once primed, MARG ships a registered Next.js PWA shell (`manifest.webmanifest` + `sw.js`).

### 6.1 Web App Manifest (`frontend/public/manifest.webmanifest`)

```json
{
  "name": "MARG Field Evidence", "short_name": "MARG Field", "id": "/field",
  "start_url": "/field", "scope": "/", "display": "standalone",
  "background_color": "#f6f8fa", "theme_color": "#10263f",
  "icons": [
    { "src": "/marg-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
    { "src": "/marg-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" }
  ]
}
```

Linked globally via `<link rel="manifest" href="/manifest.webmanifest">` (`frontend/app/layout.tsx` L4) and registered conditionally inside `Workspace` (`frontend/app/workspace.tsx` L10: `navigator.serviceWorker.register('/sw.js')`):
- **`start_url: "/field"` & `id: "/field"`:** Installing the app onto Android or iOS launches straight into the Field Workspaces directory rather than the marketing landing page diorama.
- **`display: "standalone"`:** Hides the mobile browser URL bar, yielding maximum screen area for task lists, camera previews, and touch controls while matching the `#10263f` Navy theme bar.

### 6.2 Service Worker Security & Asset Strategy (`frontend/public/sw.js`)

| Lifecycle Event / Path Rule | Behavior in `sw.js` (`38L`) | Security & Freshness Guarantee |
|---|---|---|
| **`install` (`L4-L14`)** | Opens cache `marg-next-shell-v1`, precaches `['/', '/marg.svg', '/marg-192.png', '/marg-512.png', '/manifest.webmanifest']`, parses `/` HTML with regex `/\/_next\/static\/[\w./-]+\.(?:js\|css)/g`, precaches every hashed static bundle, then calls `self.skipWaiting()`. | Ensures offline launch has the complete compiled JS/CSS bundle needed to mount `FieldWorkspace` and read `IndexedDB`, without needing dozens of manual route entries. |
| **`activate` (`L16-L21`)** | Deletes legacy caches matching `key.startsWith('marg-shell-') && key !== CACHE`, then calls `self.clients.claim()`. | Safely evicts older cache versions during upgrades. |
| **`fetch` (`L23-L37`)** | Intercepts `GET` requests on `self.location.origin` only:<br>1. `mode === 'navigate'` -> network-first, falls back to `caches.match('/')` when offline.<br>2. `/_next/static/` or `SHELL` -> cache-first, fetches & caches `response.ok` on miss. | **Crucial Isolation Rule:** Non-`GET` uploads and ALL `/api/v1/*` requests (project JSON, observations, private photos `/field-evidence/{id}/image`) **bypass the Cache Storage API completely** (`return`). Sensitive DPR documents and geotagged site photos are never dumped into shared browser cache storage. |

### 6.3 Field Engineer Install Instructions (Android & iOS)

1. **Scan QR Code:** Point the phone's default camera app at either verified QR card in Section 1.1 and tap the `marg.24070579.workers.dev` banner.
2. **Android Chrome:** Tap the three-dot menu -> **Install app** (or accept the automatic *"Add MARG Field to Home screen"* banner). Launch **"MARG Field"** from the app drawer.
3. **iOS Safari:** Tap the **Share** icon -> scroll down -> **Add to Home Screen** -> confirm **Add**. iOS grants independent isolated `IndexedDB` persistence and standalone full-screen framing once launched from the home-screen icon.
4. **Local Development Caveat (HTTPS Secure Context):** Modern browsers restrict both `navigator.geolocation` and `navigator.serviceWorker.register('/sw.js')` to secure contexts (`https://` or `http://localhost` / `127.0.0.1`). Testing from a physical phone over plain LAN `http://192.168.x.x:5173` will block GPS and Service Worker registration unless proxied behind HTTPS (such as Cloudflare Workers/Pages or ngrok/tailscale TLS).

---

## 7. Offline-First `IndexedDB` Outbox & Replay Sync (`offline.ts`)

When cellular signal drops on a construction site, losing captured bridge or culvert inspection photographs is unacceptable. [`frontend/src/lib/offline.ts`](file:///d:/MARG.io/frontend/src/lib/offline.ts) implements a durable client-side persistent queue using `IndexedDB` database `'marg-field'` (Version 2).

### 7.1 `IndexedDB` Database Schema (`marg-field` v2, `offline.ts` L12-L33)

| Object Store | `keyPath` | Indexes Created | Stored Record Type & Purpose |
|---|---|---|---|
| **`captures`** | `'id'` (UUID v4) | `'user'` (`'user'`)<br>`'userProject'` (`['user', 'project']`) | Stores unsent photo binaries (`file: File`), task/project foreign keys, ISO `captured` timestamp, optional `location` `{latitude, longitude, accuracy, timestamp}`, `notes`, and user scoping. Compound index `userProject` enables O(log N) filtered reads (`queued(user, project)`) rather than full-table scans (`BUG` fixed in `09_MOBILE_PWA_AUDIT.md`). |
| **`tasks`** | `'id'` (`${user}:${project.id}`) | `'user'` (`'user'`) | Stores lightweight offline snapshots (`TaskCache`: `user`, `project: ProjectCard`, `tasks: Task[]`). Read automatically by `app.tsx` (`L266-L267`) and `field.tsx` (`L62-L67`) whenever `fetch()` throws a network error (`!(cause instanceof ApiError)`), allowing engineers to view assigned tasks offline even after restarting the app! |

### 7.2 Outbox Quotas, Mutex Synchronization & Auth Safety (`field.tsx`)

To prevent runaway storage bloat on budget Android devices while guaranteeing zero duplicate uploads during flaky reconnect loops, `FieldWorkspace` combines four strict safeguards:

1. **Per-User Outbox Quota (`MAX_OUTBOX_PHOTOS = 12`, `MAX_OUTBOX_BYTES = 48 MiB`, `field.tsx` L7-L8, L88-L90):**
   ```ts
   const pending = await queued(user)
   const pendingBytes = pending.reduce((sum, item) => sum + item.file.size, 0)
   if (pending.length >= MAX_OUTBOX_PHOTOS || pendingBytes + file.size > MAX_OUTBOX_BYTES) {
     return action.fail('Offline outbox limit reached (12 photos or 48 MiB). Sync or discard queued photos first.')
   }
   ```
   Checking `queued(user)` across ALL projects ensures a user cannot overflow Safari's ~50 MiB origin quota across multiple corridor workspaces.
2. **Idempotent Client UUID Generation (`capture_id`):** Every queued item receives `crypto.randomUUID()` once at capture time (`L91`), persisted inside `Capture.id`. Even if cellular upload times out right after the server commits the database transaction—causing the phone to retry 30 seconds later—the identical `capture_id` prevents duplicate photo records.
3. **Single-Flight `sendingRef` Synchronization Mutex (`L38-L55`):**
   ```ts
   const sync = useCallback(async () => {
     if (sendingRef.current || !navigator.onLine) return
     sendingRef.current = true
     try {
       const items = await queued(user, project.id)
       for (const item of items) { await sendCapture(item); await discard(item.id) }
       ...
     } catch (cause) {
       // Halts cleanly on first transport failure, keeping item safely in IndexedDB;
       // discards permanently on 4xx client/conflict rejections? Wait: preserves or alerts via action.fail()
     } finally {
       sendingRef.current = false
     }
   }, [user, project.id, onRefresh])
   ```
   Wait: notice what `sync()` actually does if `sendCapture(item)` throws `ApiError` (for instance `HTTP 409` or network error): it catches the error and calls `action.fail(cause)`, stopping the loop while leaving un-discarded items visible in the `Sync outbox` panel where the engineer can inspect the message or tap **`Discard`** (`remove()`, `L110-L114`)! And when an upload succeeds (`201`), `await discard(item.id)` deletes that single photo immediately so partial batch progress is never lost on intermittent rural connections.
4. **Automatic Reconnect Replay & Sign-Out Protection:**
   - Window listeners `'online'` and `'offline'` (`L42-L47`) update React `online` state in real time and automatically invoke `void sync()` when connectivity resumes.
   - Inside `ConsoleRoutes` (`app.tsx` L276-L280), if an authenticated engineer taps **Sign out** while un-synced captures remain queued on disk (`pending.length > 0`), MARG prompts: `"Signing out removes queued photos stored on this device. Sign out?"`. On confirmation (or on `SIGNED_OUT` event at `L252`), `clearOffline()` wipes both `captures` and `tasks` stores to protect multi-user device privacy.

---

## 8. Server-Side Evidence Ingestion, Magic-Byte Validation & Deduplication (`api.py`)

Every upload from `sendCapture()` (`offline.ts` L59-L73) hits `POST /api/v1/projects/{project_id}/field-tasks/{task_id}/evidence` (`backend/marg/api.py` L839-L892). Zero trust is placed in browser filenames, MIME headers, file extensions, or client states.

### 8.1 Nine-Stage Server Ingestion Pipeline

| Stage | Code Location (`api.py`) | Exact Check Performed | Failure HTTP Code & Message |
|---|---|---|---|
| **1. Project RBAC & Task Lookup** | `L847-L850` | `authorize(repo.read(project_id), user)` verifies active membership; `find(project['tasks'], task_id)` verifies task exists; `if task['assignee'] != user:` rejects mismatch. | `404` if non-member/missing task; **`403`** `"Only the assigned user can submit task evidence."` |
| **2. Consent & Timezone Validation** | `L851-L852` | Enforces `consent == True`, `captured.utcoffset() is not None`, and `(located is None or located.utcoffset() is not None)`. | **`422`** `"Consent and timezone-aware capture metadata are required."` |
| **3. Clock-Skew Future Guard** | `L853-L854` | Checks `(captured - datetime.now(timezone.utc)).total_seconds() <= 300`. | **`422`** `"Capture date is in the future."` |
| **4. Streaming Size Cap (`24 MiB`)** | `L855-L857` | Reads at most `config.MAX_BYTES + 1` bytes (`25,165,825 B`). Aborts immediately if `len(data) > config.MAX_BYTES`. | **`413`** `"Photo exceeds 24 MiB."` |
| **5. Binary Magic-Byte Sniffing** | `L858-L860` | Calls `extraction.identify('', data)` (ignoring the client `file.filename` extension) and restricts MIME to `{'image/png', 'image/jpeg', 'image/webp'}`. | **`415`** `"Use a JPEG, PNG or WebP photo."` |
| **6. Full Pillow Pixel Verification** | `L861-L866` | Opens buffer with `PIL.Image.open(BytesIO(data))`, records `(width, height)`, calls `image.verify()`, catching `OSError`, `SyntaxError`, `ValueError`, and `DecompressionBombError`. | **`422`** `"The photo cannot be decoded."` |
| **7. Content-Addressed Storage** | `L867-L870` | Computes `digest = sha256(data).hexdigest()`, stores binary immutably via `put_blob(f'{project_id}/field/{digest}', data, mime)` (Supabase private `marg-private` bucket or `.marg/objects/`). | `502` if storage backend unreachable; zero overwrite risk. |
| **8. `capture_id` Idempotency & Anti-Tamper** | `L869`, `L874-L878` | Computes `request_signature = sha256(json.dumps([digest, captured, located, lat, lon, accuracy, notes]))`. If `(task, capture_id)` exists: identical signature returns `public_photo(prior)` cleanly; differing signature aborts! | **`409`** `"This capture ID was already used for another payload."` |
| **9. Verified Task Lock & Persist** | `L879-L891` | Rejects if `task['state'] == 'verified'`. Computes geofence (`location_status`), appends `photo` (`state='pending'`), sets `task['state'] = 'submitted'`, writes `field.evidence_committed` audit event. | **`409`** `"This task is already verified."`; returns **`201`** `public_photo(photo)` (strips internal `key` and `signature`). |

Notice the security hygiene inside `public_photo(photo)`: internal object storage path `'key'` and deduplication HMAC/hash `'signature'` are stripped from the JSON response before reaching the client browser (`api.py` L878, L891).

---

## 9. Geofenced Distance Verification: PostGIS vs. Haversine Mathematics

When evaluating whether a field photograph was actually captured near the assigned highway structure (`B-07` at `[73.792, 18.612]`, `radius = 100 m`, `max_accuracy = 30 m`), naive Euclidean bounding boxes fail near curved meridians, and naive point-in-circle formulas ignore GPS receiver uncertainty rings (`accuracy`). MARG computes a rigorous four-state uncertainty interval across both shared PostgreSQL/PostGIS and local SQLite runtimes.

### 9.1 Exact Dual-Runtime Distance Computation (`repository.py` + `api.py`)

1. **Shared Mode (`MARG_MODE=shared`, PostgreSQL + PostGIS `3.3.7`):**
   `repo.distance(project_id, task_id, longitude, latitude)` executes a parameterized PostGIS spheroidal query against `marg.marg_locations` (`kind = 'task'`):
   ```sql
   SELECT ST_Distance(
     geom::geography,
     ST_SetSRID(ST_MakePoint(%(longitude)s, %(latitude)s), 4326)::geography
   ) AS meters
   FROM marg.marg_locations
   WHERE project_id = %(project_id)s AND kind = 'task' AND ref_id = %(task_id)s
   ```
   Wait: PostGIS `geography` computes exact WGS-84 ellipsoidal geodesic distances (`WGS 84`, semi-major axis `6,378,137 m`, flattening `1/298.257223563`). Additionally, whenever `field.assigned` or `demo.seeded` commits a task with `[lng, lat]`, `repository.py` synchronizes `marg.marg_locations` (`kind='task'`) inside the same database transaction (`SEED-01` & `GIS-01`).
2. **Local Mode (`MARG_MODE=local`, Pure-Python Haversine):**
   When `engine_distance is None`, `location_status()` (`api.py` L831-L834) computes great-circle distance on mean Earth radius `R = 6,371,008.8 m`:
   ```python
   delta_lat = math.radians(latitude - target[1])
   delta_lng = math.radians(longitude - target[0])
   a = (
       math.sin(delta_lat / 2) ** 2
       + math.cos(math.radians(latitude))
       * math.cos(math.radians(target[1]))
       * math.sin(delta_lng / 2) ** 2
   )
   distance = 6371008.8 * 2 * math.asin(math.sqrt(min(1, a)))
   ```

### 9.2 Four-State Geofence Classification Formula (`location_status()`, `api.py` L828-L836)

```python
if (
    not target
    or None in (longitude, latitude, accuracy, captured, located)
    or accuracy < 0
    or accuracy > max_accuracy
    or abs((captured - located).total_seconds()) > 60
):
    return 'unverified', None

status = (
    'within' if distance + accuracy <= radius
    else 'outside' if distance - accuracy > radius
    else 'uncertain'
)
return status, round(distance, 2)
```

Let's examine concrete worked examples verified directly in [`backend/tests/test_workflow.py`](file:///d:/MARG.io/backend/tests/test_workflow.py) (`L124-L143`) for a task with `radius = 100 m` and `max_accuracy = 30 m`:

| Scenario | Reported Distance (`d`) | GPS Accuracy (`acc`) | Clock Delta `\|captured - located\|` | Algebraic Test | Returned Tuple `(location, distance)` | UI Pill & Engineering Meaning |
|---|---|---|---|---|---|---|
| **Direct On-Site Capture** | `0.0 m` (exact `[73.792, 18.612]`) | `±10 m` (`<= 30 m`) | `0 s` (`<= 60 s`) | `0 + 10 = 10 <= 100` | `('within', 0.0)` | **`Within geofence · 0 m`**: Entire error circle `[0..10 m]` lies strictly inside `100 m` zone. |
| **Near-Perimeter Edge** | `95.0 m` | `±10 m` (`<= 30 m`) | `0 s` (`<= 60 s`) | `95 + 10 = 105 > 100` AND `95 - 10 = 85 <= 100` | `('uncertain', 95.0)` | **`Boundary uncertain · 95 m`**: True position interval `[85 m .. 105 m]` straddles the `100 m` radius boundary; officer must verify context visually. |
| **Far Off-Site Capture** | `111.0 m` | `±10 m` (`<= 30 m`) | `0 s` (`<= 60 s`) | `111 - 10 = 101 > 100` | `('outside', 111.0)` | **`Outside geofence · 111 m`**: Even the closest edge (`101 m`) of the GPS error circle lies outside the target circle. |
| **Degraded Signal** | Any (`0 m`) | `±31 m` (`> 30 m`) | `0 s` | `accuracy > max_accuracy` (`31 > 30`) | `('unverified', None)` | **`Location unverified`**: Multipath/coarse cellular fix rejected cleanly without discarding the photograph. |
| **Stale Cached Fix** | Any (`0 m`) | `±5 m` | `65 s` (`> 60 s`) | `abs(captured - located) > 60` | `('unverified', None)` | **`Location unverified`**: Prevents decoupling location acquisition from actual camera shutter moment. |

### 9.3 Honest Governance Boundary (No Fraud-Proof Claims)

As audited explicitly in [`docs/audit/09_MOBILE_PWA_AUDIT.md`](file:///d:/MARG.io/docs/audit/09_MOBILE_PWA_AUDIT.md) (`L14`), MARG deliberately **does not claim client-reported GPS coordinates or system clocks are cryptographically tamper-proof** (a rooted mobile OS can always mock `GeolocationPosition`). Instead, MARG preserves full device uncertainty metrics (`accuracy`, `located`, `captured`, `received` server UTC timestamp, `sha256` digest) and places visual site verification directly in the human officer's hands via the `Verify photo` / `Request recapture` audit gate.

---

## 10. Officer Triage, Observation Linkage & Immutable Audit Trail

Mobile photo capture does not live in a disconnected gallery; every field task links cleanly back into MARG's statutory observation, crossing appraisal, and 3D corridor governance graph.

### 10.1 Cross-Referencing Field Tasks with Findings & Crossings (`assign()`, `api.py` L803-L825)

When an officer creates a field task (`POST /api/v1/projects/{project_id}/field-tasks`):
- If `payload.observation` is supplied, `assign()` looks up the failing finding (e.g., `B-07` `5 m` span mismatch) and enforces asset consistency: if `payload.asset` differs from `finding['check']['asset']`, it raises `HTTP 422` (`"The assignment asset must match the linked finding."`); otherwise it inherits `finding_asset` and binds `asset['point']` automatically when manual lat/lon are omitted.
- If `payload.crossing` is supplied, `find(project.get('crossings', []), payload.crossing)` verifies the crossing dossier exists (e.g., `U-04` Ch. `18+910`).
- Task assignment records an append-only `field.assigned` audit entry (`task_id`, `assignee`, `target`).

| Proof Drawer Context (`B-07` Finding) | 3D Corridor Context (`B-07` Spatial Pin) |
| :---: | :---: |
| ![B-07 Proof Drawer](../assets/screenshots/03-b07-proof-dialog-pdf.png) | ![3D Corridor B-07](../assets/screenshots/05-3d-corridor-b07.png) |

### 10.2 Scoped Image Access (`photo_image()`, `api.py` L894-L900)

Captured photographs often show sensitive land acquisition parcels, military crossings, or utility infrastructure. They are **never exposed via public unauthenticated CDN links**:

```python
@app.get(V1 + '/projects/{project_id}/field-evidence/{photo_id}/image')
def photo_image(project_id: str, photo_id: str, user: Actor):
    project = authorize(repo.read(project_id), user)
    photo = find(project['photos'], photo_id)
    if project['members'][user] not in EDITOR and photo['actor'] != user:
        raise HTTPException(404, 'Record not found.')
    return Response(get_blob(photo['key']), media_type=photo['mime'])
```

- A `'field'` member can download **only** photographs they uploaded (`photo['actor'] == user`). Attempting to fetch another inspector's photo ID returns `HTTP 404` (`'Record not found.'`) to eliminate existence leakage.
- In `FieldWorkspace` (`field.tsx` L21-L34), authenticated previews fetch `/field-evidence/{photo.id}/image` with the Bearer JWT via `raw(...)` (`api.ts`), convert the response stream to an object URL (`URL.createObjectURL(blob)`), and revoke it on unmount—meaning `<img>` tags never need session tokens leaked in query strings (`?token=...`).

### 10.3 Officer Review Decision & Task State Rollup (`photo_review()`, `api.py` L903-L920)

Officers (`EDITOR`: `owner`, `expert`, `reviewer`) adjudicate every `'pending'` photograph via `POST /api/v1/projects/{id}/field-evidence/{photo_id}/review` with `PhotoReview(action: 'verified' | 'rejected', reason: str(3..1200))`:
- Rejects double-review attempts with `HTTP 409` (`"Evidence has already been reviewed."`).
- Sets `review_reason`, `reviewed_at`, `reviewed_by` on the evidence record.
- Recomputes the parent task's state across all attached photographs (`L917-L918`):
  ```python
  states = {item['state'] for item in project['photos'] if item['task'] == task['id']}
  task['state'] = 'submitted' if 'pending' in states else 'verified' if 'verified' in states else 'rejected'
  ```
- **Lifecycle Consequence:**
  - If all photos are `'rejected'`, `task['state']` becomes `'rejected'`, keeping the capture form open on the engineer's phone (`task.state !== 'verified'` at `field.tsx` L151) so they can capture a clear replacement.
  - Once at least one photo is `'verified'` and no pending items remain, `task['state']` locks to `'verified'`, hiding the capture form cleanly on mobile and enforcing `HTTP 409` (`"This task is already verified."`) server-side (`api.py` L879-L880).
- Every review emits an immutable `field.reviewed` row into PostgreSQL `marg.audit` (protected by `audit_append_only` trigger forbidding `UPDATE`, `DELETE`, or `TRUNCATE`) and triggers `public.marg_events` Realtime refresh.

---

## 11. Complete Data Contracts, API Reference & Verification Ledger

### 11.1 Client & Server Data Schemas

| Entity | Primary Keys & Exact Field Definitions | Where Persisted / Validated |
|---|---|---|
| **Field `Task` (Create Payload)** | `title` (`3..160`), `assignee` (`1..120`), `asset` (optional), `observation` (optional), `crossing` (optional), `latitude` (`[-90..90]`), `longitude` (`[-180..180]`), `radius` (`float`, `10..50000`, default `100`), `accuracy` (`float`, `5..5000`, default `30`), `notes` (`0..1000`) | Pydantic `Task` (`api.py`); stored in `project['tasks']` + PostGIS `marg.marg_locations` (`kind='task'`) |
| **`Capture` (`IndexedDB`)** | `{ user: string, project: string, task: string, id: string, file: File, captured: string, notes: string, location?: { latitude: number, longitude: number, accuracy: number, timestamp: number } }` | Browser `IndexedDB` `'marg-field'` v2, store `'captures'`, index `userProject: ['user', 'project']` (`offline.ts` L4-L7) |
| **`TaskCache` (`IndexedDB`)** | `{ id: string (\`${user}:${project.id}\`), user: string, project: ProjectCard, tasks: Task[] }` | Browser `IndexedDB` `'marg-field'` v2, store `'tasks'`, index `'user'` (`offline.ts` L8-L10) |
| **`Photo` (Public API Output)** | `{ id, task, capture_id, sha256, mime, width, height, actor, captured, located, received, point: [lng, lat] \| null, accuracy, distance, location: 'within'\|'uncertain'\|'outside'\|'unverified', state: 'pending'\|'verified'\|'rejected', notes, review_reason?, reviewed_at?, reviewed_by? }` | Returned by `public_photo()` (`api.py`); strips internal `key` and `signature` |

### 11.2 Complete Field Evidence REST API Matrix

| Method & Endpoint | Caller Role | Request Content | Status Codes & Behavior |
|---|---|---|---|
| `POST /api/v1/projects/{pid}/field-tasks` | `EDITOR` | JSON `Task` | **`201`** task created + `marg.marg_locations` synced; `422` if assignee is non-member or `asset != finding['check']['asset']`. |
| `POST /api/v1/projects/{pid}/field-tasks/{tid}/evidence` | Assigned `user` (`task['assignee'] == user`) | `multipart/form-data`: `file`, `capture_id` (UUID), `consent` (`true`), `captured` (ISO TZ), optional `located`/`latitude`/`longitude`/`accuracy`/`notes` | **`201`** evidence stored (`public_photo`); `201` idempotent retry with identical `request_signature`; **`403`** non-assignee; **`409`** mutated `capture_id` or `verified` task; **`413`** `> 24 MiB`; **`415`** non-image MIME; **`422`** missing consent/TZ/corrupt image/future clock. |
| `GET /api/v1/projects/{pid}/field-evidence/{photo_id}/image` | `EDITOR` or uploading `photo['actor']` | Query/path only + `Authorization: Bearer <JWT>` (shared mode) | **`200`** raw bytes with verified MIME header (`image/jpeg\|png\|webp`); **`404`** unauthorized peer field engineer. |
| `POST /api/v1/projects/{pid}/field-evidence/{photo_id}/review` | `EDITOR` | JSON `{"action": "verified" \| "rejected", "reason": "..."}` (`3..1200` chars) | **`200`** updated `public_photo` + recalculated `task['state']` + `field.reviewed` audit event; **`409`** if already reviewed; **`403`** if `'field'` role tries self-verification. |

### 11.3 Automated & Browser Verification Ledger (Observed Results)

Every check listed below was verified against the live codebase (`docs/audit/09_MOBILE_PWA_AUDIT.md`, `backend/tests/test_workflow.py`, `backend/tests/test_shared_live.py`, and `docs/hackathon-dossier/tools/generate_qr.py`):

| Verification Domain | Test Case / Check | Observed Verification Result |
|---|---|---|
| **Offline Retry Idempotency** | `test_field_retry_and_geofence` (`test_workflow.py` L124-L144) | Retrying `capture_id` `'10000000-...-0011'` with identical PNG & payload returned **`201`** referencing the same `photo['id']` (no duplicate created); mutating `notes` on the same `capture_id` returned **`409`**. |
| **Geofence State Boundaries** | `location_status()` unit assertions (`L141-L143`) | Verified `within` (`0.0 m`, `±10 m` on `100 m`), `uncertain` (`95 m`, `±10 m`), `outside` (`111 m`, `±10 m`), and `unverified` (`±31 m > 30 m` max accuracy). |
| **Role Containment & Privacy** | `test_workflow.py` L155-L171 & API checks | Confirmed `assignee` check (`403`), cross-asset mismatch (`422`), cross-tenant `other` project (`404`), and image roundtrip byte equality. |
| **PostGIS `ST_Distance` Live** | `test_shared_live.py` (`Supabase` PostgreSQL `3.3.7`) | Verified `marg.marg_locations` (`kind='task'`) spatial insert + live PostGIS `ST_Distance` computation returning exact `0.0 m` (`within`) on live shared database. |
| **Mobile Chromium E2E (`390×844`)** | Headless Chromium walkthrough (`08-field-mobile.png`) | Verified single-column layout (`html` width `375.2 px <= 390 px`, zero horizontal overflow, `25.34 px` brand-to-menu clearance), selected `Inspect bridge approach`, uploaded `site-photo.png`, saw `Pending · Unverified` + `128×128` private image load, and officer `Verify photo` -> `Verified`. |
| **Backend Regression Suite** | `pytest -q` (`backend/tests/`) | **`56 passed` in `21.58 s`** (after adding `DEMO_ID` direct-overview auto-seed recovery). |
| **Frontend Build & TypeCheck** | `npx tsc --noEmit && npm run build` | **`0` TypeScript errors**, Vite/Turbopack Next.js `16.5.0` static export completed (`3.0 s` compile, `5.6 s` typecheck, incl. `lib/qr.ts`). |
| **QR Matrix Decode Validation** | `generate_qr.py` + `cv2.QRCodeDetector` | Both `qr_field_workspaces.png` (`https://marg.24070579.workers.dev/field`) and `qr_projects_portfolio.png` (`https://marg.24070579.workers.dev/projects`) decoded identically (`100%` exact byte match); in-app `qr.ts` shares identical ISO/IEC 18004 ECC-M encoding across Versions `1`–`9`. |
| **Physical Device Boundary (Explicit Disclosure)** | Physical iOS/Android phone hardware (`09_MOBILE_PWA_AUDIT.md` L22) | Native physical lens focus (`capture="environment"`), live physical GPS chip multipath in the field, iOS/Android Add-to-Home-Screen install prompt, and real cellular airplane-mode-to-LTE outbox replay are architectural behaviors in `field.tsx`/`sw.js`/`offline.ts` pending physical handset QA on the live HTTPS deployment (`marg.24070579.workers.dev`). |

---

## 12. QR Encoder Architecture & Field Troubleshooting Runbook

### 12.1 Pure-Python Zero-Dependency ISO/IEC 18004 QR Pipeline (`tools/generate_qr.py`)

Rather than embedding opaque third-party website screenshots or external API calls, MARG builds its mobile access QR cards inside the repository via [`docs/hackathon-dossier/tools/generate_qr.py`](file:///d:/MARG.io/docs/hackathon-dossier/tools/generate_qr.py):

1. **Byte-Mode Bitstream Construction (`_encode_bytes_m` / `qr.ts`):** Selects the smallest ISO/IEC 18004 Error Correction Level `M` matrix (`Version 3: 29×29` for `/field` and `/projects`, up to `Version 9: 53×53` in `frontend/src/lib/qr.ts` for live `/projects/<uuid>/field?task=<uuid>` URLs), encodes mode indicator `0100`, 8-bit character count, UTF-8 payload bytes, 4-bit terminator, and `0xEC`/`0x11` alternating pad codewords.
2. **Reed-Solomon GF(256) Parity (`_rs_remainder`):** Computes error-correction codewords over $GF(2^8)$ with primitive polynomial `0x11D` (`x^8 + x^4 + x^3 + x^2 + 1`), interleaving data and ECC blocks according to ISO Block Group tables (`g1` & `g2`).
3. **Matrix Construction & Penalty Optimization (`_build_matrix`):** Places finder patterns (`7×7`), alignment squares, timing lines, dark module (`4*V + 9, 8`), zigzag bitstream, and evaluates all 8 ISO mask patterns across Rules 1–4 (`5+` run, `2×2` block, `1:1:3:1:1` ratio, dark proportion), writing MSB-first BCH(15,5) format bits (`^ 0x5412`) around both copies.
4. **High-Contrast Framing & OpenCV Gate (`render_qr_card`, `verify_qr_with_cv2`):** Renders `#10263f` Navy modules on crisp `#ffffff` with a minimum 4-module white quiet zone and immediately asserts `cv2.QRCodeDetector().detectAndDecode(frame) == expected_url` on the saved PNG artifact.

### 12.2 Field Engineer & Evaluator Troubleshooting Runbook

| Observed Symptom on Phone | Probable Technical Cause | Verified Resolution / Action |
|---|---|---|
| **Tapping `Get location` immediately shows `"Location unavailable"`** | Browser opened over plain `http://` LAN IP instead of `https://` / `localhost`, OR OS denied browser location permission. | Scan the QR card pointing to HTTPS (`https://marg.24070579.workers.dev/...`), grant browser location access in phone Site Settings, or add explanation in `Notes` and submit as `Location unverified`. |
| **Photo uploads cleanly, badge shows `Location unverified` even though GPS fixed** | Either device GPS accuracy (`accuracy`) exceeded task `max_accuracy` (`30 m` default) OR `> 60 seconds` elapsed between tapping `Get location` and submitting the form (`location_status()` L829). | Step into open sky away from bridge soffit, tap **`Get location` again** until `accuracy <= 30 m`, then attach photo and submit immediately within 60 seconds. |
| **Error banner `"Photo exceeds 24 MiB."`** | Uncompressed `48 MP` PNG or RAW export exceeded `MAX_BYTES` (`25,165,824 B`). | Switch phone camera to standard `12 MP` JPEG mode (`image/jpeg`), typically `2–5 MiB`, well within the `24 MiB` ceiling. |
| **Error banner `"Offline outbox limit reached (12 photos or 48 MiB)."`** | Total queued captures in `IndexedDB` `'marg-field'` across all projects reached `12` items or `48 MiB`. | Tap **`Sync now`** once back in cellular/Wi-Fi range, or tap **`Discard`** on superseded/blurry test captures inside the `Sync outbox` list. |
| **Button stays `"Save to outbox"` when phone has bars** | Cellular captive portal or captive Wi-Fi reports `navigator.onLine === false` or API unreachable. | Keep photos queued safely in `IndexedDB`, move to stable data coverage, and tap **`Sync now`** (`field.tsx` L142-L149). |
| **Submission returns `"This task is already verified."` (`HTTP 409`)** | An officer already approved a previous photo on this task, locking `task['state'] = 'verified'`. | Discard the redundant queued copy from outbox and ask the reviewing officer to assign a new follow-up task if additional angle views are required. |
| **`/projects/00000000-...-0001/field` shows Login page on local/shared server** | Target deployment is running in `MARG_MODE=shared` (Supabase Auth enabled) rather than zero-auth presentation mode. | Scan the **`/field` QR card** instead (`https://marg.24070579.workers.dev/field`), sign in (or click Demo login when `MARG_ENABLE_DEMO_LOGIN=1`), and tap your corridor card to open its `/field` workspace. |
