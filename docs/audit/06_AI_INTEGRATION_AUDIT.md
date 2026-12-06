# Gemini & Ollama AI Integration Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. AI Boundaries & Data Governance

- **API Key Hygiene**: `GEMINI_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `MARG_DATABASE_URL` reside exclusively in backend `.env` / server environment. Frontend bundles (`frontend/out`) only receive `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` (verified via grep and built bundle inspection).
- **Zero Confidential Document Leakage to Gemini**: `backend/marg/providers.py:format_hint` sends only two hardcoded generic help strings (`'mapping'` and `'proof'`) — never DPR text, BOQ rates, or project filenames.
- **Local Vector Embeddings (Ollama)**: `providers.embed()` sends registered clause text to the configured `OLLAMA_URL` (`OLLAMA_EMBED_MODEL`, 768 dimensions). Confirmed live connectivity (`OLLAMA_EMBED: OK` via `check_services.py` and live `POST /clauses` + `GET /clauses?semantic=true` in `test_shared_live.py`).
- **Deterministic Core Independence**: All engineering extraction (native PDF/CSV/XLSX/DXF), unit/chainage normalization, BOQ arithmetic, span/width reconciliation, curve checks, and proof generation execute deterministically without requiring Gemini or Ollama.
- **Prompt Injection Defense**: Uploaded documents are treated strictly as untrusted data; extracted text is stored as inert strings/JSON fields and never passed as system/tool instructions to any LLM.

## 2. Failure Mode Testing & Remediation

- **Pre-Fix Defect (`AI-02 / P1`)**: `providers.format_hint()` previously accessed `response.json()['candidates'][0]['content']['parts'][0]['text']` directly without envelope validation, retries, or caching. A `429`/`503` or malformed JSON (e.g. `{"candidates": [null]}`) raised `TypeError` outside `api.py`'s `except (httpx.HTTPError, ValueError, KeyError, IndexError)` handler, risking an unhandled `500`. Live shared integration testing observed a transient `503` from Gemini on `/api/v1/help/mapping`.
- **Implemented Fix**:
  - Updated `providers.format_hint()` with bounded exponential backoff retries (up to 3 attempts on HTTP `429`/`503`), strict dictionary/list/string envelope validation raising `ValueError`, and a 300-second in-memory cache per `(model, question)`.
  - Updated `Repository.clauses()` in `backend/marg/repository.py` so semantic searches (`embedding IS NOT NULL`) supplement with PostgreSQL FTS when fewer than 25 vector matches exist (covering clauses indexed while Ollama was unavailable).
- **Automated Verification (`backend/tests/test_providers.py`)**:
  - 3 parameterized tests for malformed Ollama embedding payloads (`[]`, `[None]`, `[["0"]*768]`) -> `ValueError` (`PASSED`).
  - 4 parameterized tests for malformed Gemini payloads (`{}`, `{"candidates": []}`, `{"candidates": [None]}`, empty `text`) -> `ValueError` (`PASSED`).
  - 1 test verifying transient `429` retry recovery (`PASSED`).
