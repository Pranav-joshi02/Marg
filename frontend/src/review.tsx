import { Download, ExternalLink, FileUp, Search, X } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Badge, date, editor, Empty, Page, readable, useAction, type WorkspaceProps } from './app'
import { DprParsingLoader, type DprParseState } from './components/dpr-parsing-loader'
import { Button } from './components/ui/button'
import { download, post, raw, request, uploadForm } from './lib/api'
import type { Fact, Observation, Source } from './types'

const roles = ['auto', 'schedule', 'report', 'drawing', 'boq', 'alignment', 'other']

function phaseForPercent(pct: number): { phase: string; detail: string } {
  if (pct < 35) {
    return { phase: 'Uploading DPR package', detail: 'Transferring selected files and verifying package integrity…' }
  }
  if (pct < 62) {
    return { phase: 'Reading pages, tables & drawings', detail: 'Extracting schedules, BOQ cells, and drawing dimensions…' }
  }
  if (pct < 84) {
    return { phase: 'Linking corridor assets & chainages', detail: 'Normalizing chainage references and matching structures…' }
  }
  return { phase: 'Running cross-document checks', detail: 'Evaluating engineering rules and assembling traceable proofs…' }
}

export function Documents({ project, path, reload }: WorkspaceProps) {
  const action = useAction()
  const [replacement, setReplacement] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [params, setParams] = useSearchParams()
  const job = params.get('job') || ''
  const [jobStatus, setJobStatus] = useState('')
  const [parseState, setParseState] = useState<DprParseState | null>(null)
  const sources = project.sources || []

  useEffect(() => {
    if (!parseState?.active || parseState.completed) return
    const timer = window.setInterval(() => {
      setParseState(prev => {
        if (!prev || !prev.active || prev.completed) return prev
        const ceiling = job ? (jobStatus.includes('Processing') ? 92 : 54) : 92
        if (prev.percent >= ceiling) return prev
        const step = Math.max(0.45, (ceiling - prev.percent) * 0.11)
        const nextPct = Math.min(ceiling, prev.percent + step)
        const { phase, detail } = phaseForPercent(nextPct)
        return { ...prev, percent: nextPct, phase, detail: job && jobStatus ? jobStatus : detail }
      })
    }, 150)
    return () => window.clearInterval(timer)
  }, [parseState?.active, parseState?.completed, job, jobStatus])

  useEffect(() => {
    if (!job) return
    setParseState(prev => prev?.active ? prev : {
      active: true,
      percent: 42,
      phase: 'Reading pages, tables & drawings',
      detail: 'Ingestion accepted · waiting for extraction…',
      files: prev?.files || [],
      completed: false,
      startedAt: Date.now(),
    })
    const controller = new AbortController()
    let timer: number
    const check = async () => {
      try {
        const update = await request<{ state: string; attempt: number; result?: { detail?: string; revision?: number; sources?: unknown[] } }>(`${path}/jobs/${job}`, { signal: controller.signal })
        if (controller.signal.aborted) return
        if (update.state === 'completed' || update.state === 'failed') {
          setParams({}, { replace: true })
          if (update.state === 'failed') {
            setParseState(null)
          } else {
            setParseState(prev => ({
              active: true,
              percent: 100,
              phase: 'DPR parsing & validation complete',
              detail: 'Source inventory and corridor checks are ready.',
              files: prev?.files || [],
              completed: true,
            }))
            window.setTimeout(() => setParseState(null), 1300)
          }
          void action.run(async () => {
            if (update.state === 'failed') throw new Error(update.result?.detail || 'Ingestion failed.')
            await reload()
          }, 'Source inventory updated and validation rerun.')
          return
        }
        setJobStatus(update.state === 'running' ? `Processing DPR sources · pass ${update.attempt}` : 'Ingestion accepted · preparing parser')
      } catch (error) {
        if (!controller.signal.aborted && error instanceof Error) setJobStatus(`Status unavailable. ${error.message}`)
      }
      if (!controller.signal.aborted) timer = window.setTimeout(check, 2000)
    }
    void check()
    return () => { controller.abort(); if (timer) window.clearTimeout(timer) }
  }, [job, path, reload])

  function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const payload = new FormData(form)
    if (!replacement) payload.delete('supersedes')
    const selectedNames = files.map(file => file.name)
    setParseState({
      active: true,
      percent: 6,
      phase: 'Uploading DPR package',
      detail: 'Transferring selected files and verifying package integrity…',
      files: selectedNames,
      completed: false,
      startedAt: Date.now(),
    })
    void action.run(async () => {
      try {
        const response = await uploadForm<{ job_id?: string; revision?: number; sources?: unknown[] }>(
          `${path}/uploads`,
          payload,
          fraction => {
            setParseState(prev => {
              if (!prev || prev.completed) return prev
              const nextPct = Math.max(prev.percent, Math.round(6 + fraction * 30))
              const { phase, detail } = phaseForPercent(nextPct)
              return { ...prev, percent: nextPct, phase, detail }
            })
          },
        )
        form.reset(); setFiles([]); setReplacement('')
        if (response.job_id) {
          setParams({ job: response.job_id }, { replace: true })
          return
        }
        setParseState({
          active: true,
          percent: 100,
          phase: 'DPR parsing & validation complete',
          detail: `Revision ${response.revision ?? project.revision} ready · ${response.sources?.length ?? selectedNames.length} source(s) processed.`,
          files: selectedNames,
          completed: true,
        })
        await reload()
        window.setTimeout(() => setParseState(null), 1400)
      } catch (error) {
        setParseState(null)
        throw error
      }
    }, 'Source inventory updated and validation rerun.')
  }

  return <><Page title="Documents" subtitle="Register originals, inspect parser results and submit revisions." />
    {['owner', 'officer', 'uploader'].includes(project.role) && <form className="panel form-grid upload" onSubmit={upload}>
      <label className="drop span-all"><FileUp size={24} /><strong>{files.length ? `${files.length} selected` : 'Select DPR source files'}</strong><span>One PDF up to 40 MiB, or up to 20 files totaling 24 MiB.</span>
        <input type="file" name="files" multiple={!replacement} onChange={event => setFiles(Array.from(event.target.files || []))} required /></label>
      <label>Source role<select name="role">{roles.map(role => <option key={role} value={role}>{readable(role)}</option>)}</select></label>
      <label>Replace active source<select name="supersedes" value={replacement} onChange={event => setReplacement(event.target.value)}>
        <option value="">Register a new source</option>{sources.filter(source => project.active?.includes(source.id) && !source.parent).map(source => <option key={source.id} value={source.id}>{source.name}</option>)}</select></label>
      <div className="span-all">{action.notice}<Button variant="primary" disabled={action.busy || !!job || !files.length}>{action.busy || !!job ? 'Parsing DPR sources…' : 'Upload and validate'}</Button></div>
    </form>}
    <AnimatePresence>
      {parseState && <DprParsingLoader key="dpr-loader" state={parseState} />}
    </AnimatePresence>
    <section className="panel"><div className="panel-heading"><h2>Source inventory</h2><p>{sources.length} registered originals and archive entries</p></div>
      {!sources.length ? <Empty>Upload a source to start the evidence inventory.</Empty> : <div className="table-wrap"><table><thead><tr><th>File</th><th>Role</th><th>Parser status</th><th>Evidence</th><th>Revision scope</th></tr></thead><tbody>
        {[...sources].reverse().map(source => <tr key={source.id}><td><Link to={`${path}/evidence?source=${source.id}`}>{source.name}</Link>{source.diagnostics.map(note => <small key={note} className="block-note">{note}</small>)}</td>
          <td>{readable(source.role)}</td><td><Badge tone={source.status}>{readable(source.status)}</Badge></td><td>{source.evidence_count}</td><td>{project.active?.includes(source.id) ? 'Active' : 'Superseded'}</td></tr>)}
      </tbody></table></div>}
    </section></>
}

export function Facts({ project, path }: WorkspaceProps) {
  const [params, update] = useSearchParams()
  const [data, setData] = useState<{ data: Fact[]; total: number; revision: number }>()
  const [error, setError] = useState('')
  const query = params.get('q') || '', asset = params.get('asset') || '', source = params.get('source') || ''
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  const filter = new URLSearchParams({ q: query, asset, source })
  const requestParams = `${filter}&offset=${offset}&limit=50`
  const action = useAction()
  useEffect(() => {
    const controller = new AbortController()
    request<{ data: Fact[]; total: number; revision: number }>(`${path}/facts?${requestParams}`, { signal: controller.signal })
      .then(result => { setData(result); setError('') }).catch(error => { if (!controller.signal.aborted) setError(error.message) })
    return () => controller.abort()
  }, [path, requestParams, project.revision])
  function change(key: string, value: string) {
    const next = new URLSearchParams(params)
    next.delete('offset')
    if (value) next.set(key, value); else next.delete(key)
    update(next, { replace: true })
  }
  return <><Page title="Data explorer" subtitle="Search normalized claims, raw fields and exact source locators." actions={<Button onClick={() => void action.run(() => download(`${path}/exports/facts?${filter}`, `facts-r${project.revision}.csv`))}><Download size={16} /> Export CSV</Button>} />
    {action.notice}<div className="panel filter-row"><label><Search size={15} />Search fields<input value={query} onChange={event => change('q', event.target.value)} placeholder="Field, value or file" /></label>
      <label>Asset<select value={asset} onChange={event => change('asset', event.target.value)}><option value="">All assets</option>{project.assets?.map(a => <option key={a.id} value={a.id}>{a.label} · {a.system}</option>)}</select></label>
      <label>Source<select value={source} onChange={event => change('source', event.target.value)}><option value="">All sources</option>{project.sources?.filter(s => project.active?.includes(s.id)).map(s => <option value={s.id} key={s.id}>{s.name}</option>)}</select></label>
    </div>
    {error ? <p role="alert" className="notice error">{error}</p> : !data ? <Empty>Loading evidence fields…</Empty> : <section className="panel">
      <div className="panel-heading"><h2>Evidence fields</h2><p>{data.total} matching records · Revision {data.revision}</p></div>
      {!data.data.length ? <Empty>No fields match these filters.</Empty> : <div className="table-wrap"><table><thead><tr><th>Field</th><th>Raw value</th><th>Normalized</th><th>Status</th><th>Source locator</th></tr></thead><tbody>
        {data.data.map(fact => <tr key={fact.id}><td><strong>{fact.key}</strong></td><td className="raw-cell">{fact.raw ?? 'Unknown'}{fact.formula && <small className="block-note">Formula {fact.formula}</small>}</td>
          <td>{fact.value ?? 'Unknown'} {fact.unit}</td><td><Badge tone={fact.status}>{readable(fact.status)}</Badge></td><td><Link to={`${path}/evidence?source=${fact.source}&block=${fact.id}`}>{fact.source_name}</Link><small className="block-note">{fact.locator}</small></td></tr>)}
      </tbody></table></div>}
      {data.total > 50 && <div className="panel-footer pagination"><Button disabled={offset === 0} onClick={() => change('offset', String(offset - 50))}>Previous</Button><span>{offset + 1}–{Math.min(offset + 50, data.total)} of {data.total}</span><Button disabled={offset + 50 >= data.total} onClick={() => change('offset', String(offset + 50))}>Next</Button></div>}
    </section>}</>
}

type Block = { id: string; raw: string | null; locator: string; field: string; formula?: string; method?: string;
  ocr_text?: string; ocr_confidence?: number;
  review_required?: boolean; review?: { disposition: string; reason: string }; candidates?: string[]; header?: string; header_page?: number; header_locator?: string }
function RegionDetails({ item, endpoint, project, reload }: { item: Block; endpoint: string; project: WorkspaceProps['project']; reload: WorkspaceProps['reload'] }) {
  const action = useAction()
  const [preview, setPreview] = useState('')
  const [disposition, choose] = useState('mapped')
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    void action.run(async () => {
      const values: Record<string,string> = {}
      if (disposition === 'mapped') for (const line of String(form.get('fields')).split('\n')) {
        const eq = line.indexOf('=')
        const field = line.slice(0,eq).trim()
        if (eq < 1 || !field || field in values) throw new Error('Enter one unique field=value pair per line.')
        values[field] = line.slice(eq+1).trim()
      }
      await request(endpoint + '/review', post({ revision: project.revision, disposition, reason: form.get('reason'), values, more_rows: form.get('more') === 'on' }))
      await reload()
    }, 'Evidence review saved.')
  }
  return <details><summary>Inspect evidence</summary>
    {item.ocr_text && <p>OCR read “{item.ocr_text}” (confidence {item.ocr_confidence} / 100).</p>}
    {item.header && <p>Column {item.header}{item.header_page ? ` from page ${item.header_page}` : item.header_locator ? ` at ${item.header_locator}` : ''}</p>}
    {item.candidates && <p>Possible meanings: {item.candidates.join(' or ')}</p>}
    {/^Page \d+/.test(item.locator) && <Button disabled={action.busy} onClick={() => void action.run(async () => {
      if (preview) setPreview('')
      else setPreview(URL.createObjectURL(await (await raw(endpoint + '/preview')).blob()))
    })}>{preview ? 'Hide page' : 'View source page'}</Button>}
    {preview && <img style={{ maxWidth: '100%' }} src={preview} alt={item.locator} />}
    {item.review && <p>{readable(item.review.disposition)}: {item.review.reason}</p>}
    {item.review_required && !item.review && editor(project) && <form onSubmit={submit}>
      <label>Review outcome<select value={disposition} onChange={e => choose(e.target.value)}><option value="mapped">Record verified fields</option><option value="decorative">Decorative content</option><option value="unreadable">Unreadable content</option></select></label>
      {disposition === 'mapped' && <label>Verified fields, one per line<textarea required name="fields" defaultValue={item.ocr_text ? `${item.field}=${item.raw}` : ''} placeholder={'asset_id=B-42\nchainage_system=design\nspan_m=25'} /></label>}
      {disposition === 'mapped' && <label><input type="checkbox" name="more" /> More rows in this region need review</label>}
      <label>Evidence and interpretation<textarea required minLength={3} name="reason" /></label><Button disabled={action.busy}>Save review</Button>
    </form>}{action.notice}</details>
}
type EvidencePage = { source: Source; data: Block[]; total: number; observations?: { id: string; title: string; revision: number }[] }
export function Evidence({ project, path, reload }: WorkspaceProps) {
  const [unresolved, setUnresolved] = useState(false)
  const [params, setParams] = useSearchParams()
  const [offset, setOffset] = useState(0)
  const id = params.get('source') || project.sources?.[0]?.id
  const block = params.get('block')
  const [payload, setPayload] = useState<EvidencePage>()
  const [error, setError] = useState('')
  const action = useAction()
  useEffect(() => {
    if (!id) return
    const controller = new AbortController()
    const query = new URLSearchParams({ offset: String(offset), unresolved: String(unresolved) })
    if (block) query.set('block', block)
    request<EvidencePage>(`${path}/sources/${id}/evidence?${query}`, { signal: controller.signal })
      .then(data => { setPayload(data); setError('') }).catch(error => { if (!controller.signal.aborted) setError(error.message) })
    return () => controller.abort()
  }, [id, path, offset, block, unresolved, project.revision])
  return <><Page title="Source evidence" subtitle="Inspect the original registration and extracted records." />
    {!id ? <Empty>Source evidence will appear after the first upload.</Empty> : <div className="two-panels">
      <section className="panel source-list"><div className="panel-heading"><h2>Sources</h2></div>{project.sources?.map(source => <button key={source.id} className={id === source.id ? 'selected' : ''}
        onClick={() => { setOffset(0); setParams({ source: source.id }) }}>{source.name}<small>{readable(source.role)} · {source.evidence_count} records</small></button>)}</section>
      <section className="panel">{error ? <p role="alert" className="notice error">{error}</p> : payload?.source.id !== id ? <Empty>Loading source…</Empty> : <>
        <div className="panel-heading between"><div><h2>{payload.source.name}</h2><p>{payload.total} records · {readable(payload.source.status)}</p></div>
          <Button onClick={() => void action.run(() => download(`${path}/sources/${id}/original`, payload.source.name.split('/').at(-1)!))}><Download size={16} /> Original</Button></div>{action.notice}
        {payload.source.coverage && <div className="panel-footer"><b>Extraction coverage</b><p>{payload.source.coverage.pages != null && `${payload.source.coverage.inspected} of ${payload.source.coverage.pages} pages inspected. `}{payload.source.coverage.table_rows != null && `${payload.source.coverage.table_rows} structured rows extracted. `}{payload.source.coverage.unresolved_regions != null && `${payload.source.coverage.unresolved_regions} regions flagged. `}{payload.source.coverage.unresolved} items awaiting review.</p>
          <label><input type="checkbox" checked={unresolved} onChange={e => { setUnresolved(e.target.checked); setOffset(0); setParams({source: id}) }} /> Show items awaiting review</label></div>}
        {!payload.data.length && <Empty>This source has no readable evidence records.</Empty>}
        {!!payload.source.page_batches?.length && <details className="panel-footer"><summary>Download full page evidence</summary>
          {payload.source.page_batches.map(batch => <Button key={batch.first} disabled={action.busy} onClick={() => void action.run(() =>
            download(`${path}/sources/${id}/batches/${batch.first}`, `pages-${batch.first}-${batch.last}.json.gz`))}>
            Pages {batch.first}–{batch.last} ({batch.blocks} blocks)</Button>)}</details>}
        <div className="evidence-blocks">{payload.data.map(item => <article key={item.id} className={block === item.id ? 'selected' : ''}><strong>{item.field}</strong><small>{item.locator}</small><div>{item.raw ?? 'Unknown'}</div>{item.formula && <code>{item.formula}</code>}{(item.review_required || item.header) && <RegionDetails item={item} endpoint={`${path}/sources/${id}/evidence/${item.id}`} project={project} reload={reload} />}</article>)}</div>
        {block && payload.data[0]?.id === block && payload.observations?.map(item => <p key={item.id}><Link to={`${path}/observations?finding=${item.id}`}>{item.title} · Revision {item.revision}</Link></p>)}
        {block && <div className="panel-footer"><Button onClick={() => { setOffset(0); setParams({ source: id }) }}>View all records</Button></div>}
        {!block && payload.total > 100 && <div className="panel-footer pagination"><Button disabled={offset === 0} onClick={() => setOffset(offset - 100)}>Previous</Button><span>{offset + 1}–{Math.min(offset + 100, payload.total)}</span><Button disabled={offset + 100 >= payload.total} onClick={() => setOffset(offset + 100)}>Next</Button></div>}
      </>}</section>
    </div>}</>
}

function ProofPage({ endpoint, locator }: { endpoint: string; locator: string }) {
  const [open, setOpen] = useState(false)
  const [image, setImage] = useState('')
  const [error, setError] = useState('')
  useEffect(() => {
    if (!open) return
    const controller = new AbortController()
    let objectUrl = ''
    raw(endpoint, { signal: controller.signal }).then(response => response.blob()).then(blob => {
      if (controller.signal.aborted) return
      objectUrl = URL.createObjectURL(blob)
      setImage(objectUrl)
    }).catch(error => { if (!controller.signal.aborted) setError(String(error)) })
    return () => {
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [open, endpoint])
  return <><Button aria-expanded={open} onClick={() => { setImage(''); setError(''); setOpen(!open) }}>
    {open ? 'Hide source page' : 'Show source page'}</Button>
    {open && (error ? <small role="alert">{error}</small> : image ?
      <img style={{ width: '100%', height: 'auto' }} src={image} alt={`Original evidence at ${locator}`} /> :
      <small role="status">Loading source page…</small>)}</>
}

export function Observations({ project, path, reload }: WorkspaceProps) {
  const [params, setParams] = useSearchParams()
  const severity = params.get('severity') || '', filter = params.get('state') || '', asset = params.get('asset') || ''
  const finding = params.get('finding') || ''
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  const [page, setPage] = useState<{ total: number; data: Observation[] }>()
  const [proof, setProof] = useState<Observation & { can_resolve: boolean }>()
  const [listError, setListError] = useState('')
  const [proofError, setProofError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    const query = new URLSearchParams({ severity, state: filter, asset, offset: String(offset) })
    setListError('')
    setPage(undefined)
    request<{ total: number; data: Observation[] }>(`${path}/observations?${query}`, { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setPage(result) })
      .catch(error => { if (!controller.signal.aborted) setListError(String(error)) })
    return () => controller.abort()
  }, [path, project, severity, filter, asset, offset])
  useEffect(() => {
    const controller = new AbortController()
    setProofError('')
    if (finding) request<Observation & { can_resolve: boolean }>(`${path}/observations/${encodeURIComponent(finding)}`, { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setProof(result) })
      .catch(error => { if (!controller.signal.aborted) { setProof(undefined); setProofError(String(error)) } })
    else setProof(undefined)
    return () => controller.abort()
  }, [finding, path, project])
  const selected = proof?.id === finding ? proof : undefined
  const observations = page?.data || []
  const action = useAction()
  const drawer = useRef<HTMLDialogElement>(null)
  const states = ['machine_proposed', 'confirmed', 'rejected', 'needs_verification', 'clarification_requested', 'resolved', 'reopened']
  function change(key: string, value: string) {
    const next = new URLSearchParams(params)
    if (['severity', 'state', 'asset'].includes(key)) next.delete('offset')
    if (value) next.set(key, value); else next.delete(key)
    setParams(next, { replace: true })
  }
  useEffect(() => { if (selected && !drawer.current?.open) drawer.current?.showModal() }, [selected])
  function decide(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selected) return
    const form = event.currentTarget
    const values = new FormData(form)
    void action.run(async () => {
      await request(`${path}/observations/${selected.id}/decisions`, post({ action: values.get('state'), reason: values.get('reason'), severity: values.get('override') || null, version: selected.version }))
      form.reset(); await reload()
    }, 'Decision recorded.')
  }
  return <><Page title="Observations" subtitle="Review reproducible checks and record officer decisions." />
    <div className="panel filter-row"><label>Severity<select value={severity} onChange={event => change('severity', event.target.value)}><option value="">All severities</option>{['Critical', 'Major', 'Minor', 'Advisory'].map(value => <option key={value}>{value}</option>)}</select></label>
      <label>Status<select value={filter} onChange={event => change('state', event.target.value)}><option value="">All statuses</option>{states.map(state => <option key={state} value={state}>{readable(state)}</option>)}</select></label>
      <label>Asset<select value={asset} onChange={event => change('asset', event.target.value)}><option value="">All assets</option>{project.assets?.map(a => <option key={a.id} value={a.id}>{a.label}</option>)}</select></label></div>
    {proofError && <p role="alert">{proofError}</p>}
    <section className="panel">{listError ? <p role="alert">{listError}</p> : !page ? <Empty>Loading observations…</Empty> : !observations.length ? <Empty>No observations match these filters.</Empty> : <div className="table-wrap"><table><thead><tr><th>Finding</th><th>Asset</th><th>Severity</th><th>State</th><th>Revision</th></tr></thead><tbody>
      {observations.map(item => <tr key={item.id}><td><button className="text-button" onClick={() => change('finding', item.id)}>{item.check.title}</button><small className="block-note">{item.check.category}</small></td>
        <td>{item.check.asset?.split(':').at(-1) || 'Unlinked'}</td><td><Badge tone={item.severity_override || item.check.severity}>{item.severity_override || item.check.severity}</Badge></td>
        <td>{readable(item.state)}{!item.current && <small className="block-note">Historical · {readable(item.revalidation || 'superseded')}</small>}</td><td>{item.check.revision}</td></tr>)}
    </tbody></table></div>}
      {page && (page.total > 50 || offset > 0) && <div className="pagination"><Button disabled={!offset} onClick={() => change('offset', String(Math.max(0, offset - 50)))}>Previous</Button><span>{page.total} findings</span><Button disabled={offset + 50 >= page.total} onClick={() => change('offset', String(offset + 50))}>Next</Button></div>}</section>
    {selected && <dialog ref={drawer} className="proof-dialog" onClose={() => change('finding', '')} onCancel={() => change('finding', '')} aria-labelledby="proof-title">
      <motion.div initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: .18 }}><div className="panel-heading between"><div><h2 id="proof-title">{selected.check.title}</h2><p>{selected.check.asset && <>Asset {selected.check.asset} · </>}Rule {selected.check.rule} · v{selected.check.rule_version} · Revision {selected.check.revision}</p></div><Button variant="ghost" aria-label="Close proof" onClick={() => drawer.current?.close()}><X size={19} /></Button></div>
        <div className="drawer-content"><div className="between"><Badge tone={selected.check.severity}>Proposed {selected.check.severity}</Badge><span>{readable(selected.state)}</span></div>
          <h3>Calculation trace</h3><div className="trace">{selected.check.trace}</div><p>{selected.check.clause ? `Registered clause ${selected.check.clause}` : 'Internal consistency check'}</p>
          <h3>Source comparison</h3><div className="proof-grid">{selected.check.inputs.map(fact => <article key={fact.id}><Badge>{readable(fact.role)}</Badge><strong>{fact.raw ?? 'Unknown'}</strong><span>{fact.value ?? 'Unknown'} {fact.unit} normalized</span><Link to={`${path}/evidence?source=${fact.source}&block=${fact.id}`}>{fact.source_name} <ExternalLink size={13} /></Link><small>{fact.locator}</small>
            {/^Page \d+\b/.test(fact.locator) && project.sources?.some(source => source.id === fact.source && source.mime === 'application/pdf') &&
              <ProofPage key={path + fact.source + fact.id} endpoint={`${path}/sources/${fact.source}/evidence/${fact.id}/preview`} locator={fact.locator} />}
          </article>)}</div>
          {project.tasks.filter(task => task.observation === selected.id).map(task => <p key={task.id}><Link to={`${path}/field?task=${task.id}`}>{task.title}</Link> · {readable(task.state)}</p>)}
          {editor(project) && selected.current && <p><Link to={`${path}/field?${new URLSearchParams({finding: selected.id, asset: selected.check.asset || '', title: selected.check.title.slice(0,150)})}`}>Assign field verification</Link></p>}
          {editor(project) && <form className="review-form" onSubmit={decide}><h3>Record a decision</h3><div className="form-grid tight"><label>Action<select name="state">{states.filter(state => state !== 'machine_proposed' && (state !== 'resolved' || selected.can_resolve)).map(state => <option key={state} value={state}>{readable(state)}</option>)}</select></label>
            <label>Severity override<select name="override"><option value="">Keep existing</option>{['Critical', 'Major', 'Minor', 'Advisory'].map(value => <option key={value}>{value}</option>)}</select></label></div>
            <label>Reason<textarea name="reason" minLength={3} required /></label>{action.notice}<Button variant="primary" disabled={action.busy}>Save decision</Button>
          </form>}
          {!!selected.history.length && <><h3>Decision history</h3><ul className="timeline">{[...selected.history].reverse().map((entry, i) => <li key={i}><strong>{readable(entry.action)}</strong><span>{entry.reason}</span><small>{date(entry.at)} · {entry.actor}</small></li>)}</ul></>}
        </div></motion.div></dialog>}
  </>
}
