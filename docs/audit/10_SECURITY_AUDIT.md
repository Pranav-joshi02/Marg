# Security & Data Integrity Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. Verified Security Controls

| Domain | Control Verified | Evidence / Test |
| --- | --- | --- |
| Authentication | Shared mode enforces Supabase Bearer JWT via `/auth/v1/user` | `test_shared_live.py`: missing/invalid token -> `401` |
| Tenant & RBAC isolation | Project membership checked per request; `field` restricted from crossings/observations/originals | `test_shared_live.py` (`404` cross-project, `403` field role) + `test_crossing_permissions_and_drawing_candidates` |
| Database RLS & Grants | `marg` schema revoked from `anon`/`authenticated`; RLS enabled on all 7 tables | Live PostgreSQL `pg_tables`, `pg_policies`, `role_table_grants` + PostgREST `[]` / `401` checks |
| Private Storage | `marg-private` bucket (`public=False`, `24 MiB` limit) | Live Supabase bucket check + unauthenticated object fetch denied |
| Archive / Zip-Bomb Safety | Rejects `..`, absolute paths, drive letters, symlinks, encrypted ZIPs, depth >= 2, and inflated uncompressed streams | `test_inventory_then_gate_unapproved_technical_rule` + `test_indian_number_formatting_and_security_edge_cases` (`safe_zip` streaming byte cap) |
| SVG / XSS & CSP | Rejects `<script`, `javascript:`, `onload=`, `onerror=`, `<foreignobject` in custom SVG banners; serves banners with `CSP: default-src 'none'` | `test_project_banner_auto_assignment_and_custom_upload` |
| CSV Formula Injection | `csv_safe()` prefixes leading `=`, `+`, `-`, `@` with `'` on `/exports/facts` | `test_indian_number_formatting_and_security_edge_cases` (`'=CMD()`) |
| Immutable Audit Trail | `marg.audit` protected by `audit_append_only` trigger (`BEFORE UPDATE OR DELETE OR TRUNCATE`) | Live PostgreSQL `information_schema.triggers` + `test_comparison_proof_revision_and_review` |
| No Arbitrary Rule Code | Rule DSL restricted to `compare`, `minimum`, `product`; technical `minimum` rules gated (`409`); no `eval()` | `test_inventory_then_gate_unapproved_technical_rule` |
| Secret Hygiene | Frontend `out/` & `src/` contain zero Gemini/Service-Role/DB secrets | Grep + built bundle check |
| Frontend Dependencies | `npm audit --omit=dev --json` | `0` vulnerabilities (`info: 0, low: 0, moderate: 0, high: 0, critical: 0`) |

## 2. Fixed & Residual Security Risks

- **Fixed (SEC-01 / P1)**: `safe_zip()` in `backend/marg/extraction.py` previously trusted `item.file_size` in ZIP headers before calling `archive.read(item)`. Replaced with bounded chunked streaming from `archive.open(item)` enforcing cumulative `MAX_BYTES` (`24 MiB`).
- **Residual Note (SEC-02 / P2)**: No API rate limiting middleware is implemented on FastAPI routes (relies on reverse proxy / Render / Cloudflare rate controls), and no external ClamAV malware binary is attached for uploaded files.
- **Residual Note (SEC-03 / P3)**: `pip check` flagged pre-existing unrelated global Python packages (`category-encoders`, `cleanlab`, `jupyter-*`, `numba`) missing optional packages outside `backend/requirements.txt`; MARG should deploy inside its dedicated Docker/virtualenv environment (`backend/requirements.txt`).
