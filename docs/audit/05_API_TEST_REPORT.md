# API & Integration Test Matrix

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

Combined results observed across `backend/tests/test_workflow.py`, `test_shared_live.py` (shared Supabase mode), local edge-case audit, and live browser network tracing.

| Method | Route | Verified Status Codes | Notes |
| --- | --- | --- | --- |
| GET | `/health` | `200` | Verified in both `local` and `shared` modes |
| GET | `/openapi.json` | `200` | Verified FastAPI schema generation |
| GET | `/docs`, `/redoc` | `200` | Verified locally |
| GET | `/api/v1/projects` | `200`, `401` | `401` verified without/with invalid Bearer token in shared mode |
| POST | `/api/v1/projects` | `201`, `401`, `422` | Verified creation and schema bounds |
| POST | `/api/v1/projects/{id}/banner` | `200`, `422` | Verified PNG, valid SVG, and XSS `<script>` SVG rejection |
| GET | `/api/v1/projects/{id}/banner` | `200`, `404` | Verified CSP sandbox header `default-src 'none'` |
| GET | `/api/v1/projects/{id}` | `200`, `404` | Verified `summary=true`, `field` role projection, and `404` cross-user isolation |
| POST | `/api/v1/projects/{id}/members` | `200` | Verified adding `field` / `officer` user in local & shared modes |
| POST | `/api/v1/projects/{id}/uploads` | `201` (local), `202` (shared), `409`, `422` | Verified multi-file, replacement, corrupt/locked PDF, ZIP bomb/symlink |
| GET | `/api/v1/projects/{id}/jobs/{job_id}` | `200`, `404` | Verified shared polling (`queued`->`completed` / `failed`), `404` cross-user & local mode |
| GET | `/api/v1/projects/{id}/facts` | `200`, `404` | Verified pagination (`limit=200`), search `q`, `key`, `role`, `evidence_only` |
| GET | `/api/v1/projects/{id}/sources/{sid}/evidence` | `200` | Verified `block`, `unresolved=true`, pagination |
| GET | `/api/v1/projects/{id}/sources/{sid}/evidence/{bid}/preview` | `200` | Verified Poppler PNG render with orange bbox overlay in browser & pytest |
| POST | `/api/v1/projects/{id}/sources/{sid}/evidence/{bid}/review` | `200`, `409` | Verified mapped/decorative/unreadable + optimistic revision conflict |
| GET | `/api/v1/projects/{id}/sources/{sid}/batches/{first}` | `200`, `404` | Verified gzipped page batch archive download |
| GET | `/api/v1/projects/{id}/sources/{sid}/original` | `200`, `403`, `404` | Verified exact byte download & `403` for `field` role |
| POST | `/api/v1/projects/{id}/validation-runs` | `200` | Verified snapshot reuse when sources/rules unchanged |
| GET | `/api/v1/projects/{id}/revisions/{number}` | `200` | Verified historical check snapshots |
| GET | `/api/v1/projects/{id}/observations` | `200`, `403` | Verified severity/state/asset filters & `403` for `field` role |
| GET | `/api/v1/projects/{id}/observations/{oid}` | `200`, `404` | Verified full proof + `can_resolve` + `404` cross-user isolation |
| POST | `/api/v1/projects/{id}/observations/{oid}/decisions` | `200`, `409` | Verified confirm/resolve + stale `version` `409` |
| POST | `/api/v1/projects/{id}/clauses` | `201` | Verified Ollama 768-dim embedding + pgvector/FTS indexing in shared mode |
| GET | `/api/v1/projects/{id}/clauses` | `200` | Verified FTS (`semantic=false`) and hybrid vector+FTS (`semantic=true`) |
| POST | `/api/v1/projects/{id}/rules` | `201`, `422` | Verified draft rule creation & typed decimal validator |
| POST | `/api/v1/projects/{id}/rules/{rid}/approve` | `200`, `409` | Verified internal rule activation & `409` gate on `minimum` rules |
| POST | `/api/v1/projects/{id}/field-tasks` | `201`, `404`, `422` | Verified PostGIS location insertion & asset consistency check |
| POST | `/api/v1/projects/{id}/field-tasks/{tid}/evidence` | `201`, `409` | Verified idempotency, conflict `409`, PostGIS distance, private bucket upload |
| GET | `/api/v1/projects/{id}/field-evidence/{pid}/image` | `200` | Verified private image retrieval in browser & pytest |
| POST | `/api/v1/projects/{id}/field-evidence/{pid}/review` | `200` | Verified officer photo verification in browser & pytest |
| GET | `/api/v1/projects/{id}/events` | `200` | Verified append-only audit history |
| GET | `/api/v1/projects/{id}/analytics` | `200` | Verified DuckDB execution (`engine: "duckdb"`) in local & shared modes |
| GET | `/api/v1/projects/{id}/exports/{kind}` | `200` | Verified filtered `review` JSON and `facts` CSV with formula-injection quoting |
| GET | `/api/v1/help/{topic}` | `200`, `503` | Verified Gemini help (`200` when disabled/available, `503` on provider error) |
| GET / POST | `/api/v1/projects/{id}/crossings*` | `200`, `201`, `403`, `409`, `422` | Verified list, candidates, register, review, and commercial preview |
