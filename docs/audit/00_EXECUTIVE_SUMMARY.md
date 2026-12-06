# MARG Comprehensive Engineering Audit — Executive Summary

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**Audit Date:** 5 December 2026  
**Verdict:** **CONDITIONAL GO (Staging / Local Jury Demo Ready; Physical-Device & Public HTTPS Smoke Pending)**

## Key Verification Results

- **Backend Automated Suite (`pytest`)**: **47 / 47 passed** (`45.80 s`), including regression tests covering ZIP-bomb streaming defense, Indian lakhs/crores number normalization, malformed Gemini JSON/429 resilience, encrypted/corrupt PDFs, CSV formula injection, auto-seeding `Western Bypass Corridor` for every user, `POST /auth/demo-session` controls, `/health`, `/openapi.json`, and `/analytics`.
- **Live Shared Infrastructure (`test_shared_live.py` & `check_services.py`)**: Verified live **Supabase PostgreSQL** (`PostGIS 3.3.7`, `pgvector 0.8.2`, `rowsecurity = true` on all 7 tables, `audit_append_only` trigger), **two-account Supabase Auth & PostgREST RLS isolation**, **private Storage bucket (`marg-private`)**, **Realtime `marg_events`**, **live ingestion worker + expired-lease reclaim**, **local Ollama 768-dim embeddings**, **Gemini API**, **Poppler `pdftoppm`**, **Docling `2.156.0` + RapidOCR `3.10.0`**, and **DuckDB `1.4.3`**.
- **Large-Scale DPR Benchmark (`test/Synthetic_DPR_NH999_Master.pdf`)**: Extracted **1,614 pages** in **173.446 s** (`0.107 s/page`, `68` checkpointed batches, `27,874` blocks/facts, `80.94 MiB` Python `tracemalloc` peak) and validated **2,897 checks** across **90 assets** in **0.987 s**.
- **Frontend Production Build & Live Browser Audit**: `next build` (`16.5.0`) + TypeScript succeeded cleanly (`0` errors; `0` `npm audit` production vulnerabilities). Live headless Chromium verified all public routes (`/`, `/about`, `/working`), 120-frame scroll animation, Supabase Auth login, all 15 workspace modules (ECharts, MapLibre/deck.gl, Cytoscape, Three.js 3D Corridor, Crossing Appraisal, Observation Proof Drawer with PDF bbox highlight, Revision replacement), and `390×844` mobile field capture & officer verification.
- **Defects Resolved**: Fixed 7 concrete issues (`SEC-01` ZIP-bomb streaming guard, `VAL-01` Indian number format normalization, `AI-02` Gemini retry/envelope/cache + hybrid clause search, `UI-01` mobile `390px` header overlap, `DATA-01` 3D Corridor fabricated dimension fallback + non-spatial BOQ pin clutter + 30fps idle re-renders + 200-fact cap, `GIS-01` chainage-only schematic fallback, and `UX-01` banner pre-validation).

## Remaining Qualification Caveats

1. Physical smartphone HTTPS camera/GPS & offline airplane-mode outbox replay were tested in headless Chromium (`390×844`), not on a physical handset.
2. Independent real-world NHAI DPR volumes and official IRC/MoRTH clause corpora were absent from the workspace; accuracy figures represent synthetic and fixture benchmarks only.
