"""Read-only service checks. Output is safe to share without credentials."""
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import httpx

from . import config
from .repository import Repository, storage_headers


def database():
    with Repository().connect() as db:
        for table in ('workspaces', 'audit', 'ingestion_jobs', 'marg_locations', 'marg_clause_index',
                      'public.marg_members', 'public.marg_events'):
            db.execute(f'SELECT 1 FROM {table} LIMIT 0')
        published = db.execute(
            "SELECT 1 FROM pg_publication_tables WHERE pubname='supabase_realtime' "
            "AND schemaname='public' AND tablename='marg_events'"
        ).fetchone()
        return 'OK (tables and Realtime publication)' if published else 'FAIL (missing Realtime publication)'


def fetch(url, headers=None):
    response = httpx.get(url, headers=headers, timeout=8)
    response.raise_for_status()
    return response.json()


def auth():
    fetch(config.SUPABASE+'/auth/v1/settings', {'apikey':config.ANON_KEY})
    return 'OK (settings reachable)'


def storage():
    bucket = fetch(config.SUPABASE+'/storage/v1/bucket/'+config.BUCKET, storage_headers())
    return 'OK (private bucket)' if bucket.get('public') is False and bucket.get('id') == config.BUCKET else 'FAIL (bucket configuration)'


def ollama():
    model = os.getenv('OLLAMA_EMBED_MODEL')
    if not model:
        return 'DISABLED'
    models = fetch(os.environ['OLLAMA_URL'].rstrip('/')+'/api/tags')['models']
    names = {item['name'] for item in models}
    return 'OK (model installed)' if model in names or model+':latest' in names else 'FAIL (model absent)'


def gemini():
    if os.getenv('MARG_ENABLE_GEMINI') != '1':
        return 'DISABLED'
    fetch('https://generativelanguage.googleapis.com/v1beta/models/'+os.environ['GEMINI_MODEL'],
          {'x-goog-api-key':os.environ['GEMINI_API_KEY']})
    return 'OK (model metadata accessible)'


def renderer():
    subprocess.run([shutil.which('pdftoppm') or 'pdftoppm','-v'], check=True, capture_output=True, timeout=5)
    return 'OK'


def ocr():
    if os.getenv('MARG_ENABLE_OCR') != '1':
        return 'DISABLED'
    binary = shutil.which('tesseract') or 'tesseract'
    proc = subprocess.run([binary, '--version'], check=True, capture_output=True, text=True, timeout=5)
    first_line = (proc.stdout or proc.stderr or '').splitlines()[0].strip() if (proc.stdout or proc.stderr) else 'installed'
    return f'OK ({first_line})'


def probe(entry):
    label, check = entry
    try:
        result = check()
    except httpx.HTTPStatusError as error:
        result = f'FAIL (HTTP {error.response.status_code})'
    except Exception as error:
        result = f'FAIL ({type(error).__name__})'
    return label, result


def main():
    if config.MODE != 'shared':
        print('Shared mode required for Supabase diagnostics.')
        return 1
    checks = dict(PostgreSQL=database, Auth=auth, Storage=storage, Ollama=ollama,
                  Gemini=gemini, Poppler=renderer, OCR=ocr)
    with ThreadPoolExecutor(max_workers=len(checks)) as pool:
        results = list(pool.map(probe, checks.items()))
    for name, result in results:
        print(f'{name}: {result}')
    return int(any(result.startswith('FAIL') for _, result in results))


if __name__ == '__main__':
    raise SystemExit(main())
