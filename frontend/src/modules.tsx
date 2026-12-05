import { Box, Download, MapPinned, RefreshCw } from 'lucide-react'
import { lazy, Suspense, useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Badge, date, editor, Empty, Page, readable, useAction, type WorkspaceProps } from './app'
import { Button } from './components/ui/button'
import { download, post, request } from './lib/api'
import { RouteCanvas, station } from './overview'
import type { Check, Clause, Event, Fact, Revision } from './types'

const MapView = lazy(() => import('./visual/map'))
const Chart = lazy(() => import('./visual/chart'))
const EvidenceGraph = lazy(() => import('./visual/graph'))
const SectionScene = lazy(() => import('./visual/section'))
const Corridor3D = lazy(() => import('./visual/corridor3d'))

export function Corridor({ project, path, reduced }: WorkspaceProps) {
  const [params, setParams] = useSearchParams()
  const [mode, setMode] = useState<'schematic' | 'map' | '3d'>('schematic')
  const asset = project.assets?.find(asset => asset.id === params.get('asset'))
  const setAsset = (id: string) => setParams(id ? { asset: id } : {}, { replace: true })
  return <><Page title="Corridor" subtitle="Explore source coordinates, linear references and 3D corridor models." actions={<>
    <Button variant={mode === 'schematic' ? 'primary' : 'outline'} onClick={() => setMode('schematic')}>Schematic</Button>
    <Button variant={mode === 'map' ? 'primary' : 'outline'} onClick={() => setMode('map')}><MapPinned size={15} /> Interactive map</Button>
    <Button variant={mode === '3d' ? 'primary' : 'outline'} onClick={() => setMode('3d')}><Box size={15} /> 3D Model</Button>
    <Button asChild variant="ghost"><Link to={`${path}/model${asset ? `?asset=${encodeURIComponent(asset.id)}` : ''}`}>Full 3D view</Link></Button>
  </>} />
    <section className="panel"><div className="panel-heading between"><div><h2>Alignment and assets</h2><p>{project.geojson?.features.length || 0} imported geographic features</p></div>
      <select aria-label="Select corridor asset" value={asset?.id || ''} onChange={event => setAsset(event.target.value)}><option value="">All assets</option>{project.assets?.map(item => <option key={item.id} value={item.id}>{item.label} · {station(item.chainage)}</option>)}</select></div>
      {mode === 'map' ? <Suspense fallback={<Empty>Loading map…</Empty>}><MapView project={project} selected={asset?.id} onSelect={setAsset} /></Suspense>
        : mode === '3d' ? <Suspense fallback={<Empty>Loading 3D corridor…</Empty>}><Corridor3D project={project} path={path} selectedAsset={asset?.id} onSelectAsset={setAsset} reduced={reduced} /></Suspense>
        : <RouteCanvas project={project} reduced={reduced} selected={asset?.id} />}
      {asset && <div className="panel-footer between"><div><h3>{asset.label} · {asset.type}</h3><span>{station(asset.chainage)} · {readable(asset.system)} reference</span></div><div className="page-actions"><Button asChild><Link to={`${path}/data?asset=${encodeURIComponent(asset.id)}`}>Source claims</Link></Button><Button asChild><Link to={`${path}/observations?asset=${encodeURIComponent(asset.id)}`}>Observations</Link></Button></div></div>}
    </section>
    <section className="panel"><div className="panel-heading"><h2>Chainage register</h2><p>Source claims with an available route reference</p></div>
      {project.assets?.some(a => a.chainage != null) ? <div className="asset-list">{project.assets.filter(a => a.chainage != null).map(item => <button key={item.id} aria-pressed={item.id === asset?.id} onClick={() => setAsset(item.id)}><strong>{item.label}</strong><span>{station(item.chainage)}</span><small>{item.type}</small></button>)}</div> : <Empty>No chainage values available.</Empty>}
    </section>
    {asset && <section className="panel"><div className="panel-heading"><h2>Evidence relationships</h2><p>Selected asset, source documents and findings</p></div>
      <Suspense fallback={<Empty>Loading graph…</Empty>}><EvidenceGraph key={asset.id} asset={asset} observations={project.observations?.filter(o => o.check.asset === asset.id) || []} /></Suspense>
    </section>}
  </>
}

export function Model3D({ project, path, reduced }: WorkspaceProps) {
  const [params, setParams] = useSearchParams()
  const selected = params.get('asset') || ''
  const setAsset = (id: string) => setParams(id ? { asset: id } : {}, { replace: true })
  return <><Page title="3D Corridor Model" subtitle="Interactive BIM-style 3D alignment, structure audit status, properties and area measurement."
    actions={<><select aria-label="Focus corridor asset" value={selected} onChange={event => setAsset(event.target.value)}><option value="">Focus an asset…</option>{project.assets?.map(item => <option key={item.id} value={item.id}>{item.label} · {station(item.chainage)}</option>)}</select><Button asChild><Link to={`${path}/corridor`}>2D Corridor</Link></Button></>} />
    <section className="panel bim-panel">
      <Suspense fallback={<Empty>Loading 3D corridor workspace…</Empty>}>
        <Corridor3D project={project} path={path} selectedAsset={selected || undefined} onSelectAsset={setAsset} reduced={reduced} />
      </Suspense>
    </section>
  </>
}

function CheckTable({ checks, path }: { checks: Check[]; path: string }) {
  const [page, setPage] = useState(0)
  const pages = Math.ceil(checks.length / 50)
  const current = Math.min(page, Math.max(0, pages - 1))
  return checks.length ? <><div className="table-wrap"><table><thead><tr><th>Check</th><th>Asset</th><th>Outcome</th><th>Trace</th></tr></thead><tbody>
    {checks.slice(current * 50, (current + 1) * 50).map(item => <tr key={item.id}><td><strong>{item.title}</strong><small className="block-note">{item.category}</small></td><td>{item.asset?.split(':').at(-1) || '—'}</td>
      <td><Badge tone={item.outcome}>{readable(item.outcome)}</Badge></td><td>{item.trace}{item.inputs.map(input => <Link className="block-note" key={input.id} to={`${path}/evidence?source=${input.source}&block=${input.id}`}>{input.source_name} · {input.locator}</Link>)}</td></tr>)}
  </tbody></table></div>
    {pages > 1 && <div className="pagination"><Button disabled={current === 0} onClick={() => setPage(current - 1)}>Previous</Button><span>Page {current + 1} of {pages}</span><Button disabled={current + 1 >= pages} onClick={() => setPage(current + 1)}>Next</Button></div>}</> : <Empty>No checks are available for this view.</Empty>
}

export function Geometry({ project, path, reduced }: WorkspaceProps) {
  const [kind, setKind] = useState('span_m')
  const [rows, setRows] = useState<Fact[]>([])
  const [error, setError] = useState('')
  const [scene, showScene] = useState(false)
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setLoading(true)
      setRows([])
      setPage(0)
      setError('')
      try {
        const claims: Fact[] = []
        do {
          const result = await request<{ data: Fact[]; total: number; revision: number }>(
            `${path}/facts?key=${kind}&limit=200&offset=${claims.length}`, { signal: controller.signal })
          if (result.revision !== project.revision) throw new Error('The project revision changed. Refresh the workspace to load its profile.')
          claims.push(...result.data)
          if (!result.data.length || claims.length >= result.total) break
        } while (!controller.signal.aborted)
        if (!controller.signal.aborted) setRows(claims)
      } catch (cause) {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : String(cause))
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void load()
    return () => controller.abort()
  }, [path, kind, project.revision])
  const labels = { span_m: 'Span', clear_span_m: 'Clear span', overall_length_m: 'Overall length', width_m: 'Width', radius_m: 'Radius', transition_m: 'Transition length', superelevation_pct: 'Superelevation', circular_length_m: 'Circular length', elevation_m: 'Elevation', gradient_pct: 'Gradient' }
  const series = useMemo(() => {
    const assets = new Map(project.assets?.map(asset => [asset.id, asset]))
    return rows.flatMap(fact => {
      const asset = fact.asset && assets.get(fact.asset)
      if (!fact.usable || !asset || asset.chainage == null || !fact.value?.trim() || !Number.isFinite(Number(fact.value))) return []
      return [{ label: `${asset.label} · ${fact.source_name} · ${fact.locator}`, x: asset.chainage / 1000, y: Number(fact.value), group: fact.role }]
    })
  }, [rows, project.assets])
  const width = rows.find(item => item.usable && item.role === 'schedule' && item.key === 'width_m')
  return <><Page title="Geometry" subtitle="Compare source dimensions and review checks by asset." />
    <section className="panel"><div className="panel-heading between"><div><h2>Geometry profile</h2><p>{loading ? 'Loading source claims…' : error ? 'Profile unavailable' : `${series.length} of ${rows.length} source claims have usable values and a unique schedule station (km)`}</p></div><select aria-label="Geometry field" value={kind} onChange={event => { setKind(event.target.value); setRows([]); showScene(false) }}>{Object.entries(labels).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
      {error && <p role="alert" className="notice error">{error}</p>}
      {loading || error ? null : series.length ? <Suspense fallback={<Empty>Loading profile…</Empty>}><Chart points={series} unit={kind.endsWith('_pct') ? '%' : 'm'} reduced={reduced} /></Suspense> : <Empty>No chainage-linked values for this field.</Empty>}
      {!!rows.length && <details className="panel-footer"><summary>Source values ({rows.length})</summary><div className="table-wrap"><table><thead><tr><th>Asset</th><th>Value</th><th>Evidence status</th><th>Provenance</th></tr></thead><tbody>{rows.slice(page * 50, (page + 1) * 50).map(f => <tr key={f.id}><td>{f.asset?.split(':').at(-1) || 'Unlinked'}</td><td>{f.value ?? f.raw ?? 'Unavailable'} {f.unit}</td><td>{f.usable ? 'Usable' : 'Needs verification'}</td><td><Link to={`${path}/evidence?source=${f.source}&block=${f.id}`}>{f.source_name} · {f.locator}</Link></td></tr>)}</tbody></table></div>{rows.length > 50 && <div className="pagination"><Button disabled={!page} onClick={() => setPage(page - 1)}>Previous</Button><span>Page {page + 1} of {Math.ceil(rows.length / 50)}</span><Button disabled={(page + 1) * 50 >= rows.length} onClick={() => setPage(page + 1)}>Next</Button></div>}</details>}
      {width && Number(width.value) > 0 && <div className="panel-footer"><Button onClick={() => showScene(!scene)}>{scene ? 'Close 3D schematic' : 'Open 3D width schematic'}</Button>{scene && <Suspense fallback={<Empty>Loading schematic…</Empty>}><SectionScene width={Number(width.value)} label={width.asset?.split(':').at(-1) || width.source_name} /></Suspense>}</div>}
    </section>
    <section className="panel"><div className="panel-heading"><h2>Engineering check results</h2></div><CheckTable checks={(project.checks || []).filter(item => item.category.startsWith('schedule') || item.category === 'technical' || item.rule === 'X04')} path={path} /></section>
  </>
}

export function Cost({ project, path }: WorkspaceProps) {
  const checks = (project.checks || []).filter(item => item.category.startsWith('boq:') || ['B01', 'B02', 'B03', 'B04'].includes(item.rule))
  return <><Page title="Cost & BOQ" subtitle="Reconcile declared amounts against quantity and rate." actions={<Button asChild><Link to={`${path}/data${project.sources?.find(s => s.role === 'boq' && project.active?.includes(s.id)) ? `?source=${project.sources.find(s => s.role === 'boq' && project.active?.includes(s.id))!.id}` : ''}`}>Explore source rows</Link></Button>} />
    <section className="panel"><div className="panel-heading"><h2>Cost checks</h2><p>{project.boq_coverage && `${project.boq_coverage.received} rows received · ${project.boq_coverage.evaluated} checked · ${project.boq_coverage.insufficient} awaiting evidence · ${project.boq_coverage.active ? "arithmetic active" : "arithmetic inactive"} · `}{checks.length} rule results · {checks.filter(item => item.outcome === 'fail').length} discrepancies</p></div><CheckTable checks={checks} path={path} /></section>
  </>
}

export function Revisions({ project, path }: WorkspaceProps) {
  const [selected, setSelected] = useState<Revision>()
  const action = useAction()
  return <><Page title="Revisions" subtitle="Trace source replacements and changed check outcomes." />
    <div className="two-panels"><section className="panel source-list"><div className="panel-heading"><h2>Revision history</h2></div>
      {project.revisions?.length ? [...project.revisions].reverse().map(item => <button className={item.id === selected?.id ? 'selected' : ''} key={item.id} onClick={() => void action.run(async () => setSelected(await request<Revision>(`${path}/revisions/${item.id}`)))}>Revision {item.id}<small>{date(item.at)} · {item.changed_checks} changed checks</small></button>) : <Empty>No revisions have been recorded.</Empty>}
      {action.notice}
    </section><section className="panel">{selected ? <><div className="panel-heading"><h2>Revision {selected.id}</h2><p>{selected.snapshot.length} sources · {selected.changed_sources.length} added or replaced</p></div>
      {selected.changed_sources.length > 0 && <div className="panel-footer compact-links">{selected.changed_sources.map(id => <Link key={id} to={`${path}/evidence?source=${id}`}>{project.sources?.find(s => s.id === id)?.name || id}</Link>)}</div>}
      <CheckTable checks={(selected.checks || []).filter(item => item.changed)} path={path} /></> : <Empty>Select a revision to inspect its changes.</Empty>}</section></div>
  </>
}

export function Rules({ project, path, reload }: WorkspaceProps) {
  const [clauses, setClauses] = useState<Clause[]>([])
  const [query, setQuery] = useState('')
  const [semantic, setSemantic] = useState(false)
  const [form, setForm] = useState('')
  const action = useAction()
  const canWrite = ['owner', 'expert'].includes(project.role)
  const load = () => request<Clause[]>(`${path}/clauses?q=${encodeURIComponent(query)}&semantic=${semantic}`).then(setClauses)
  useEffect(() => { void action.run(load) }, [path])
  function submit(event: FormEvent<HTMLFormElement>, kind: string) {
    event.preventDefault()
    const data = Object.fromEntries(new FormData(event.currentTarget))
    void action.run(async () => { await request(`${path}/${kind}`, post(data)); setForm(''); await load(); await reload() }, kind === 'rules' ? 'Draft rule saved.' : 'Clause registered.')
  }
  return <><Page title="Standards & rules" subtitle="Manage project clauses and deterministic internal comparisons."
    actions={canWrite && <><Button onClick={() => setForm(form === 'clause' ? '' : 'clause')}>Register clause</Button><Button variant="primary" onClick={() => setForm(form === 'rule' ? '' : 'rule')}>Draft rule</Button></>} />{action.notice}
    {form === 'clause' && <form className="panel form-grid" onSubmit={event => submit(event, 'clauses')}><label>Title<input name="title" required /></label><label>Edition<input name="edition" required /></label><label>Official locator<input name="locator" required /></label><label className="span-all">Authorized excerpt<textarea name="text" minLength={5} required /></label><div><Button variant="primary" disabled={action.busy}>Register</Button></div></form>}
    {form === 'rule' && <form className="panel form-grid" onSubmit={event => submit(event, 'rules')}><label>Rule title<input name="title" required /></label><label>Operator<select name="operator"><option value="compare">Compare schedule with source</option><option value="product">Quantity × rate</option></select></label><label>Numeric field<select name="field">{['span_m', 'width_m', 'chainage_m', 'radius_m', 'gradient_pct', 'quantity', 'amount'].map(field => <option key={field}>{field}</option>)}</select></label><label>Tolerance<input name="tolerance" type="number" min="0" step="any" required /></label><label>Severity<select name="severity">{['Major', 'Minor', 'Advisory', 'Critical'].map(value => <option key={value}>{value}</option>)}</select></label><label>Basis<input name="basis" minLength={5} required /></label><div><Button variant="primary" disabled={action.busy}>Save draft</Button></div></form>}
    <section className="panel"><div className="panel-heading"><h2>Rule registry</h2><p>Internal rules require explicit activation. Technical applicability remains subject to domain review.</p></div>
      {project.rules?.length ? <div className="table-wrap"><table><thead><tr><th>Rule</th><th>Tolerance</th><th>Status</th><th>Approval</th></tr></thead><tbody>{project.rules.map(rule => <tr key={rule.id}><td><strong>{rule.title}</strong><small className="block-note">v{rule.version} · {rule.basis}</small></td><td>{rule.tolerance}</td><td><Badge tone={rule.state}>{readable(rule.state)}</Badge></td>
        <td>{canWrite && rule.state === 'draft' ? <form className="inline-form" onSubmit={event => {
          event.preventDefault()
          const reason = new FormData(event.currentTarget).get('reason')
          void action.run(async () => { await request(`${path}/rules/${rule.id}/approve`, post({ reason })); await reload() }, 'Rule activated and validation rerun.')
        }}><input name="reason" aria-label="Approval reason" placeholder="Approval reason" required minLength={6} /><Button disabled={action.busy}>Activate</Button></form> : '—'}</td></tr>)}</tbody></table></div> : <Empty>No rules registered.</Empty>}
    </section>
    <section className="panel"><div className="panel-heading"><h2>Clause library</h2></div><form className="panel-footer inline-form" onSubmit={event => { event.preventDefault(); void action.run(load) }}><input aria-label="Search clauses" placeholder="Title, locator or text" value={query} onChange={event => setQuery(event.target.value)} /><label className="inline-label"><input type="checkbox" checked={semantic} onChange={event => setSemantic(event.target.checked)} /> Semantic when configured</label><Button disabled={action.busy}>Search</Button></form>
      {!clauses.length ? <Empty>No clauses match.</Empty> : <div className="evidence-blocks">{clauses.map(clause => <article key={clause.id}><strong>{clause.title}</strong><small>{clause.edition} · {clause.locator}</small><div>{clause.text}</div></article>)}</div>}</section>
  </>
}

export function Reports({ project, path }: WorkspaceProps) {
  const action = useAction()
  return <><Page title="Reports" subtitle="Export a revision-labelled review pack or source-backed facts." />
    <section className="panel"><div className="panel-heading"><h2>Revision {project.revision} appraisal pack</h2><p>Includes source inventory, results, trace values, review history and unresolved checks.</p></div>
      <form className="panel-footer form-grid" onSubmit={event => {
        event.preventDefault()
        const form = new FormData(event.currentTarget)
        const params = new URLSearchParams({ severity: String(form.get('severity')), state: String(form.get('state')) })
        void action.run(() => download(`${path}/exports/review?${params}`, `review-r${project.revision}.json`))
      }}><label>Severity<select name="severity"><option value="">All severities</option>{['Critical', 'Major', 'Minor', 'Advisory'].map(x => <option key={x}>{x}</option>)}</select></label>
        <label>Observation status<select name="state"><option value="">All statuses</option>{['machine_proposed', 'confirmed', 'rejected', 'clarification_requested', 'resolved'].map(state => <option key={state} value={state}>{readable(state)}</option>)}</select></label><div className="span-all page-actions">
        <Button variant="primary" disabled={action.busy}><Download size={15} /> Review Pack</Button><Button type="button" disabled={action.busy} onClick={() => void action.run(() => download(`${path}/exports/facts`, `facts-r${project.revision}.csv`))}><Download size={15} /> Facts Register</Button></div>{action.notice}</form>
    </section></>
}

export function Admin({ project, path, reload }: WorkspaceProps) {
  const [events, setEvents] = useState<Event[]>([])
  const [summary, setSummary] = useState<{engine: string; counts: Record<string, number>; total: number}>()
  const action = useAction()
  const refresh = () => Promise.all([request<Event[]>(`${path}/events`).then(setEvents), request<typeof summary>(`${path}/analytics`).then(setSummary)])
  useEffect(() => { void action.run(refresh) }, [path, project.revision])
  return <><Page title="Administration" subtitle="Project members, verification summary and committed audit records."
    actions={<Button onClick={() => void action.run(refresh)}><RefreshCw size={16} /> Refresh</Button>} />{action.notice}
    {project.role === 'owner' && <section className="panel"><div className="panel-heading"><h2>Project members</h2><p>Assign a registered team member by user ID.</p></div>
      <form className="panel-footer inline-form" onSubmit={event => {
        event.preventDefault()
        const values = Object.fromEntries(new FormData(event.currentTarget))
        void action.run(async () => { await request(`${path}/members`, post(values)); await reload(); await refresh() }, 'Membership updated.')
      }}><input aria-label="Member user ID" name="user_id" placeholder="Member user ID" required /><select aria-label="Role" name="role">{['officer', 'uploader', 'expert', 'committee', 'auditor', 'field'].map(role => <option key={role}>{role}</option>)}</select><Button disabled={action.busy}>Save role</Button></form>
      <ul className="timeline panel-footer">{Object.entries(project.members || {}).map(([id, role]) => <li key={id}><strong>{readable(role)}</strong><small>{id}</small></li>)}</ul>
    </section>}
    {summary && <section className="panel"><div className="panel-heading"><h2>Verification summary</h2><p>{summary.total} checks recorded</p></div><div className="panel-footer page-actions">{Object.entries(summary.counts).map(([key, n]) => <Badge tone={key} key={key}>{readable(key)} · {n}</Badge>)}</div></section>}
    <section className="panel"><div className="panel-heading"><h2>Audit history</h2><p>Most recent committed project events</p></div>
      {events.length ? <ul className="timeline panel-footer">{events.map(event => <li key={event.id}><strong>{event.action}</strong><small>{date(event.at)} · Revision {event.revision} · {event.actor}</small><code>{JSON.stringify(event.detail)}</code></li>)}</ul> : <Empty>No events available.</Empty>}
    </section>
  </>
}
