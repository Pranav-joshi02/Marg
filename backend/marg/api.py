from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import PurePosixPath
from threading import Event, Lock, Thread
from typing import Annotated, Literal
from urllib.parse import quote
from uuid import NAMESPACE_URL, UUID, uuid5
import csv
import json
import math
import os

import httpx
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from PIL import Image
from pydantic import BaseModel, Field, model_validator

from . import config, crossings, providers
from .extraction import ROLE_NAMES, extract, identify, infer_role
from .repository import Repository, get_blob, now, put_blob, uid
from .validation import ALIAS, DEMO_RULES, NUMERIC, boq_coverage, decimal, normalize, revision, revision_checks

Image.MAX_IMAGE_PIXELS = 26_000_000
repo = Repository()
app = FastAPI(title='MARG Evidence API', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=config.ORIGINS, allow_methods=['GET', 'POST'], allow_headers=['Authorization', 'Content-Type'])
V1 = '/api/v1'
EDITOR = {'owner', 'officer'}
READ = EDITOR | {'uploader', 'expert', 'committee', 'auditor'}
ROLES = READ | {'field'}
DEMO_ID = '00000000-0000-4000-8000-000000000001'


@app.middleware('http')
async def request_id(request: Request, call_next):
    request.state.request_id = uid()
    response = await call_next(request)
    response.headers['X-Request-ID'] = request.state.request_id
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@app.exception_handler(HTTPException)
async def api_error(request, error):
    return JSONResponse({'detail': error.detail, 'request_id': request.state.request_id}, status_code=error.status_code, headers=error.headers)


_demo_actor_cache: dict[tuple[str, str], str] = {}


def _demo_credentials() -> tuple[str, str]:
    email = os.getenv('MARG_DEMO_EMAIL', 'demo-presenter@marg.local')
    password = os.getenv('MARG_DEMO_PASSWORD') or sha256(f'marg-demo-auth:{config.SERVICE_KEY}'.encode()).hexdigest()[:24] + 'Aa1!'
    return email, password


def _ensure_demo_user(email: str, password: str, *, sync_password: bool = False) -> str:
    admin_headers = {'apikey': config.SERVICE_KEY, 'Authorization': f'Bearer {config.SERVICE_KEY}', 'Content-Type': 'application/json'}
    created = httpx.post(
        f'{config.SUPABASE}/auth/v1/admin/users',
        headers=admin_headers,
        json={'email': email, 'password': password, 'email_confirm': True},
        timeout=10,
    )
    if created.status_code in (200, 201):
        return str(created.json()['id'])
    listed = httpx.get(
        f'{config.SUPABASE}/auth/v1/admin/users',
        headers=admin_headers,
        params={'filter': email},
        timeout=10,
    )
    listed.raise_for_status()
    match = next((u for u in listed.json().get('users', []) if u.get('email') == email), None)
    if not match:
        created.raise_for_status()
    if sync_password:
        httpx.put(
            f'{config.SUPABASE}/auth/v1/admin/users/{match["id"]}',
            headers=admin_headers,
            json={'password': password, 'email_confirm': True},
            timeout=10,
        ).raise_for_status()
    return str(match['id'])


def _demo_actor_id() -> str:
    email, password = _demo_credentials()
    cache_key = (config.SUPABASE, email)
    if cached := _demo_actor_cache.get(cache_key):
        return cached
    try:
        user_id = _ensure_demo_user(email, password)
    except (httpx.HTTPError, KeyError, ValueError) as error:
        raise HTTPException(503, 'Demo workspace is temporarily unavailable.') from error
    _demo_actor_cache[cache_key] = user_id
    return user_id


def actor(authorization: Annotated[str | None, Header()] = None):
    if config.MODE == 'local':
        return 'local-reviewer'
    disable_auth = os.getenv('MARG_DISABLE_AUTH') == '1'
    if not authorization or not authorization.startswith('Bearer '):
        if disable_auth:
            return _demo_actor_id()
        raise HTTPException(401, 'Sign in to access the workspace.')
    try:
        result = httpx.get(f'{config.SUPABASE}/auth/v1/user', headers={'apikey': config.ANON_KEY, 'Authorization': authorization}, timeout=8)
    except httpx.RequestError as error:
        if disable_auth:
            return _demo_actor_id()
        raise HTTPException(503, 'Authentication service unavailable.') from error
    if result.status_code >= 500:
        if disable_auth:
            return _demo_actor_id()
        raise HTTPException(503, 'Authentication service unavailable.')
    if result.status_code != 200:
        if disable_auth:
            return _demo_actor_id()
        raise HTTPException(401, 'Session expired or invalid.')
    return str(UUID(result.json()['id']))


Actor = Annotated[str, Depends(actor)]


def authorize(project, user, allowed=None):
    if not project or user not in project['members']:
        raise HTTPException(404, 'Project or record not found.')
    if allowed and project['members'][user] not in allowed:
        raise HTTPException(403, 'Your project role does not allow this action.')
    return project


def find(items, item_id):
    result = next((item for item in items if item['id'] == item_id), None)
    if result is None:
        raise HTTPException(404, 'Record not found.')
    return result


BANNERS = [
    '/banners/civil-dome.svg',
    '/banners/crane-mixer.svg',
    '/banners/engineering-desk.svg',
    '/banners/skyline-airlift.svg',
    '/banners/blueprint-site.svg',
    '/banners/drafting-tools.svg',
]


def default_banner(project_id: str, index: int | None = None) -> str:
    if index is not None:
        return BANNERS[index % len(BANNERS)]
    digest = int(sha256(project_id.encode()).hexdigest()[:8], 16)
    return BANNERS[digest % len(BANNERS)]


class NewProject(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    highway: str = Field(default='', max_length=40)
    package: str = Field(default='', max_length=40)
    manifest: list[Literal['schedule', 'report', 'drawing', 'boq', 'alignment']] = Field(default_factory=lambda: ['schedule', 'drawing', 'boq'], max_length=5)
    banner: str | None = Field(default=None, max_length=200)


def new_project(payload, user, project_id=None, demo=False, banner_index=None):
    pid = project_id or uid()
    if payload.banner:
        if payload.banner not in BANNERS:
            raise HTTPException(422, 'Select a valid banner illustration.')
        banner = payload.banner
    else:
        banner = default_banner(pid, banner_index)
    return {'id': pid, 'name': payload.name, 'highway': payload.highway, 'package': payload.package,
            'manifest': list(dict.fromkeys(payload.manifest)), 'members': {user: 'owner'}, 'demo': demo, 'created_at': now(),
            'banner': banner,
            'revision': 0, 'active': [], 'sources': [], 'facts': [], 'assets': [], 'checks': [], 'observations': [],
            'revisions': [], 'tasks': [], 'photos': [], 'clauses': [],
            'rules': [{**rule, 'version': 1, 'state': 'active' if demo else 'draft', 'basis': 'Internal document consistency'}
                      for rule in DEMO_RULES if demo or rule['operator'] == 'product']}


def project_card(project, user):
    return {**{key: project[key] for key in ('id', 'name', 'highway', 'package', 'revision', 'demo', 'created_at')},
            'banner': project.get('banner') or default_banner(project['id']),
            'role': project['members'][user]}


def seed_demo(user):
    project_id = str(uuid5(NAMESPACE_URL, f'marg-demo:{user}')) if repo.pg else DEMO_ID
    if existing := repo.read(project_id):
        return existing
    project = new_project(NewProject(name='Western Bypass Corridor', highway='NH 48', package='PKG-07'), user, project_id, demo=True, banner_index=0)
    from .demo import SOURCES, seed_crossings
    for name, role, data in SOURCES:
        project['sources'].extend(extract(name, data, role, project['id']))
    project['active'] = [s['id'] for s in project['sources']]
    revision(project, project['active'])
    seed_crossings(project)
    project['tasks'].append({'id': uid(), 'title': 'Inspect bridge approach', 'asset': 'design:B-07', 'assignee': user, 'target': [73.792, 18.612],
                             'radius': 100, 'accuracy': 30, 'notes': 'Capture the approach, deck and identification plate.', 'state': 'assigned', 'at': now()})
    try:
        repo.create(project, user)
        return project
    except Exception:
        if loaded := repo.read(project_id):
            return loaded
        raise


@app.get('/health')
def health():
    with repo.connect() as db:
        db.execute('SELECT 1 FROM workspaces LIMIT 1').fetchone()
    return {'status': 'ok', 'mode': config.MODE}


@app.get(V1 + '/projects')
def projects(user: Actor):
    if os.getenv('MARG_SEED_DEMO', '1') == '1':
        seed_demo(user)
    return [project_card(project, user) for project in repo.projects(user)]


@app.post(V1 + '/auth/demo-session')
def demo_session():
    if os.getenv('MARG_ENABLE_DEMO_LOGIN', os.getenv('MARG_SEED_DEMO', '1')) != '1':
        raise HTTPException(403, 'Demo sign-in is disabled on this deployment.')
    if config.MODE != 'shared':
        raise HTTPException(400, 'Local mode does not require authentication.')
    email, password = _demo_credentials()
    try:
        token = httpx.post(
            f'{config.SUPABASE}/auth/v1/token?grant_type=password',
            headers={'apikey': config.ANON_KEY, 'Content-Type': 'application/json'},
            json={'email': email, 'password': password},
            timeout=10,
        )
        if token.status_code != 200:
            _demo_actor_cache[(config.SUPABASE, email)] = _ensure_demo_user(email, password, sync_password=True)
            token = httpx.post(
                f'{config.SUPABASE}/auth/v1/token?grant_type=password',
                headers={'apikey': config.ANON_KEY, 'Content-Type': 'application/json'},
                json={'email': email, 'password': password},
                timeout=10,
            )
        token.raise_for_status()
        payload = token.json()
        return {'access_token': payload['access_token'], 'refresh_token': payload['refresh_token']}
    except (httpx.HTTPError, KeyError, ValueError) as error:
        raise HTTPException(503, 'Demo sign-in is temporarily unavailable.') from error


@app.post(V1 + '/projects', status_code=201)
def create_project(payload: NewProject, user: Actor):
    existing = len(repo.projects(user))
    project = new_project(payload, user, banner_index=existing)
    repo.create(project, user)
    return project_card(project, user)


def validate_banner_image(filename: str, data: bytes) -> str:
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, 'Banner image exceeds 5 MiB.')
    _, mime = identify(filename, data)
    if mime in {'image/png', 'image/jpeg'}:
        try:
            with Image.open(BytesIO(data)) as image:
                image.verify()
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
            raise HTTPException(422, 'The banner image cannot be decoded.') from error
        return mime
    if PurePosixPath(filename.replace('\\', '/')).suffix.lower() == '.svg' or data.lstrip()[:200].startswith((b'<svg', b'<?xml')):
        if b'\x00' in data[:4096]:
            raise HTTPException(415, 'Invalid SVG banner file.')
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError as error:
            raise HTTPException(422, 'SVG banner must be UTF-8 text.') from error
        lowered = text.casefold()
        if '<svg' not in lowered or any(token in lowered for token in ('<script', 'javascript:', 'onload=', 'onerror=', '<foreignobject')):
            raise HTTPException(422, 'Unsafe or invalid SVG banner.')
        return 'image/svg+xml'
    raise HTTPException(415, 'Use an SVG, PNG, or JPEG banner image.')


@app.post(V1 + '/projects/{project_id}/banner')
def upload_banner(project_id: str, user: Actor, file: UploadFile = File(...)):
    project = authorize(repo.read(project_id), user, EDITOR)
    data = file.file.read(5 * 1024 * 1024 + 1)
    name = PurePosixPath((file.filename or 'banner').replace('\\', '/')).name[:240]
    mime = validate_banner_image(name, data)
    digest = sha256(data).hexdigest()
    key = f'{project_id}/banner/{digest}'
    put_blob(key, data, mime)
    with repo.change(project_id, user, 'project.banner_updated') as (latest, event):
        authorize(latest, user, EDITOR)
        latest['banner_asset'] = {'key': key, 'mime': mime, 'sha256': digest}
        latest['banner'] = f'/projects/{project_id}/banner?v={digest[:12]}'
        event['banner'] = latest['banner']
        return {'banner': latest['banner']}


@app.get(V1 + '/projects/{project_id}/banner')
def project_banner(project_id: str, user: Actor):
    project = authorize(repo.read(project_id), user)
    asset = project.get('banner_asset')
    if not asset:
        raise HTTPException(404, 'Custom project banner not found.')
    return Response(get_blob(asset['key']), media_type=asset['mime'],
                    headers={'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'"})


def public_source(source):
    result = {k: v for k, v in source.items() if k not in {'blocks', 'records', 'key', 'geometry', 'page_batches', 'continuation_header'}}
    if source.get('page_batches'):
        result['page_batches'] = [{k:v for k,v in batch.items() if k != 'key'} for batch in source['page_batches']]
    return dict(result, evidence_count=len(source['blocks']))


@app.get(V1 + '/projects/{project_id}/sources/{source_id}/batches/{first}')
def evidence_batch(project_id: str, source_id: str, first: int, user: Actor):
    project = authorize(repo.read(project_id), user, READ)
    source = find(project['sources'], source_id)
    for batch in source.get('page_batches', ()):
        if batch['first'] == first:
            return file_response(get_blob(batch['key']), f"pages-{first}-{batch['last']}.json.gz", 'application/gzip')
    raise HTTPException(404, 'Evidence batch not found.')


def public_photo(photo):
    return {k: v for k, v in photo.items() if k != 'key'}


@app.get(V1 + '/projects/{project_id}')
def overview(project_id: str, user: Actor, summary: bool = False):
    if project_id == DEMO_ID and not repo.pg and os.getenv('MARG_SEED_DEMO', '1') == '1':
        seed_demo(user)
    project = authorize(repo.read(project_id), user)
    tasks = [task for task in project['tasks'] if task['assignee'] == user or project['members'][user] in EDITOR]
    photos = [public_photo(photo) for photo in project['photos'] if any(task['id'] == photo['task'] for task in tasks)]
    result = {**project_card(project, user), 'viewer': user, 'tasks': tasks, 'photos': photos}
    if project['members'][user] == 'field':
        return result
    sources = [public_source(s) for s in project['sources']]
    geometry = [item for s in project['sources'] if s['id'] in project['active'] and s['role'] == 'alignment' for item in s['geometry']]
    checks, observations = project['checks'], project['observations']
    if summary:
        current = [o for o in observations if o['current']]
        result['audit_summary'] = {'checks': len(checks), 'completed': sum(c['outcome'] in ('pass', 'fail') for c in checks),
                                   'current': len(current), 'awaiting': sum(o['state'] == 'machine_proposed' for o in current),
                                   'affected_assets': sorted({o['check']['asset'] for o in current if o['check']['asset']})}
        observations = [{**o, 'check': dict(o['check'], inputs=[]), 'history': []} for o in current[:5]]
        checks = []
    return {**result, 'crossing_reviews': sum(len(c['history']) for c in project.get('crossings', [])), 'manifest': project['manifest'], 'assets': project['assets'], 'checks': checks,
            'sources': sources, 'active': project['active'], 'observations': observations,
            'boq_coverage': project.get('boq_coverage') or boq_coverage(project),
            'revisions': [{k: v for k, v in rev.items() if k not in ('checks', 'result_ids', 'result_set', 'policy')} for rev in (project['revisions'][-1:] if summary else project['revisions'])],
            'geojson': {'type': 'FeatureCollection', 'features': geometry}, 'rules': project['rules'],
            'fact_count': len(project['facts']), 'members': project['members'] if project['members'][user] in EDITOR else {}}


class Member(BaseModel):
    user_id: UUID
    role: Literal['officer', 'uploader', 'expert', 'field', 'committee', 'auditor']


@app.post(V1 + '/projects/{project_id}/members')
def member(project_id: str, payload: Member, user: Actor):
    with repo.change(project_id, user, 'member.updated') as (project, event):
        authorize(project, user, {'owner'})
        target = str(payload.user_id)
        if project['members'].get(target) == 'owner':
            raise HTTPException(409, 'The owner role cannot be reassigned here.')
        project['members'][target] = payload.role
        event.update(user_id=target, role=payload.role)
        return event


_worker_lock = Lock()
_worker_wake = Event()
_worker_started = False


def _run_inprocess_worker():
    from . import worker
    while True:
        _worker_wake.wait(timeout=30)
        _worker_wake.clear()
        while True:
            try:
                job = repo.claim_ingestion()
            except Exception:
                break
            if not job:
                break
            try:
                worker.process(job)
            except HTTPException as error:
                repo.fail_ingestion(job, str(error.detail), False)
            except Exception:
                repo.fail_ingestion(job, 'The worker could not process the source.', True)


def _wake_inprocess_worker():
    global _worker_started
    if os.getenv('MARG_INPROCESS_WORKER') != '1' or not repo.pg:
        return
    with _worker_lock:
        if not _worker_started:
            Thread(target=_run_inprocess_worker, daemon=True, name='marg-inprocess-worker').start()
            _worker_started = True
    _worker_wake.set()


@app.post(V1 + '/projects/{project_id}/uploads', status_code=201)
def upload(project_id: str, user: Actor, files: Annotated[list[UploadFile], File()],
           role: Annotated[str, Form()] = 'auto', supersedes: Annotated[str | None, Form()] = None):
    project = authorize(repo.read(project_id), user, EDITOR | {'uploader'})
    if role not in ROLE_NAMES | {'auto'} or not 1 <= len(files) <= 20 or (supersedes and len(files) != 1):
        raise HTTPException(422, 'Select a source role and upload 1–20 files. Revisions take one replacement file.')
    replaced = find(project['sources'], supersedes) if supersedes else None
    if replaced and (supersedes not in project['active'] or replaced['parent']):
        raise HTTPException(409, 'Select an active top-level source to replace.')
    budget = config.MAX_BYTES
    if len(files) == 1:
        header = files[0].file.read(5)
        files[0].file.seek(0)
        if header == b'%PDF-':
            budget = config.MAX_PDF_BYTES
    batches = []
    for file in files:
        data = file.file.read(budget + 1)
        if len(data) > budget:
            raise HTTPException(413, 'Upload exceeds the limit: 40 MiB for one PDF, or 24 MiB combined for other uploads.')
        budget -= len(data)
        name = PurePosixPath((file.filename or 'unknown').replace('\\', '/')).name[:240]
        batches.append((name, data, replaced['role'] if replaced else infer_role(name) if role == 'auto' else role))
    if repo.pg:
        staged = []
        for name, data, source_role in batches:
            key = f'{project_id}/sources/{sha256(data).hexdigest()}'
            put_blob(key, data, identify(name, data)[1])
            staged.append({'key': key, 'name': name, 'role': source_role})
        job_id = repo.queue_ingestion(project_id, user, {'sources': staged, 'supersedes': supersedes})
        _wake_inprocess_worker()
        return JSONResponse({'job_id': job_id, 'state': 'queued'}, status_code=202)
    incoming = [source for name, data, source_role in batches for source in extract(name, data, source_role, project_id)]
    return commit_upload(project_id, user, supersedes, incoming)


def commit_upload(project_id, user, supersedes, incoming, job=None):
    with repo.change(project_id, user, 'revision.changed', job=job) as (project, event):
        authorize(project, user, EDITOR | {'uploader'})
        if supersedes:
            if supersedes not in project['active']:
                raise HTTPException(409, 'Another revision replaced this source.')
            if incoming[0]['status'] in {'failed', 'quarantined', 'unsupported'}:
                raise HTTPException(422, 'Replacement could not be parsed. Upload it without replacement to retain it for inspection.')
            incoming[0]['supersedes'] = supersedes
            removed = {supersedes}
            for source in project['sources']:
                if source['parent'] in removed:
                    removed.add(source['id'])
            project['active'] = [item for item in project['active'] if item not in removed]
        existing = {(s['name'], s['role'], s['sha256']): s for s in project['sources'] if s['id'] in project['active'] and not s['parent']}
        new_ids, skip = [], set()
        for src in incoming:
            key = src['name'], src['role'], src['sha256']
            if not supersedes and (src['parent'] in skip or not src['parent'] and key in existing):
                skip.add(src['id'])
                continue
            project['sources'].append(src)
            project['active'].append(src['id'])
            new_ids.append(src['id'])
            if not src['parent']:
                existing[key] = src
        if new_ids:
            revision(project, new_ids)
            event.update(source_ids=new_ids, supersedes=supersedes)
        result = {'revision': project['revision'], 'sources': [public_source(s) for s in incoming if s['id'] in new_ids]}
        if job:
            job['result'] = result
        return result


@app.get(V1 + '/projects/{project_id}/jobs/{job_id}')
def ingestion_job(project_id: str, job_id: str, user: Actor):
    authorize(repo.read(project_id), user, READ)
    job = repo.job(project_id, job_id) if repo.pg else None
    if not job:
        raise HTTPException(404, 'Ingestion job not found.')
    if job['state'] == 'queued':
        _wake_inprocess_worker()
    return job


@app.get(V1 + '/projects/{project_id}/facts')
def get_facts(project_id: str, user: Actor, q: str = '', asset: str = '', source: str = '', offset: int = 0, limit: int = 100, key: str = '', role: str = '', evidence_only: bool = False):
    project = authorize(repo.read(project_id), user, READ)
    matches = fact_rows(project, q, asset, source, key)
    if role:
        matches = [f for f in matches if f['role'] == role]
    if evidence_only:
        matches = [f for f in matches if f['raw'] is not None and f['key'] != 'generic.column header']
    offset, limit = max(0, offset), min(200, max(1, limit))
    return {'data': matches[offset:offset + limit], 'total': len(matches), 'revision': project['revision']}


def fact_rows(project, q, asset, source, key=''):
    return [fact for fact in project['facts'] if (not key or key == fact['key']) and (not asset or asset == fact['asset']) and (not source or source == fact['source'])
            and (not q or q.casefold() in ' '.join(str(fact[k]) for k in ('raw', 'key', 'source_name', 'locator')).casefold())]


@app.get(V1 + '/projects/{project_id}/sources/{source_id}/evidence')
def source_evidence(project_id: str, source_id: str, user: Actor, offset: int = 0, block: str = '', unresolved: bool = False):
    project = authorize(repo.read(project_id), user, READ)
    source = find(project['sources'], source_id)
    start = max(0, offset)
    rows = [b for b in source['blocks'] if b.get('review_required') and not b.get('review')] if unresolved else source['blocks']
    data = [find(source['blocks'], block)] if block else rows[start:start + 100]
    result = {'source': public_source(source), 'data': data, 'total': len(rows)}
    if block:
        result['observations'] = [
            {'id': item['id'], 'title': item['check']['title'], 'revision': item['check']['revision']}
            for item in project['observations']
            if any(f['source'] == source_id and f['id'] == block for f in item['check']['inputs'])
        ]
    return result


class RegionReview(BaseModel):
    revision: int
    disposition: Literal['mapped', 'decorative', 'unreadable']
    reason: str = Field(min_length=3, max_length=1000)
    values: dict[str, str] = Field(default_factory=dict, max_length=32)
    more_rows: bool = False


@app.get(V1 + '/projects/{project_id}/sources/{source_id}/evidence/{block_id}/preview')
def evidence_preview(project_id: str, source_id: str, block_id: str, user: Actor):
    from .pdf_layout import previews
    import re
    project = authorize(repo.read(project_id), user, READ)
    source = find(project['sources'], source_id)
    block = find(source['blocks'], block_id)
    page = re.match(r'^Page (\d+)\b', block['locator'])
    if source['mime'] != 'application/pdf' or not page:
        raise HTTPException(404, 'This item has no PDF page preview.')
    number = int(page[1])
    stream = previews(get_blob(source['key']), number, first=number, scale=1400)
    try:
        image = next(stream)
    finally:
        stream.close()
    if image is None:
        raise HTTPException(503, 'The page renderer is unavailable. Open the original document.')
    if block.get('bbox'):
        from PIL import ImageDraw
        image = image.convert('RGB')
        x,y,r,b = block['bbox']
        ImageDraw.Draw(image).rectangle((x*image.width,y*image.height,r*image.width,b*image.height), outline='#e55517', width=3)
    output = BytesIO()
    image.save(output, format='PNG')
    return Response(output.getvalue(), media_type='image/png', headers={'Cache-Control':'private, no-store'})


@app.post(V1 + '/projects/{project_id}/sources/{source_id}/evidence/{block_id}/review')
def review_region(project_id: str, source_id: str, block_id: str, payload: RegionReview, user: Actor):
    with repo.change(project_id, user, 'extraction.reviewed') as (project, event):
        authorize(project, user, EDITOR)
        source = find(project['sources'], source_id)
        parent = find(source['blocks'], block_id)
        if source_id not in project['active'] or project['revision'] != payload.revision or parent.get('review'):
            raise HTTPException(409, 'Evidence or revision changed. Reload before reviewing.')
        if not parent.get('review_required'):
            raise HTTPException(422, 'Select an unresolved extraction region.')
        if payload.disposition == 'mapped':
            fields = {}
            for alias, raw in payload.values.items():
                key = ALIAS.get(alias)
                if not key or not raw.strip() or len(raw) > 500 or normalize(key, alias, raw)[0] is None:
                    raise HTTPException(422, 'Provide known fields with unambiguous values and units.')
                if key in fields:
                    raise HTTPException(422, 'Each field must have one value.')
                fields[key] = {'id': uid(), 'raw': raw, 'field': alias, 'method': 'officer_verified',
                               'locator': parent['locator'], 'derived_from': block_id}
            if 'asset_id' not in fields or not any(k in NUMERIC for k in fields):
                raise HTTPException(422, 'An asset or item ID and a numeric field are required.')
            source['blocks'].extend(fields.values())
            source['records'].append({'locator': parent['locator'], 'fields': fields})
        elif payload.values:
            raise HTTPException(422, 'Only mapped evidence accepts field values.')
        review = {'actor': user, 'at': now(), 'revision': project['revision'] + 1, **payload.model_dump(exclude={'revision'})}
        if payload.more_rows and payload.disposition == 'mapped':
            parent.setdefault('reviewed_rows', []).append(review)
        else:
            parent['review'] = review
        ledger = source.setdefault('coverage', {})
        ledger['unresolved'] = sum(bool(b.get('review_required') and not b.get('review')) for b in source['blocks'])
        ledger['unreadable'] = sum(b.get('review', {}).get('disposition') == 'unreadable' for b in source['blocks'])
        revision(project, [source_id])
        event.update(source=source_id, block=block_id, disposition=payload.disposition, reason=payload.reason)
        return review


def file_response(data, name, mime='application/octet-stream'):
    return Response(data, media_type=mime, headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(name, safe='')})


@app.get(V1 + '/projects/{project_id}/sources/{source_id}/original')
def source_original(project_id: str, source_id: str, user: Actor):
    project = authorize(repo.read(project_id), user, READ)
    source = find(project['sources'], source_id)
    return file_response(get_blob(source['key']), source['name'])


@app.post(V1 + '/projects/{project_id}/validation-runs')
def run_validation(project_id: str, user: Actor):
    with repo.change(project_id, user, 'check.completed') as (project, event):
        authorize(project, user, EDITOR)
        revision(project, [])
        event['checks'] = len(project['checks'])
        return {'revision': project['revision'], **event}


@app.get(V1 + '/projects/{project_id}/revisions/{number}')
def revision_detail(project_id: str, number: int, user: Actor):
    project = authorize(repo.read(project_id), user, READ)
    snapshot = find(project['revisions'], number)
    return {**{k: v for k, v in snapshot.items() if k not in ('result_ids', 'result_set', 'policy')},
            'checks': revision_checks(project, snapshot)}


class Review(BaseModel):
    action: Literal['confirmed', 'rejected', 'needs_verification', 'clarification_requested', 'resolved', 'reopened']
    reason: str = Field(min_length=3, max_length=2000, pattern=r'\S')
    version: int = Field(ge=1)
    severity: Literal['Critical', 'Major', 'Minor', 'Advisory'] | None = None


def passing_recheck(project, observation):
    if observation.get('revalidation') != 'pass':
        return None
    key = observation.get('result_key', observation['check']['key'])
    matches = [c for c in project['checks'] if c['key'] == key]
    return matches[0] if len(matches) == 1 and matches[0]['outcome'] == 'pass' else None


@app.get(V1 + '/projects/{project_id}/observations')
def observation_page(project_id: str, user: Actor, severity: str = '', state: str = '', asset: str = '', offset: int = 0):
    project = authorize(repo.read(project_id), user, READ)
    rows = [o for o in project['observations'] if (not severity or (o['severity_override'] or o['check']['severity']) == severity)
            and (not state or o['state'] == state) and (not asset or o['check']['asset'] == asset)]
    offset = max(0, offset)
    return {'total': len(rows), 'data': [{**o, 'history': [], 'check': dict(o['check'], inputs=[])}
                                         for o in rows[offset:offset + 50]]}


@app.get(V1 + '/projects/{project_id}/observations/{observation_id}')
def observation_detail(project_id: str, observation_id: str, user: Actor):
    project = authorize(repo.read(project_id), user, READ)
    observation = find(project['observations'], observation_id)
    return {**observation, 'can_resolve': passing_recheck(project, observation) is not None}


@app.post(V1 + '/projects/{project_id}/observations/{observation_id}/decisions')
def decision(project_id: str, observation_id: str, review: Review, user: Actor):
    with repo.change(project_id, user, 'review.changed') as (project, event):
        authorize(project, user, EDITOR)
        item = find(project['observations'], observation_id)
        if item['version'] != review.version:
            raise HTTPException(409, 'The observation has changed. Refresh and retry.')
        if review.action == 'resolved':
            passing = passing_recheck(project, item)
            if passing is None:
                raise HTTPException(409, 'Resolution requires a passing check in the current revision.')
            event.update(check_id=passing['id'], checked_revision=project['revision'])
        previous = item['state']
        item.update(state=review.action, version=item['version'] + 1)
        if review.severity:
            item['severity_override'] = review.severity
        event.update(observation_id=observation_id, prior=previous, action=review.action, reason=review.reason, severity=review.severity)
        item['history'].append({**event, 'actor': user, 'at': now()})
        return item


class Clause(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    edition: str = Field(min_length=1, max_length=60)
    locator: str = Field(min_length=1, max_length=120)
    text: str = Field(min_length=5, max_length=10000)


@app.post(V1 + '/projects/{project_id}/clauses', status_code=201)
def add_clause(project_id: str, payload: Clause, user: Actor):
    authorize(repo.read(project_id), user, {'owner', 'expert'})
    clause = {**payload.model_dump(), 'id': uid(), 'at': now()}
    embedding = None
    if repo.pg:
        try:
            embedding = providers.embed(clause['text'])
        except (httpx.HTTPError, ValueError, KeyError):
            embedding = None
    with repo.change(project_id, user, 'clause.created') as (project, event):
        authorize(project, user, {'owner', 'expert'})
        project['clauses'].append(clause)
        event['clause_id'] = clause['id']
        if repo.pg:
            event['_index'] = (clause, embedding)
    return clause


@app.get(V1 + '/projects/{project_id}/clauses')
def clauses(project_id: str, user: Actor, q: str = '', semantic: bool = False):
    clauses = authorize(repo.read(project_id), user, READ)['clauses']
    if not q:
        return clauses[:100]
    if repo.pg:
        embedding = None
        if semantic:
            try:
                embedding = providers.embed(q)
            except (httpx.HTTPError, ValueError, KeyError):
                pass
        ids = repo.clauses(project_id, q, embedding)
        by_id = {item['id']: item for item in clauses}
        return [by_id[item_id] for item_id in ids if item_id in by_id]
    return [clause for clause in clauses if all(word.casefold() in ' '.join([clause['title'], clause['locator'], clause['text']]).casefold() for word in q.split())][:25]


class Rule(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    operator: Literal['compare', 'minimum', 'product']
    field: str
    tolerance: str = Field(max_length=32)
    severity: Literal['Critical', 'Major', 'Minor', 'Advisory']
    minimum: str | None = Field(default=None, max_length=32)
    clause: str | None = None
    basis: str = Field(min_length=5, max_length=300)

    @model_validator(mode='after')
    def typed(self):
        tolerance = decimal(self.tolerance)
        if self.field not in NUMERIC or tolerance is None or tolerance < 0:
            raise ValueError('A known numeric field and nonnegative decimal tolerance are required.')
        if self.operator == 'minimum' and (not self.clause or decimal(self.minimum) is None):
            raise ValueError('Technical minimum rules require a registered clause and numeric minimum.')
        if self.operator == 'product' and self.field != 'amount':
            raise ValueError('The product operator compares declared amount against quantity × rate.')
        return self


@app.post(V1 + '/projects/{project_id}/rules', status_code=201)
def create_rule(project_id: str, payload: Rule, user: Actor):
    with repo.change(project_id, user, 'rule.drafted') as (project, event):
        authorize(project, user, {'owner', 'expert'})
        if payload.clause:
            find(project['clauses'], payload.clause)
        rule = {**payload.model_dump(), 'id': uid(), 'state': 'draft', 'version': 1, 'author': user}
        project['rules'].append(rule)
        event['rule_id'] = rule['id']
        return rule


class Approval(BaseModel):
    reason: str = Field(min_length=6, max_length=1200, pattern=r'\S')


@app.post(V1 + '/projects/{project_id}/rules/{rule_id}/approve')
def approve_rule(project_id: str, rule_id: str, payload: Approval, user: Actor):
    with repo.change(project_id, user, 'rule.activated') as (project, event):
        authorize(project, user, {'owner', 'expert'})
        rule = find(project['rules'], rule_id)
        if rule['state'] != 'draft':
            raise HTTPException(409, 'Only draft rules can be activated.')
        if rule['operator'] == 'minimum':
            raise HTTPException(409, 'Technical rules require an approved applicability model and independent fixture verification.')
        rule.update(state='active', approved_by=user, approved_at=now(), approval_reason=payload.reason)
        revision(project, [])
        event.update(rule_id=rule_id, reason=payload.reason)
        return rule


class Task(BaseModel):
    crossing: str | None = None
    observation: str | None = None
    title: str = Field(min_length=3, max_length=150)
    asset: str | None = None
    assignee: str
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    radius: float = Field(default=100, ge=5, le=5000)
    accuracy: float = Field(default=30, ge=1, le=1000)
    notes: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError('Provide both target coordinates or leave both blank.')
        return self


@app.post(V1 + '/projects/{project_id}/field-tasks', status_code=201)
def assign(project_id: str, payload: Task, user: Actor):
    with repo.change(project_id, user, 'field.assigned') as (project, event):
        authorize(project, user, EDITOR)
        if project['members'].get(payload.assignee) not in EDITOR | {'field'}:
            raise HTTPException(422, 'Select an assigned field engineer or officer.')
        if payload.crossing:
            find(project.get('crossings', []), payload.crossing)
        asset_id = payload.asset
        if payload.observation:
            finding = find(project['observations'], payload.observation)
            finding_asset = finding['check']['asset']
            if asset_id and finding_asset and asset_id != finding_asset:
                raise HTTPException(422, 'The assignment asset must match the linked finding.')
            asset_id = asset_id or finding_asset
        asset = find(project['assets'], asset_id) if asset_id else None
        point = [payload.longitude, payload.latitude] if payload.latitude is not None else asset['point'] if asset else None
        task = {**payload.model_dump(exclude={'latitude', 'longitude'}), 'asset': asset_id, 'target': point, 'id': uid(), 'state': 'assigned', 'at': now()}
        project['tasks'].append(task)
        event.update(task_id=task['id'], assignee=task['assignee'], target=point)
        if payload.observation:
            event['observation_id'] = payload.observation
        return task


def location_status(target, radius, max_accuracy, longitude, latitude, accuracy, captured, located, engine_distance=None):
    if not target or None in (longitude, latitude, accuracy, captured, located) or accuracy < 0 or accuracy > max_accuracy or abs((captured - located).total_seconds()) > 60:
        return 'unverified', None
    delta_lat = math.radians(latitude - target[1])
    delta_lng = math.radians(longitude - target[0])
    a = math.sin(delta_lat / 2)**2 + math.cos(math.radians(latitude)) * math.cos(math.radians(target[1])) * math.sin(delta_lng / 2)**2
    distance = engine_distance if engine_distance is not None else 6371008.8 * 2 * math.asin(math.sqrt(min(1, a)))
    status = 'within' if distance + accuracy <= radius else 'outside' if distance - accuracy > radius else 'uncertain'
    return status, round(distance, 2)


@app.post(V1 + '/projects/{project_id}/field-tasks/{task_id}/evidence', status_code=201)
def capture(project_id: str, task_id: str, user: Actor, file: Annotated[UploadFile, File()],
            capture_id: Annotated[UUID, Form()], consent: Annotated[bool, Form()],
            captured: Annotated[datetime, Form()], located: Annotated[datetime | None, Form()] = None,
            latitude: Annotated[float | None, Form(ge=-90, le=90)] = None,
            longitude: Annotated[float | None, Form(ge=-180, le=180)] = None,
            accuracy: Annotated[float | None, Form(ge=0, le=10000)] = None,
            notes: Annotated[str, Form(max_length=2000)] = ''):
    project = authorize(repo.read(project_id), user)
    task = find(project['tasks'], task_id)
    if task['assignee'] != user:
        raise HTTPException(403, 'Only the assigned user can submit task evidence.')
    if not consent or captured.utcoffset() is None or located and located.utcoffset() is None:
        raise HTTPException(422, 'Consent and timezone-aware capture metadata are required.')
    if (captured - datetime.now(timezone.utc)).total_seconds() > 300:
        raise HTTPException(422, 'Capture date is in the future.')
    data = file.file.read(config.MAX_BYTES + 1)
    if len(data) > config.MAX_BYTES:
        raise HTTPException(413, 'Photo exceeds 24 MiB.')
    _, mime = identify('', data)
    if mime not in {'image/png', 'image/jpeg', 'image/webp'}:
        raise HTTPException(415, 'Use a JPEG, PNG or WebP photo.')
    try:
        with Image.open(BytesIO(data)) as image:
            width, height = image.size
            image.verify()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(422, 'The photo cannot be decoded.') from error
    digest = sha256(data).hexdigest()
    key = f'{project_id}/field/{digest}'
    request_signature = sha256(json.dumps([digest, captured.isoformat(), located.isoformat() if located else None, latitude, longitude, accuracy, notes]).encode()).hexdigest()
    put_blob(key, data, mime)
    with repo.change(project_id, user, 'field.evidence_committed') as (project, event):
        authorize(project, user)
        task = find(project['tasks'], task_id)
        prior = next((photo for photo in project['photos'] if photo['task'] == task_id and photo['capture_id'] == str(capture_id)), None)
        if prior:
            if prior['signature'] != request_signature:
                raise HTTPException(409, 'This capture ID was already used for another payload.')
            return public_photo(prior)
        if task['state'] == 'verified':
            raise HTTPException(409, 'This task is already verified.')
        measured = repo.distance(project_id, task_id, longitude, latitude) if repo.pg and task['target'] and longitude is not None and latitude is not None else None
        status, distance = location_status(task['target'], task['radius'], task['accuracy'], longitude, latitude, accuracy, captured, located, measured)
        photo = {'id': uid(), 'task': task_id, 'capture_id': str(capture_id), 'signature': request_signature,
                 'key': key, 'sha256': digest, 'mime': mime, 'width': width, 'height': height, 'actor': user,
                 'captured': captured.isoformat(), 'located': located.isoformat() if located else None, 'received': now(),
                 'point': [longitude, latitude] if latitude is not None and longitude is not None else None,
                 'accuracy': accuracy, 'distance': distance, 'location': status, 'state': 'pending', 'notes': notes}
        project['photos'].append(photo)
        task['state'] = 'submitted'
        event.update(task_id=task_id, evidence_id=photo['id'], location=status)
        return public_photo(photo)


@app.get(V1 + '/projects/{project_id}/field-evidence/{photo_id}/image')
def photo_image(project_id: str, photo_id: str, user: Actor):
    project = authorize(repo.read(project_id), user)
    photo = find(project['photos'], photo_id)
    if project['members'][user] not in EDITOR and photo['actor'] != user:
        raise HTTPException(404, 'Record not found.')
    return Response(get_blob(photo['key']), media_type=photo['mime'])


class PhotoReview(BaseModel):
    action: Literal['verified', 'rejected']
    reason: str = Field(min_length=3, max_length=1200, pattern=r'\S')


@app.post(V1 + '/projects/{project_id}/field-evidence/{photo_id}/review')
def photo_review(project_id: str, photo_id: str, payload: PhotoReview, user: Actor):
    with repo.change(project_id, user, 'field.reviewed') as (project, event):
        authorize(project, user, EDITOR)
        photo = find(project['photos'], photo_id)
        if photo['state'] != 'pending':
            raise HTTPException(409, 'Evidence has already been reviewed.')
        photo.update(state=payload.action, review_reason=payload.reason, reviewed_at=now(), reviewed_by=user)
        task = find(project['tasks'], photo['task'])
        states = {item['state'] for item in project['photos'] if item['task'] == task['id']}
        task['state'] = 'submitted' if 'pending' in states else 'verified' if 'verified' in states else 'rejected'
        event.update(evidence_id=photo_id, state=payload.action, reason=payload.reason)
        return public_photo(photo)


@app.get(V1 + '/projects/{project_id}/events')
def events(project_id: str, user: Actor):
    authorize(repo.read(project_id), user, EDITOR | {'auditor'})
    return repo.audit(project_id)


@app.get(V1 + '/projects/{project_id}/analytics')
def analytics(project_id: str, user: Actor):
    project = authorize(repo.read(project_id), user, READ)
    checks = project['checks']
    try:
        import duckdb
    except ImportError:
        counts = {}
        for check in checks:
            counts[check['outcome']] = counts.get(check['outcome'], 0) + 1
        return {'revision': project['revision'], 'engine': 'python', 'counts': counts, 'total': len(checks)}
    with duckdb.connect() as db:
        db.execute('CREATE TABLE results (outcome VARCHAR)')
        if checks:
            db.executemany('INSERT INTO results VALUES (?)', [(check['outcome'],) for check in checks])
        counts = dict(db.execute('SELECT outcome, count(*) FROM results GROUP BY outcome ORDER BY outcome').fetchall())
    return {'revision': project['revision'], 'engine': 'duckdb', 'counts': counts, 'total': len(checks)}


def csv_safe(value):
    text = str(value if value is not None else '')
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text


@app.get(V1 + '/projects/{project_id}/exports/{kind}')
def export(project_id: str, kind: Literal['facts', 'review'], user: Actor, q: str = '', asset: str = '', source: str = '',
           state: str = '', severity: str = ''):
    project = authorize(repo.read(project_id), user, READ)
    if kind == 'facts':
        output = StringIO(newline='')
        writer = csv.writer(output)
        columns = ['key', 'raw', 'value', 'unit', 'status', 'asset', 'source_name', 'source', 'locator']
        writer.writerow(['revision', *columns])
        for fact in fact_rows(project, q, asset, source):
            writer.writerow([project['revision'], *(csv_safe(fact[k]) for k in columns)])
        return file_response(output.getvalue().encode('utf-8-sig'), f'facts-r{project["revision"]}.csv', 'text/csv')
    findings = [item for item in project['observations'] if (not state or item['state'] == state) and
                (not severity or (item['severity_override'] or item['check']['severity']) == severity) and (not asset or item['check']['asset'] == asset)]
    report = {'project': project_card(project, user), 'generated_at': now(), 'revision': project['revision'],
              'filters': {'state': state, 'severity': severity, 'asset': asset}, 'sources': [public_source(s) for s in project['sources']],
              'observations': findings, 'checks': project['checks']}
    return file_response(json.dumps(report, indent=2).encode(), f'review-r{project["revision"]}.json', 'application/json')


@app.get(V1 + '/help/{topic}')
def help_text(topic: Literal['mapping', 'proof'], user: Actor):
    try:
        return {'text': providers.format_hint(topic)}
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as error:
        raise HTTPException(503, 'Optional AI help is unavailable.') from error

# Crossing appraisal uses the same transaction, project roles and immutable source IDs as review.
class CrossingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    passage: str
    revision: int


class CrossingEdit(BaseModel):
    revision: int
    version: int
    slot: str
    block: str | None = None
    origin: str | None = None
    state: Literal['requested', 'conditional', 'approved', 'rejected'] = 'requested'
    authority: str = Field(default='', max_length=250)
    condition: str = Field(default='', max_length=1000)
    reason: str = Field(min_length=3, max_length=1000)


def crossing_snapshot(project, number):
    if number is None or number == project['revision']:
        return project['revision'], set(project['active'])
    snapshot = find(project['revisions'], number)
    return number, set(snapshot['snapshot'])


@app.get(V1 + '/projects/{project_id}/crossings')
def crossing_register(project_id: str, user: Actor, revision: int | None = None, summary: bool = False, case_id: str = ''):
    project = authorize(repo.read(project_id), user, READ)
    number, active = crossing_snapshot(project, revision)
    index = crossings.EvidenceIndex(project, suggestions=not summary)
    rows = []
    for case in project.get('crossings', []):
        if case_id and case['id'] != case_id:
            continue
        history = [v for v in case['history'] if v['revision'] <= number]
        if history:
            row = crossings.describe(case, history[-1], index, active)
            row['history'] = [{k: v[k] for k in ('at', 'actor', 'reason', 'revision', 'version')} for v in reversed(history)]
            rows.append(row)
    rows.sort(key=lambda row: (row['chainage'] is None, row['system'], row['chainage'] or 0, row['title']))
    missing = []
    roles = {s['role'] for s in project['sources'] if s['id'] in active}
    for role, document in [('schedule', 'structure schedule'), ('drawing', 'crossing drawings'), ('boq', 'priced BOQ')]:
        if role not in roles:
            affected = [r['id'] for r in rows if r['state'] == 'approved' and not r['links'].get('exclusion', {}).get('current')]
            if affected:
                missing.append({'document': document, 'crossings': affected})
    if summary:
        rows = [{**{k:r[k] for k in ('id','title','state','system','chainage')}, 'open_questions':len(r['questions'])} for r in rows]
    return {'revision': number, 'rows': rows, 'missing': missing}


@app.get(V1 + '/projects/{project_id}/crossing-candidates')
def crossing_candidates(project_id: str, user: Actor, offset: int = 0):
    project = authorize(repo.read(project_id), user, READ)
    registered = {case['history'][-1]['links']['request'] for case in project.get('crossings', [])}
    from itertools import islice
    start = max(0, offset)
    batch = list(islice(crossings.suggestions(project, set(project['active']), registered), start, start + 11))
    return {'data': batch[:10], 'more': len(batch) > 10}


@app.post(V1 + '/projects/{project_id}/crossings', status_code=201)
def register_crossing(project_id: str, payload: CrossingCreate, user: Actor):
    with repo.change(project_id, user, 'crossing.created') as (project, event):
        authorize(project, user, EDITOR)
        index = crossings.EvidenceIndex(project)
        source = index.blocks.get(payload.passage)
        if project['revision'] != payload.revision:
            raise HTTPException(409, 'Refresh the project revision before registering.')
        if not source or source[0]['id'] not in project['active'] or source[1]['field'] == 'column header':
            raise HTTPException(422, 'Select an active source passage.')
        cases = project.setdefault('crossings', [])
        for case in cases:
            if case['history'][-1]['links']['request'] == payload.passage:
                return {'id': case['id']}
        case = crossings.new_case(payload.title, payload.passage, project['revision'], user)
        cases.append(case)
        event.update(crossing=case['id'], passage=payload.passage)
        return {'id': case['id']}


@app.post(V1 + '/projects/{project_id}/crossings/{case_id}/review')
def review_crossing(project_id: str, case_id: str, payload: CrossingEdit, user: Actor):
    with repo.change(project_id, user, 'crossing.reviewed') as (project, event):
        authorize(project, user, EDITOR)
        case = find(project.get('crossings', []), case_id)
        crossings.edit(case, payload, crossings.EvidenceIndex(project), set(project['active']), project['revision'], user)
        event.update(crossing=case_id, **payload.model_dump())
        return {'version': case['history'][-1]['version']}


class CrossingPreview(BaseModel):
    revision: int
    version: int
    dimensions: tuple[str, str, str] | None = None
    takeoff_csv: str | None = Field(default=None, max_length=256000)

    @model_validator(mode='after')
    def one_input(self):
        if (self.dimensions is None) == (self.takeoff_csv is None):
            raise ValueError('Choose draft dimensions or a take-off CSV.')
        return self


@app.post(V1 + '/projects/{project_id}/crossings/{case_id}/preview')
def crossing_preview(project_id: str, case_id: str, payload: CrossingPreview, user: Actor):
    project = authorize(repo.read(project_id), user, READ)
    case = find(project.get('crossings', []), case_id)
    latest = case['history'][-1]
    if latest['version'] != payload.version or payload.revision != project['revision']:
        raise HTTPException(409, 'The reviewed inputs changed. Reload the crossing.')
    index = crossings.EvidenceIndex(project)
    view = crossings.describe(case, latest, index, set(project['active']))
    if payload.takeoff_csv is None:
        return crossings.draft_impact(view['cost'], payload.dimensions)
    baseline = index.values(latest['links'].get('takeoff'))
    crossing = baseline.get('crossing') or baseline.get('asset_id')
    if not crossing or not view['cost']:
        raise HTTPException(422, 'A reviewed crossing ID, baseline take-off and BOQ rate are required.')
    reader = csv.DictReader(StringIO(payload.takeoff_csv.lstrip('\ufeff')))
    required = {'item_id', 'length_m', 'width_m', 'depth_m'}
    headers = reader.fieldnames or []
    if not required.issubset(headers) or not {'crossing', 'asset_id'}.intersection(headers) or len(set(headers)) != len(headers):
        raise HTTPException(422, 'Provide unique headers for crossing or asset_id, item_id, length_m, width_m and depth_m.')
    matches = [(reader.line_num, row) for row in reader if (row.get('crossing') or row.get('asset_id')) == crossing
               and row.get('item_id') == view['cost']['item']]
    if len(matches) != 1:
        raise HTTPException(422, 'The draft must contain exactly one matching crossing and BOQ item.')
    line, row = matches[0]
    impact = crossings.draft_impact(view['cost'], [row[k] for k in ('length_m', 'width_m', 'depth_m')])
    return {**impact, 'line': line, 'digest': sha256(payload.takeoff_csv.encode()).hexdigest()}
