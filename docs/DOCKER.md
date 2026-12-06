# MARG Docker Compose

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Shared workspace with hosted Supabase

When the repository root `.env` already contains shared-mode settings, plain `docker compose up --build -d --wait` selects the shared stack if that file also contains the following entries. The frontend receives the public authentication settings at build time. The API and worker use the same PostgreSQL database and private object storage. Existing SQLite projects belong to the local stack and require a separate migration to appear in a shared project.

```dotenv
COMPOSE_PATH_SEPARATOR=,
COMPOSE_FILE=compose.yaml,compose.shared.yaml
```

1. Apply `supabase/migrations/202612020001_marg.sql` once to your Supabase project using the SQL editor or migrations tooling. Create Auth users in the Supabase project before signing into MARG.
2. Copy `.env.compose.shared.example` to `.env.compose.shared`. Fill in the database DSN, Supabase URL, anon key, and service role key. Use the PostgreSQL connection URI from Supabase with access to the migration objects and SSL enabled as appropriate. Only the browser URL and anon key are included in the frontend image.
3. Start the services from the repository root.

```powershell
Copy-Item .env.compose.shared.example .env.compose.shared
# Edit .env.compose.shared before starting the services.
docker compose --env-file .env.compose.shared -f compose.yaml -f compose.shared.yaml up --build -d --wait
docker compose --env-file .env.compose.shared -f compose.yaml -f compose.shared.yaml logs -f backend worker
```

The shared portal defaults to [localhost:8081](http://localhost:8081/projects) with the supplied example. The worker reuses the backend image and processes uploads from the persisted queue. The API health check waits for the migrated project table. Rebuild the frontend after changing its Supabase URL or anon key. Keep `.env.compose.shared` private.

## Shared workspace with local Supabase

The Supabase CLI runs the official local containers for database, Auth, Storage and Realtime. Start it from this repository so it discovers the existing migration. Run `init` once when `supabase/config.toml` is absent.

```powershell
npx supabase init
npx supabase start
npx supabase status
```

Use the reported anon and service role keys in `.env.compose.shared`. On Docker Desktop, use the container-to-host URLs for the backend and worker and the browser URL for the frontend. Typical local ports are shown below. Copy the DSN from the CLI output and change only its hostname.

```dotenv
SUPABASE_URL=http://host.docker.internal:54321
MARG_PUBLIC_SUPABASE_URL=http://localhost:54321
MARG_DATABASE_URL=postgresql://postgres:postgres@host.docker.internal:54322/postgres
```

Run the same shared Compose command as above. On native Linux Docker Engine, add `-f compose.host-gateway.yaml` after `-f compose.shared.yaml` to enable the host gateway alias. Open the Supabase Studio URL shown by the CLI to create a local Auth user. The CLI manages the Supabase containers independently from the MARG containers.

## Optional OCR, Ollama and Gemini

- The backend Docker image pre-installs Poppler (`pdftoppm`) and `tesseract-ocr` (`tesseract-ocr-eng`). Local and shared Compose enable `MARG_ENABLE_OCR=1` with `OMP_THREAD_LIMIT=1` by default to keep CPU and memory bounded; set `MARG_ENABLE_OCR=0` to disable OCR.
- To enable semantic clause search in shared mode, set `OLLAMA_EMBED_MODEL=nomic-embed-text` in `.env.compose.shared` and start the Ollama profile. The database expects a model that returns 768 dimensions.

```powershell
docker compose --env-file .env.compose.shared -f compose.yaml -f compose.shared.yaml --profile ollama up --build -d --wait
docker compose --env-file .env.compose.shared -f compose.yaml -f compose.shared.yaml --profile ollama exec ollama ollama pull nomic-embed-text
```

- To enable Gemini for generic product help, set `MARG_ENABLE_GEMINI=1`, `GEMINI_API_KEY`, and `GEMINI_MODEL` in the Compose env file. The API calls the hosted Gemini service.
- Keep the default loopback binding for local development. To use the PWA camera and location features from another device, host shared mode behind HTTPS and provide a browser-reachable Supabase URL.

[Supabase local development](https://supabase.com/docs/guides/local-development) · [Docker Compose file merging](https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/) · [Ollama embedding model](https://ollama.com/library/nomic-embed-text)

## Parsing coverage and local evaluation

The local Compose stack uses SQLite and filesystem storage. Native parsing, PDF previews, coverage inspection and officer review run without account credentials. The backend image installs Poppler and Tesseract OCR (`tesseract-ocr-eng`). For a host Python installation, put `pdftoppm` and `tesseract` on PATH to enable rendered-page inspection, previews, and OCR.

New PDF uploads expose extraction coverage under Source evidence. Filter for items awaiting review, open a source page, and inspect the highlighted region. An officer can record verified fields, retain a region for additional rows, or classify it as decorative or unreadable. Reviewed field values retain the evidence block ID and create a new audit revision. Use source replacement to reprocess a previously imported original while retaining its earlier checks.

To run the synthetic field-assignment benchmark from the backend directory:

```powershell
python -m marg.evaluate_parsing ../fixtures/parsing-reference.json
```

For a representative evaluation, create a manifest with one entry per held-out PDF. Label every occurrence of the selected fields with its normalized asset, key, value and unit. File paths resolve relative to the manifest. Optional region labels use a one-based page number, a normalized top-left-origin bounding box and a list of acceptable extracted field names. The evaluator reports exact field matches, unmatched labelled regions, misses on unflagged pages, review workload and processing time. The bundled example scores six native dimensions; it contains no region ground truth.
