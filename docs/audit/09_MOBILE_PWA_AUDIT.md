# Mobile PWA & Field Evidence Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. PWA Manifest, Service Worker & Offline Outbox

- **Manifest (`frontend/public/manifest.webmanifest`)**: Declares `"start_url": "/field"`, `"display": "standalone"`, `"scope": "/"`, and `192×192` / `512×512` PNG icons.
- **Service worker (`frontend/public/sw.js`)**: Registered in production builds (`frontend/app/workspace.tsx`), precaches `/` shell + `/_next/static/*` assets, falls back to cached `/` on offline navigation, and keeps API/photo endpoints out of public static cache.
- **IndexedDB outbox (`frontend/src/lib/offline.ts`)**: Version 2 schema creates `user` and `['user', 'project']` indexes on `captures` (`queued(user, project)` uses `userProject` index directly rather than `getAll()`). Enforces 12-photo / 48 MiB outbox limits and idempotent `capture_id` UUIDs.

## 2. Backend & Live Browser Mobile Verification (`390×844`)

- **Geofence & location status (`backend/marg/api.py`, `backend/marg/repository.py`)**:
  - Uses PostGIS `ST_Distance` in shared mode (Haversine fallback in local mode).
  - Tested `within` (`distance + accuracy <= radius`, live PostGIS `0.0 m`), `uncertain` (`95 m` with `±10 m` on `100 m` radius), `outside` (`111 m`), and `unverified` (missing GPS, `accuracy > max_accuracy`, or `|captured - located| > 60s`).
  - Does not claim GPS/timestamps are fraud-proof; preserves device-reported uncertainty for officer verification.
- **Idempotency (`test_field_retry_and_geofence`)**: Retrying the same `capture_id` + payload returns `201` with the original photo ID without creating duplicates; reusing `capture_id` with a modified payload returns `409`.
- **Live mobile browser walkthrough (`390×844`)**:
  - Verified clean single-column responsive layout on `/field` (`html` width `375.2 px <= 390 px`, zero horizontal overflow).
  - Selected `Inspect bridge approach`, attached `site-photo.png`, checked consent, submitted `Queue and sync`, observed `Pending · Unverified` receipt, loaded the private image blob (`128×128`), and recorded officer review `Verify photo` -> state transitioned to `Verified`.

## 3. Open Physical-Device Qualification Items

- Physical iOS/Android Safari/Chrome camera hardware (`capture="environment"`), real GPS accuracy prompts, PWA home-screen install flow, and offline airplane-mode -> reconnect outbox replay on a physical phone were not executed in this headless Chromium environment.
