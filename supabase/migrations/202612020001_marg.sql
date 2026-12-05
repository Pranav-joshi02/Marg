create schema if not exists extensions;
create extension if not exists postgis with schema extensions;
create extension if not exists vector with schema extensions;
create schema if not exists marg;
revoke all on schema marg from public, anon, authenticated;

create table marg.workspaces (
  id text primary key,
  state text not null check ((state::jsonb->>'id') = id)
);

create table marg.audit (
  seq bigint generated always as identity primary key,
  project_id text not null references marg.workspaces(id),
  payload text not null
);
create index audit_project_seq on marg.audit (project_id, seq desc);

create table marg.ingestion_jobs (
  id text primary key,
  project_id text not null references marg.workspaces(id),
  actor text not null,
  payload text not null,
  state text not null check (state in ('queued','running','completed','failed')),
  attempt integer not null default 0,
  available_at timestamptz not null default now(),
  lease_until timestamptz,
  result text,
  created_at timestamptz not null default now()
);
create index ingestion_job_claim on marg.ingestion_jobs(state, available_at, lease_until);

create function marg.keep_audit() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'Audit events are append-only';
end;
$$;
create trigger audit_append_only before update or delete or truncate on marg.audit
for each statement execute function marg.keep_audit();

create table public.marg_members (
  project_id text not null references marg.workspaces(id),
  user_id uuid not null references auth.users(id) on delete cascade,
  primary key (project_id, user_id)
);
create index marg_members_user on public.marg_members(user_id);
alter table public.marg_members enable row level security;
revoke all on public.marg_members from anon, authenticated;
grant select on public.marg_members to authenticated;
create policy marg_members_self on public.marg_members
  for select to authenticated using (user_id = (select auth.uid()));

create table public.marg_events (
  seq bigint generated always as identity primary key,
  project_id text not null references marg.workspaces(id),
  revision integer not null check (revision >= 0),
  event_type text not null,
  created_at timestamptz not null default now()
);
create index marg_events_project on public.marg_events(project_id, seq);
alter table public.marg_events enable row level security;
revoke all on public.marg_events from anon, authenticated;
grant select on public.marg_events to authenticated;
create policy marg_events_members on public.marg_events for select to authenticated using (
  exists (select 1 from public.marg_members member
          where member.project_id = marg_events.project_id and member.user_id = (select auth.uid()))
);
alter publication supabase_realtime add table public.marg_events;

create table marg.marg_locations (
  project_id text not null references marg.workspaces(id),
  task_id text not null,
  point extensions.geography(Point, 4326) not null,
  primary key (project_id, task_id)
);
create index marg_locations_geo on marg.marg_locations using gist (point);

create table marg.marg_clause_index (
  project_id text not null references marg.workspaces(id),
  id text not null,
  content text not null,
  fts tsvector generated always as (to_tsvector('simple', content)) stored,
  embedding extensions.vector(768),
  primary key (project_id, id)
);
create index marg_clause_fts on marg.marg_clause_index using gin (fts);

insert into storage.buckets (id, name, public, file_size_limit)
values ('marg-private', 'marg-private', false, 25165824)
on conflict (id) do nothing;
