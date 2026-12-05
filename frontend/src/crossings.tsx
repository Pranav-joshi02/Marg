import { useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Badge, date, editor, Empty, Page, readable, useAction, type WorkspaceProps } from './app'
import { Button } from './components/ui/button'
import { post, request } from './lib/api'
import { station } from './overview'
import type { Fact } from './types'

const slots = { request: 'Consultation request', decision: 'Recorded decision', mapping: 'Chainage mapping', schedule: 'Structure schedule', drawing: 'Drawing', takeoff: 'Quantity take-off', boq: 'BOQ item', omission: 'Confirmed schedule omission', exclusion: 'Approved exclusion', response: 'Consultant response' }
type Slot = keyof typeof slots
type Line = [number, number, number, number]
type Dimension = { line: Line; label: [number, number]; context: Line[] }
type Ref = { id: string; source: string; name: string; locator: string; value: string; current: boolean; dimension?: Dimension }
type Crossing = {
  id: string; title: string; version: number; state: string; authority: string; condition: string
  requested_system:string; requested_station:string|null; system: string; asset: string | null; chainage: number | null; links: Partial<Record<Slot, Ref>>
  origins: Partial<Record<Slot, Ref>>; candidates:{evidence:Ref;basis:string[]}[];repeats:{slot:Slot;evidence:Ref}[]; derivations: {origin:string;mentions:string[]}[]; questions: string[]
  cost: { item: string; volume: string; rate: string; dimensions: string[] } | null
  history: { actor: string; at: string; version: number; reason: string; revision: number }[]
}

type RegisterRow = Pick<Crossing,'id'|'title'|'state'|'system'|'chainage'> & {open_questions:number}

function Drawing({ dimension, value }: { dimension: Dimension; value: string }) {
  const [x, y, end] = dimension.line
  return <figure className="cross-dimension"><svg role="img" aria-label={`Dimension ${value} with selected endpoints`} viewBox={`${x-12} ${-y-28} ${end-x+24} 53`}>
    {dimension.context.map(([a,b,c,d], i) => <line key={i} x1={a} y1={-b} x2={c} y2={-d} stroke="#8297a3" />)}
    <line x1={x} y1={-y} x2={end} y2={-y} stroke="#087e83" strokeWidth="2" />
    {[x,end].map(a => <circle key={a} cx={a} cy={-y} r="2.5" fill="#087e83" />)}
    <text x={dimension.label[0]} y={-dimension.label[1]} fontSize="8">{value}</text>
  </svg><figcaption>Vector detail · highlighted endpoints</figcaption></figure>
}

function EvidenceLink({ path, evidence }: { path: string; evidence: Ref }) {
  return <Link to={`${path}/evidence?source=${evidence.source}&block=${evidence.id}`}>{evidence.name} · {evidence.locator}</Link>
}

function Picker({ path, label, value, onChange, initial = '', role }: {
  path: string; label: string; value: string; onChange: (value: string) => void; initial?: string; role?: string
}) {
  const [query, setQuery] = useState(initial)
  const [page, setPage] = useState(0)
  const [result, setResult] = useState<{data: Fact[]; total: number}>()
  const [error, setError] = useState('')
  const [dimension, setDimension] = useState<Dimension>()
  const selected = result?.data.find(f => f.id === value)
  useEffect(() => {
    const c = new AbortController()
    const search = new URLSearchParams({q: query, offset: String(page*20), limit:'20', role:role || '', evidence_only:'true'})
    setResult(undefined); setError('')
    const timer = window.setTimeout(() => {
      request<{data: Fact[]; total: number}>(`${path}/facts?${search}`, {signal:c.signal}).then(r => {
        if (!c.signal.aborted) setResult(r)
      }).catch(e => { if (!c.signal.aborted) setError(e.message) })
    }, 180)
    return () => { clearTimeout(timer); c.abort() }
  }, [query,page,path,role])
  useEffect(() => {
    setDimension(undefined)
    if (!selected || selected.key !== 'generic.dimension candidate') return
    const c = new AbortController()
    request<{data: {dimension?: Dimension}[]}>(`${path}/sources/${selected.source}/evidence?block=${selected.id}`, {signal:c.signal})
      .then(r => { if (!c.signal.aborted) setDimension(r.data[0]?.dimension) })
      .catch(e => { if (!c.signal.aborted) setError(e.message) })
    return () => c.abort()
  }, [selected,path])
  return <fieldset><legend>{label}</legend><label>Find passage or cell<input value={query} onChange={e => {setQuery(e.target.value); setPage(0); onChange('')}} /></label>
    <label>Source record<select value={value} onChange={e => onChange(e.target.value)}><option value="">Choose a record</option>
      {result?.data.map(f => <option key={f.id} value={f.id}>{f.raw} · {f.source_name} · {f.locator}</option>)}</select></label>
    {error && <p role="alert">{error}</p>}{result && <small>{result.total} matching records</small>}
    {result && result.total > 20 && <div className="page-actions"><Button type="button" disabled={!page} onClick={() => {setPage(page-1); onChange('')}}>Previous</Button>
      <Button type="button" disabled={(page+1)*20 >= result.total} onClick={() => {setPage(page+1); onChange('')}}>Next</Button></div>}
    {dimension && <Drawing dimension={dimension} value={selected?.raw || ''} />}
  </fieldset>
}

function ReviewForm({ row, path, revision, saved, passage, candidate }: {row?: Crossing; passage?: Ref; candidate?:Ref; path:string; revision:number; saved:(id:string)=>void}) {
  const [slot,setSlot] = useState<Slot>(candidate?'schedule':'decision')
  const [block,setBlock] = useState(candidate?.id || passage?.id || '')
  const [origin,setOrigin] = useState('')
  const [derived,setDerived] = useState(false)
  const [state,setState] = useState(row?.state || 'requested')
  const [remove,setRemove] = useState(false)
  const action = useAction()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    void action.run(async () => {
      if (row) {
        await request(`${path}/crossings/${row.id}/review`,post({revision,version:row.version,slot,block:remove?null:block,origin:derived&&!remove?origin:null,state,
          reason:data.get('reason'),authority:data.get('authority') || '',condition:data.get('condition') || ''}))
        saved(row.id)
      } else {
        const r = await request<{id:string}>(`${path}/crossings`,post({revision,passage:block,title:data.get('title')}))
        saved(r.id)
      }
    })
  }
  return <form className="panel-footer cross-form" onSubmit={submit}>
    {row ? <label>Evidence to review<select value={slot} onChange={e=>{setSlot(e.target.value as Slot);setBlock('');setOrigin('');setDerived(false);setRemove(false)}}>
      {Object.entries(slots).map(([k,v])=><option value={k} key={k}>{v}</option>)}</select></label>
      : <label>Crossing name or reference<input name="title" minLength={3} maxLength={150} required /></label>}
    {row?.links[slot] && slot!=='request' && <label className="inline-label"><input type="checkbox" checked={remove} onChange={e=>setRemove(e.target.checked)} />Withdraw this link</label>}
    {passage && <blockquote>{passage.value}<br/><EvidenceLink path={path} evidence={passage}/></blockquote>}
    {candidate && slot==='schedule' && block===candidate.id && <blockquote>Proposed schedule match · {candidate.value}<br/><EvidenceLink path={path} evidence={candidate}/></blockquote>}
    {!passage && !(candidate && slot==='schedule' && block===candidate.id) && !remove && <Picker key={slot} path={path} label={row?slots[slot]:'Consultation passage'} value={block} onChange={setBlock}
      initial={row && ['schedule','takeoff'].includes(slot)?row.title:''} role={slot==='omission'?'schedule':row && ['schedule','boq','drawing'].includes(slot)?slot:undefined} />}
    {row && !remove && <><label className="inline-label"><input type="checkbox" checked={derived} onChange={e=>setDerived(e.target.checked)} />This passage explicitly derives from another record</label>
      {derived && <Picker path={path} label="Documented origin" value={origin} onChange={setOrigin} />}</>}
    {row && slot==='decision' && !remove && <><label>Decision<select value={state} onChange={e=>setState(e.target.value)}>{['requested','conditional','approved','rejected'].map(s=><option key={s} value={s}>{readable(s)}</option>)}</select></label>
      <label>Recorded authority<input name="authority" defaultValue={row.authority} required /></label>{state==='conditional' && <label>Outstanding condition<input name="condition" defaultValue={row.condition} required /></label>}</>}
    {row && <label>Reason for this interpretation<textarea name="reason" minLength={3} maxLength={1000} required /></label>}
    {action.notice}<Button variant="primary" disabled={action.busy || (!remove && (!block || (derived&&!origin)))}>{row?'Save review':'Register crossing'}</Button>
  </form>
}

function Impact({row,path,revision}: {row:Crossing; path:string; revision:number}) {
  const action=useAction()
  const [result,setResult]=useState<{volume:string;delta:string;amount:string;line?:number}>()
  const [draft,setDraft]=useState<File>()
  if (!row.cost) return <Empty>A preview requires a linked rectangular take-off and a matching INR rate per cubic metre.</Empty>
  const cost=row.cost
  function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const dims=new FormData(e.currentTarget).getAll('dimension')
    void action.run(async()=>{
      if (draft && draft.size>256000) throw new Error('Select a CSV up to 256 KB.')
      const input=draft?{takeoff_csv:await draft.text()}:{dimensions:dims}
      setResult(await request(`${path}/crossings/${row.id}/preview`,post({revision,version:row.version,...input})))
    })
  }
  return <form className="cross-form panel-footer" onSubmit={submit} onChange={()=>setResult(undefined)}>
    <p>Item {cost.item} · {cost.dimensions.join(' × ')} = {cost.volume} m³ · ₹{cost.rate}/m³</p>
    <label>Revised measurement sheet (optional CSV)<input type="file" accept=".csv,text/csv" onChange={e=>setDraft(e.target.files?.[0])}/></label>
    {!draft && <div className="cross-inputs">{['Draft length','Draft width','Draft depth'].map((label,i)=><label key={label}>{label} (m)<input name="dimension" type="number" step="any" min="0.000001" max="100000" required defaultValue={cost.dimensions[i]} /></label>)}</div>}
    <Button disabled={action.busy}>Preview line-item change</Button>{action.notice}
    {result && <output>{result.line && `${draft?.name}, line ${result.line} · `}Draft {result.volume} m³ · Change {result.delta} m³ · Estimated difference ₹{result.amount}</output>}
  </form>
}

export default function Crossings({project,path}: WorkspaceProps) {
  const [params,setParams]=useSearchParams()
  const [candidate,setCandidate]=useState<Ref>()
  const [passage,setPassage]=useState<Ref>()
  const [candidatePage,setCandidatePage]=useState(0)
  const [candidates,setCandidates]=useState<{data:Ref[];more:boolean}>()
  const [candidateError,setCandidateError]=useState('')
  const [refresh,setRefresh]=useState(0)
  const [form,setForm]=useState<'new'|'edit'|null>(null)
  const [data,setData]=useState<{revision:number;rows:RegisterRow[];missing:{document:string;crossings:string[]}[]}>()
  const [detail,setDetail]=useState<{row:Crossing;revision:number;sequence:number}>()
  const [detailError,setDetailError]=useState('')
  const [error,setError]=useState('')
  const chosen=params.get('revision') || ''
  const revision=chosen?Number(chosen):project.revision
  useEffect(()=>{
    const c=new AbortController()
    setData(undefined);setError('')
    request<{revision:number;rows:RegisterRow[];missing:{document:string;crossings:string[]}[]}>(`${path}/crossings?summary=true&revision=${revision}`,{signal:c.signal})
      .then(r=>{if (!c.signal.aborted) setData(r)}).catch(e=>{if(!c.signal.aborted)setError(e.message)})
    return ()=>c.abort()
  },[path,revision,refresh,project.crossing_reviews])
  useEffect(()=>{
    if(chosen) return
    const c=new AbortController()
    setCandidates(undefined);setCandidateError('')
    request<{data:Ref[];more:boolean}>(`${path}/crossing-candidates?offset=${candidatePage*10}`,{signal:c.signal})
      .then(r=>{if(!c.signal.aborted)setCandidates(r)}).catch(e=>{if(!c.signal.aborted)setCandidateError(e.message)})
    return ()=>c.abort()
  },[path,revision,chosen,candidatePage,refresh,project.crossing_reviews])
  const selection=data?.rows.find(r=>r.id===params.get('crossing')) || data?.rows[0]
  const selectedId=selection?.id
  useEffect(()=>{
    if(!selectedId) return
    const c=new AbortController()
    setDetailError('')
    request<{rows:Crossing[]}>(`${path}/crossings?revision=${revision}&case_id=${encodeURIComponent(selectedId)}`,{signal:c.signal})
      .then(r=>{if(!c.signal.aborted && r.rows[0])setDetail({row:r.rows[0],revision,sequence:refresh})})
      .catch(e=>{if(!c.signal.aborted)setDetailError(e.message)})
    return ()=>c.abort()
  },[path,revision,selectedId,refresh,project.crossing_reviews])
  const row=detail?.row.id===selectedId && detail?.revision===revision && detail.sequence===refresh ? detail.row : undefined
  const current=revision===project.revision
  const canWrite=current&&editor(project)
  function choose(id:string) { const p=new URLSearchParams(params);p.set('crossing',id);setParams(p);setCandidate(undefined);setForm(null) }
  function saved(id:string) {choose(id);setRefresh(v=>v+1)}
  const groups=new Map<string,RegisterRow[]>()
  for (const crossing of data?.rows || []) {
    const group=crossing.chainage===null?'Unmapped':readable(crossing.system)+' chainage'
    if (!groups.has(group)) groups.set(group,[])
    groups.get(group)!.push(crossing)
  }
  return <><Page title="Crossing appraisal" subtitle="Trace consultation decisions through the drawing, schedule and estimate." actions={<>
    <select aria-label="Crossing revision" value={chosen} onChange={e=>{setParams(e.target.value?{revision:e.target.value}:{});setForm(null)}}><option value="">Current revision {project.revision}</option>
      {project.revisions?.filter(r=>r.id!==project.revision).map(r=><option key={r.id} value={r.id}>Revision {r.id}</option>)}</select>
    {canWrite && <Button variant="primary" onClick={()=>{setPassage(undefined);setForm(form==='new'?null:'new')}}>{form==='new'?'Cancel':'Register crossing'}</Button>}</>} />
    {error && <p role="alert" className="notice error">{error} <Button onClick={()=>setRefresh(v=>v+1)}>Retry</Button></p>}
    {current && canWrite && <details className="panel panel-footer"><summary>Consultation passages to review</summary>
      {candidateError && <p role="alert">{candidateError}</p>}{candidates?.data.map(ref=><p key={ref.id}>{ref.value} · <EvidenceLink path={path} evidence={ref}/> <Button onClick={()=>{setPassage(ref);setForm('new')}}>Register passage</Button></p>)}
      {candidates && !candidates.data.length && <p>No unregistered matching passages on this page.</p>}
      {candidatePage>0 && <Button onClick={()=>setCandidatePage(candidatePage-1)}>Previous</Button>}{candidates?.more && <Button onClick={()=>setCandidatePage(candidatePage+1)}>Next</Button>}
    </details>}
    {form==='new' && canWrite && <section className="panel"><ReviewForm key={passage?.id || 'new'} passage={passage} path={path} revision={revision} saved={saved}/></section>}
    {!data ? !error && <Empty>Loading crossing register…</Empty> : !selection ? <Empty>No crossings registered for this revision. Register a passage from an uploaded consultation or report to start a review.</Empty> : !row ? <Empty>{detailError || 'Loading crossing evidence…'}{detailError && <Button onClick={()=>setRefresh(v=>v+1)}>Retry</Button>}</Empty> : <>
      {data.missing.length>0 && <section className="panel"><div className="panel-heading"><h2>Shared evidence requests</h2></div><div className="panel-footer">{data.missing.map(m=><p key={m.document}>Supply the {m.document} for {m.crossings.length} approved crossing(s): {m.crossings.map(id=>data.rows.find(r=>r.id===id)?.title).join(', ')}</p>)}</div></section>}
      <section className="panel"><div className="panel-heading"><h2>Corridor register</h2></div>{Array.from(groups,([name,rows])=><div className="panel-footer" key={name}><h3>{name}</h3>{name!=='Unmapped' && <div className="cross-strip" aria-label={name+' overview'}>{rows.map(r=>{
        const first=rows[0].chainage!, last=rows[rows.length-1].chainage!
        const left=last===first?50:3+94*(r.chainage!-first)/(last-first)
        return <button key={r.id} style={{left:left+'%'}} title={r.title+' · '+station(r.chainage)} aria-label={'Select '+r.title} aria-pressed={r.id===row.id} onClick={()=>choose(r.id)}/>
      })}</div>}<div className="asset-list">{rows.map(r=><button key={r.id} aria-pressed={r.id===row.id} onClick={()=>choose(r.id)}><strong>{r.title}</strong><span>{r.chainage===null?'Location unverified':station(r.chainage)}</span><small>{r.open_questions} open questions</small></button>)}</div></div>)}</section>
      <section className="panel"><div className="panel-heading between"><div><h2>{row.title}</h2><p>{row.authority || 'Decision awaiting review'} · <Badge tone={row.state==='approved'?'parsed':'advisory'}>{readable(row.state)}</Badge></p></div>
        {canWrite && <Button onClick={()=>{setCandidate(undefined);setForm(form==='edit'?null:'edit')}}>{form==='edit'?'Cancel review':'Review evidence'}</Button>}</div>
        {form==='edit' && canWrite && <ReviewForm key={row.id+row.version+(candidate?.id || '')} candidate={candidate} row={row} path={path} revision={revision} saved={saved}/>}
        {row.candidates.length>0 && <div className="panel-footer"><h3>Possible schedule matches</h3>{row.candidates.map(c=><p key={c.evidence.id}>{c.evidence.value} · Matching {c.basis.map(readable).join(', ')} · <EvidenceLink path={path} evidence={c.evidence}/> {canWrite && <Button onClick={()=>{setCandidate(c.evidence);setForm('edit')}}>Review match</Button>}</p>)}</div>}
        {row.repeats.map(r=><p className="panel-footer" key={r.slot}>Identical wording for {slots[r.slot].toLowerCase()} also appears in <EvidenceLink path={path} evidence={r.evidence}/>. Source relationship requires review.</p>)}
        {row.requested_station && <p className="panel-footer">Requested at {row.requested_station} ({row.requested_system || 'unknown reference'}) · Reviewed schedule {station(row.chainage)} {row.system}</p>}
        <div className="table-wrap"><table><thead><tr><th>Evidence</th><th>Reviewed passage or cell</th><th>Source</th></tr></thead><tbody>
          {Object.entries(slots).filter(([k])=>row.links[k as Slot] || ['decision','schedule','drawing','takeoff','boq'].includes(k)).map(([k,title])=>{
            const ref=row.links[k as Slot], origin=row.origins[k as Slot]
            return <tr key={k}><th>{title}</th><td>{ref?.value || 'Awaiting evidence'}{ref?.dimension && <Drawing dimension={ref.dimension} value={ref.value}/>}</td><td>{ref && <>
              <EvidenceLink path={path} evidence={ref}/>{!ref.current && <small className="block-note">Superseded source · requires review</small>}</>}
              {origin && <small className="block-note">Documented origin · <EvidenceLink path={path} evidence={origin}/></small>}</td></tr>
          })}</tbody></table></div>
        {row.derivations.map(d=><p className="panel-footer" key={d.origin}>Documented origin: {d.origin} · Reused by {d.mentions.join(', ')}</p>)}
      </section><section className="panel"><div className="panel-heading"><h2>What would settle this?</h2></div><div className="panel-footer">
        {row.questions.length?<ul>{row.questions.map(q=><li key={q}>{q}</li>)}</ul>:<p>No outstanding questions under the reviewed disposition.</p>}
        {current && project.tasks.filter(t=>t.crossing===row.id).map(t=><p key={t.id}><Link to={`${path}/field?task=${t.id}`}>{t.title}</Link> · {readable(t.state)}</p>)}
        {canWrite && <Link to={`${path}/field?crossing=${encodeURIComponent(row.id)}&asset=${encodeURIComponent(row.asset || '')}&title=${encodeURIComponent('Verify crossing '+row.title)}`}>Assign field verification</Link>}</div></section>
      {current && <section className="panel"><div className="panel-heading"><h2>Commercial preview</h2></div><Impact key={row.id+':'+row.version+':'+revision} row={row} path={path} revision={revision}/></section>}
      <details className="panel panel-footer"><summary>Officer review history ({row.history.length})</summary><ul>{row.history.map(h=><li key={h.version}>R{h.revision} · {date(h.at)} · {h.actor} · {h.reason}</li>)}</ul></details>
    </>}
  </>
}
