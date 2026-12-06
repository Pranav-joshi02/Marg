# Supabase Database & Infrastructure Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. Schema, Extensions, Indexes & Triggers (Verified Live)

Inspected directly against the configured PostgreSQL instance (`config.DATABASE`):

- **Extensions**: `postgis 3.3.7` and `vector 0.8.2` installed in `extensions` schema.
- **Row-Level Security (`rowsecurity = true`)**: Enabled on all 7 tables (`marg.workspaces`, `marg.audit`, `marg.ingestion_jobs`, `marg.marg_locations`, `marg.marg_clause_index`, `public.marg_members`, `public.marg_events`).
- **Schema & Role Grants**:
  - `REVOKE ALL ON SCHEMA marg FROM public, anon, authenticated`.
  - `information_schema.role_table_grants` confirmed `anon` has **0** privileges and `authenticated` has **SELECT only** on `public.marg_members` and `public.marg_events`.
- **RLS Policies**:
  - `public.marg_members` (`marg_members_self`): `SELECT` for `authenticated` where `user_id = (select auth.uid())`.
  - `public.marg_events` (`marg_events_members`): `SELECT` for `authenticated` where `exists (select 1 from public.marg_members where project_id = marg_events.project_id and user_id = (select auth.uid()))`.
- **Triggers**: `audit_append_only` (`BEFORE UPDATE OR DELETE OR TRUNCATE` on `marg.audit`) raises `'Audit events are append-only'`.
- **Indexes**: `audit_project_seq (project_id, seq desc)`, `ingestion_job_claim (state, available_at, lease_until)`, `marg_clause_fts` GIN index, `marg_locations_geo` GIST index, `marg_events_project (project_id, seq)`, `marg_members_user (user_id)`.

## 2. Live Isolation, Storage & Realtime Verification

- **Two-Account Isolation (`test_shared_live.py`)**: Created two isolated Supabase Auth users (`u1`, `u2`), created Project A (`u1`) and Project B (`u2`).
  - Cross-project API reads (`GET /api/v1/projects/{p1_id}` as `u2`) returned `404`.
  - Direct Supabase PostgREST queries with `u2`'s JWT against `public.marg_events?project_id=eq.{p1_id}` returned `[]` (blocked by RLS).
  - Direct PostgREST query with `anon` key against `public.marg_members` returned `401/403`.
- **Private Storage (`marg-private` bucket)**:
  - Verified `public = False`, `file_size_limit = 25165824` (24 MiB).
  - Unauthenticated Storage object requests were rejected (`400/401/403/404`).
  - `field`-role member could read their own field photo (`200`) and received `403` on project DPR source originals.
- **Realtime & PostGIS**:
  - `pg_publication_tables` confirmed `public.marg_events` is published in `supabase_realtime`.
  - `public.marg_events` recorded `project.created`, `revision.changed`, `rule.drafted`, `rule.activated`, `clause.created`, `member.updated`, `field.assigned`, and `field.evidence_committed`.
  - PostGIS `ST_Distance` verified exact metric geofencing (`0.0 m` -> `within`).

## 3. Remediation & Notes

- **Fixed in `backend/marg/repository.py`**: `Repository.clauses()` now performs hybrid vector + PostgreSQL FTS fallback when `embedding` returns fewer than 25 results (covering clauses inserted while Ollama was offline with `embedding IS NULL`).
- **Residual note**: Test runs in the live shared database append immutable audit rows to `marg.audit` (enforced by `audit_append_only`), and `marg.workspaces` rows referenced by `marg.audit` remain unless purged in an authorized maintenance window.
