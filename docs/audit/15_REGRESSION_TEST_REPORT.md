# Regression Test Report

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. Backend Automated Suite (`pytest`)

Command: `$env:PYTHONPATH = 'backend'; python -m pytest -v backend/tests`

- **Result**: **47 passed, 0 failed** (`45.80 s`, 13 Docling/SWIG deprecation warnings).
- **Coverage breakdown**:
  - `backend/tests/test_providers.py` (**8 passed**):
    - 3 malformed Ollama embedding payload tests (`[]`, `[None]`, `[["0"]*768]`) -> `ValueError`
    - 4 malformed Gemini help payload tests (`{}`, `{"candidates": []}`, `{"candidates": [None]}`, empty `text`) -> `ValueError`
    - 1 transient `429` retry recovery test
  - `backend/tests/test_workflow.py` (**39 passed**):
    - Cross-document span reconciliation (`30 m` vs `25 m` -> `5 m`), officer review, revision replacement, stale decision `409`, filtered exports
    - Ambiguous operands, duplicate headers, reference-system isolation (`unspecified` -> `insufficient_evidence`)
    - Unchanged snapshot reuse (`validation-runs`)
    - Malicious ZIP path traversal quarantine, unsupported file inventory, technical `minimum` rule `409` gate
    - OOXML workbook hidden sheets, formulas (`unresolved`), merged cell preservation
    - Field capture retry idempotency (`201`/`409`), geofence (`within`/`outside`/`uncertain`/`unverified`), repository reopen persistence
    - Mixed PDF selective OCR crop routing, table continuation headers, embedded cost joins (`B01`–`B04`), horizontal curve comparisons (`X04`), 121-page batch checkpointing & recovery
    - Crossing appraisal permissions, candidate matching, vector PDF dimensions, commercial draft preview
    - Indian number formatting (`1,25,000`), ZIP-bomb streaming guard (`safe_zip`), corrupt/encrypted PDFs, empty CSV, CSV formula injection guard (`'=CMD()`), `/health`, `/openapi.json`, `/analytics`, auto-seeding `Western Bypass Corridor` for any user, `POST /auth/demo-session` controls

## 2. Live Shared Infrastructure Integration (`test_shared_live.py`)

- **Result**: **ALL PASSED** against live Supabase PostgreSQL/PostGIS/pgvector/Auth/Storage/Realtime, local Ollama, Gemini API, and live shared worker (`task-239`).

## 3. Frontend Production Build & Browser Acceptance

- **Production build (`npm run build`)**: **PASSED** (`Compiled in 874 ms`, `TypeScript in 3.5 s`, static export `34` static chunks, `0` errors).
- **Headless Chromium E2E (`browser` subagent)**: **PASSED** across landing page (`120` frames), `/about`, `/working`, Supabase Auth `/projects`, all 15 workspace modules, Rev 1 -> Rev 2 drawing replacement, mobile `390×844` field photo capture & officer review, and post-fix re-verification of mobile header spacing (`25.34 px` gap) and 3D Corridor Properties (`Not recorded` for unrecorded dimensions).

## 4. Unexecuted / External Items

- `test/officer_browser_acceptance.py` against a live public Render + Cloudflare Pages HTTPS URL and physical smartphone GPS/camera hardware test were not executed in this local/staging session.
