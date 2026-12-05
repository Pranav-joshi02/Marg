from contextlib import contextmanager
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4

import httpx

from . import config


def now():
    return datetime.now(timezone.utc).isoformat()


def uid():
    return str(uuid4())


class Repository:
    def __init__(self):
        self.pg = config.MODE == 'shared'
        if not self.pg:
            config.ROOT.mkdir(parents=True, exist_ok=True)
            with self.connect() as db:
                db.execute('CREATE TABLE IF NOT EXISTS workspaces (id text PRIMARY KEY, state text NOT NULL)')
                db.execute('CREATE TABLE IF NOT EXISTS audit (seq integer PRIMARY KEY AUTOINCREMENT, project_id text, payload text NOT NULL)')

    @contextmanager
    def connect(self):
        if self.pg:
            import psycopg
            with psycopg.connect(config.DATABASE, connect_timeout=8) as connection:
                connection.execute('SET LOCAL search_path TO marg, pg_catalog')
                yield connection
        else:
            connection = sqlite3.connect(config.ROOT / 'workspace.sqlite3', timeout=15)
            try:
                with connection:
                    yield connection
            finally:
                connection.close()

    def sql(self, db, statement, args=()):
        return db.execute(statement.replace('?', '%s') if self.pg else statement, args)

    def read(self, project_id):
        with self.connect() as db:
            row = self.sql(db, 'SELECT state FROM workspaces WHERE id=?', (project_id,)).fetchone()
            return json.loads(row[0]) if row else None

    def projects(self, actor):
        with self.connect() as db:
            if self.pg:
                rows = self.sql(db, 'SELECT state FROM workspaces WHERE state::jsonb->\'members\'->>? IS NOT NULL', (actor,))
            else:
                rows = self.sql(db, 'SELECT state FROM workspaces')
            return [p for row in rows if actor in (p := json.loads(row[0]))['members']]

    def event(self, db, project, actor, action, detail):
        event = {'id': uid(), 'at': now(), 'actor': actor, 'action': action, 'detail': detail, 'revision': project['revision']}
        self.sql(db, 'INSERT INTO audit (project_id,payload) VALUES (?,?)', (project['id'], json.dumps(event)))
        if self.pg:
            self.sql(db, 'INSERT INTO public.marg_events (project_id,revision,event_type) VALUES (?,?,?)', (project['id'], project['revision'], action))

    def create(self, project, actor):
        with self.connect() as db:
            self.sql(db, 'INSERT INTO workspaces (id,state) VALUES (?,?)', (project['id'], json.dumps(project)))
            if self.pg:
                self.sql(db, 'INSERT INTO public.marg_members (project_id,user_id) VALUES (?,?)', (project['id'], actor))
                for task in project.get('tasks', ()):
                    if task.get('target'):
                        lon, lat = task['target']
                        self.sql(
                            db,
                            'INSERT INTO marg_locations (project_id,task_id,point) VALUES (?,?,extensions.ST_SetSRID(extensions.ST_MakePoint(?,?),4326)::extensions.geography) ON CONFLICT DO NOTHING',
                            (project['id'], task['id'], lon, lat),
                        )
            self.event(db, project, actor, 'project.created', {})

    @contextmanager
    def change(self, project_id, actor, action, job=None):
        with self.connect() as db:
            if not self.pg:
                db.execute('BEGIN IMMEDIATE')
            row = self.sql(db, 'SELECT state FROM workspaces WHERE id=?' + (' FOR UPDATE' if self.pg else ''), (project_id,)).fetchone()
            project = json.loads(row[0]) if row else None
            detail = {}
            yield project, detail
            if job:
                cursor = self.sql(db, "UPDATE ingestion_jobs SET state='completed', result=?, lease_until=NULL WHERE id=? AND attempt=? AND state='running' AND lease_until > now()",
                                  (json.dumps(job['result']), job['id'], job['attempt']))
                if cursor.rowcount != 1:
                    raise RuntimeError('Ingestion lease no longer belongs to the worker')
            if project is not None and detail:
                self.sql(db, 'UPDATE workspaces SET state=? WHERE id=?', (json.dumps(project), project_id))
                if self.pg and action == 'clause.created':
                    clause, embedding = detail.pop('_index')
                    self.index_clause(db, project_id, clause, embedding)
                if self.pg and action == 'member.updated':
                    self.sql(db, 'INSERT INTO public.marg_members (project_id,user_id) VALUES (?,?) ON CONFLICT DO NOTHING', (project_id, detail['user_id']))
                if self.pg and action == 'field.assigned' and detail.get('target'):
                    lon, lat = detail['target']
                    self.sql(db, 'INSERT INTO marg_locations (project_id,task_id,point) VALUES (?,?,extensions.ST_SetSRID(extensions.ST_MakePoint(?,?),4326)::extensions.geography)', (project_id, detail['task_id'], lon, lat))
                self.event(db, project, actor, action, detail)

    def audit(self, project_id):
        with self.connect() as db:
            rows = self.sql(db, 'SELECT payload FROM audit WHERE project_id=? ORDER BY seq DESC LIMIT 250', (project_id,))
            return [json.loads(row[0]) for row in rows]

    def clauses(self, project_id, query, embedding=None):
        with self.connect() as db:
            results = []
            seen = set()
            if embedding is not None:
                statement = 'SELECT id FROM marg_clause_index WHERE project_id=? AND embedding IS NOT NULL ORDER BY embedding OPERATOR(extensions.<=>) ?::extensions.vector LIMIT 25'
                for row in self.sql(db, statement, (project_id, json.dumps(embedding))):
                    results.append(row[0])
                    seen.add(row[0])
            if len(results) < 25:
                statement = "SELECT id FROM marg_clause_index WHERE project_id=? AND fts @@ plainto_tsquery('simple',?) ORDER BY ts_rank(fts,plainto_tsquery('simple',?)) DESC LIMIT 25"
                for row in self.sql(db, statement, (project_id, query, query)):
                    if row[0] not in seen:
                        results.append(row[0])
                        seen.add(row[0])
                        if len(results) >= 25:
                            break
            return results

    def index_clause(self, db, project_id, clause, embedding):
        self.sql(db, 'INSERT INTO marg_clause_index (project_id,id,content,embedding) VALUES (?,?,?,?::extensions.vector)', (project_id, clause['id'], ' '.join(clause[key] for key in ('title', 'locator', 'text')), json.dumps(embedding) if embedding else None))

    def distance(self, project_id, task_id, lon, lat):
        with self.connect() as db:
            row = self.sql(db, 'SELECT extensions.ST_Distance(point, extensions.ST_SetSRID(extensions.ST_MakePoint(?,?),4326)::extensions.geography) FROM marg_locations WHERE project_id=? AND task_id=?',
                           (lon, lat, project_id, task_id)).fetchone()
            return row[0] if row else None

    def queue_ingestion(self, project_id, user, payload):
        job_id = uid()
        with self.connect() as db:
            self.sql(db, "INSERT INTO ingestion_jobs (id,project_id,actor,payload,state) VALUES (?,?,?,?,'queued')",
                     (job_id, project_id, user, json.dumps(payload)))
        return job_id

    def job(self, project_id, job_id):
        with self.connect() as db:
            row = self.sql(db, 'SELECT state,attempt,result FROM ingestion_jobs WHERE project_id=? AND id=?', (project_id, job_id)).fetchone()
            return {'id': job_id, 'state': row[0], 'attempt': row[1], 'result': json.loads(row[2]) if row[2] else None} if row else None

    def claim_ingestion(self):
        with self.connect() as db:
            db.execute("UPDATE ingestion_jobs SET state='failed', result=%s WHERE state='running' AND lease_until < now() AND attempt >= 3",
                       (json.dumps({'detail': 'Worker lease expired three times.'}),))
            row = db.execute("""
                UPDATE ingestion_jobs SET state='running', attempt=attempt+1, lease_until=now() + interval '45 minutes'
                WHERE id=(SELECT id FROM ingestion_jobs
                    WHERE (state='queued' AND available_at <= now() OR state='running' AND lease_until < now()) AND attempt < 3
                    ORDER BY available_at, id LIMIT 1 FOR UPDATE SKIP LOCKED)
                RETURNING id, project_id, actor, payload, attempt
            """).fetchone()
            return {'id': row[0], 'project': row[1], 'actor': row[2], 'payload': json.loads(row[3]), 'attempt': row[4]} if row else None

    def renew_ingestion(self, job):
        with self.connect() as db:
            result = self.sql(db, """UPDATE ingestion_jobs SET lease_until=now() + interval '45 minutes'
                            WHERE id=? AND attempt=? AND state='running' AND lease_until > now()""",
                              (job['id'], job['attempt']))
            return result.rowcount == 1

    def fail_ingestion(self, job, message, retry):
        with self.connect() as db:
            state = 'queued' if retry and job['attempt'] < 3 else 'failed'
            self.sql(db, """UPDATE ingestion_jobs SET state=?, result=?, lease_until=NULL,
                            available_at=now() + make_interval(secs => ?)
                            WHERE id=? AND attempt=? AND state='running'""",
                     (state, json.dumps({'detail': message}), 2 ** job['attempt'], job['id'], job['attempt']))


def storage_headers():
    return {'apikey': config.SERVICE_KEY, 'Authorization': f'Bearer {config.SERVICE_KEY}'}


def put_blob(key, data, mime):
    if config.MODE == 'shared':
        response = httpx.post(f'{config.SUPABASE}/storage/v1/object/{config.BUCKET}/{key}', content=data,
                              headers={**storage_headers(), 'Content-Type': mime}, timeout=60)
        if not (response.status_code in (200, 201, 409) or response.status_code == 400 and response.json().get('statusCode') == '409'):
            response.raise_for_status()
    else:
        path = config.ROOT / 'objects' / key
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            temp = path.with_suffix(f'.{uid()}.tmp')
            temp.write_bytes(data)
            temp.replace(path)


def get_blob(key):
    if config.MODE == 'shared':
        response = httpx.get(f'{config.SUPABASE}/storage/v1/object/authenticated/{config.BUCKET}/{key}', headers=storage_headers(), timeout=60)
        response.raise_for_status()
        return response.content
    return (config.ROOT / 'objects' / key).read_bytes()
