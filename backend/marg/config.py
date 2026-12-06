from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()
ROOT = Path(os.getenv('MARG_DATA_DIR', '.marg')).resolve()
MODE = os.getenv('MARG_MODE', 'local')
DATABASE = os.getenv('MARG_DATABASE_URL', '')
SUPABASE = os.getenv('SUPABASE_URL', '').rstrip('/')
ANON_KEY = os.getenv('SUPABASE_ANON_KEY', '')
SERVICE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')
BUCKET = 'marg-private'
ORIGINS = [origin.strip().rstrip('/') for origin in os.getenv('MARG_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',') if origin.strip()]
MAX_BYTES = 24 * 1024 * 1024
MAX_PDF_BYTES = 40 * 1024 * 1024

if MODE not in {'local', 'shared'}:
    raise RuntimeError('MARG_MODE must be local or shared')
if MODE == 'shared' and not all((DATABASE, SUPABASE, ANON_KEY, SERVICE_KEY)):
    raise RuntimeError('Shared mode requires PostgreSQL and Supabase configuration')
