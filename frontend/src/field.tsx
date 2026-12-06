import { Camera, CloudUpload, Crosshair, Image as ImageIcon, Plus, QrCode } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Badge, date, editor, Empty, readable, useAction, type WorkspaceProps } from './app'
import { bannerSurface, ProjectBannerArt } from './components/project-banner'
import { Button } from './components/ui/button'
import { post, raw, request } from './lib/api'
import { cacheTaskList, discard, queue, queued, sendCapture, type Capture } from './lib/offline'
import { qrMatrix } from './lib/qr'
import type { Photo, ProjectCard } from './types'

function ImagePreview({ path, photo }: { path: string; photo: Photo }) {
  const [url, setUrl] = useState('')
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    let objectUrl = ''
    raw(`${path}/field-evidence/${photo.id}/image`, { signal: controller.signal })
      .then(result => result.blob()).then(blob => {
        if (!controller.signal.aborted) { objectUrl = URL.createObjectURL(blob); setUrl(objectUrl) }
      }).catch(error => { if (!controller.signal.aborted) setError(error.message) })
    return () => { controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [path, photo.id])
  return url ? <img src={url} alt="Submitted inspection evidence" /> : <Empty>{error || 'Loading photo…'}</Empty>
}

export function FieldWorkspace({ project, path, reload, user }: WorkspaceProps) {
  const [params, setParams] = useSearchParams()
  const [online, setOnline] = useState(navigator.onLine)
  const [assigning, setAssigning] = useState(editor(project) && (params.has('crossing') || params.has('finding')))
  const [selectedPhoto, setSelectedPhoto] = useState('')
  const [outbox, setOutbox] = useState<Capture[]>([])
  const [location, setLocation] = useState<Capture['location']>()
  const [locationMessage, setLocationMessage] = useState('')
  const [file, setFile] = useState<File>()
  const [preview, setPreview] = useState('')
  const [sending, setSending] = useState(false)
  const [showQr, setShowQr] = useState(false)
  const sendingRef = useRef(false)
  const action = useAction()
  const syncAction = useAction()
  const isEditor = editor(project)
  const viewer = project.viewer || user
  const task = project.tasks.find(task => task.id === params.get('task')) || project.tasks[0]
  const mobileUrl = typeof window === 'undefined' ? '' : `${window.location.origin}${path}/field${task ? `?task=${encodeURIComponent(task.id)}` : ''}`
  const qr = useMemo(() => {
    if (!showQr || !mobileUrl) return null
    try { return qrMatrix(mobileUrl) }
    catch { return null }
  }, [showQr, mobileUrl])

  const refreshQueue = useCallback(async () => { setOutbox(await queued(user, project.id)) }, [project.id, user])
  const sync = async () => {
    if (!navigator.onLine || sendingRef.current) return
    sendingRef.current = true
    setSending(true)
    try {
      await syncAction.run(async () => {
        let failure = ''
        let uploaded = false
        for (const item of await queued(user, project.id)) {
          try { await sendCapture(item); await discard(item.id); uploaded = true }
          catch (error) { failure ||= error instanceof Error ? error.message : String(error) }
        }
        await refreshQueue()
        if (uploaded) await reload()
        if (failure) throw new Error(failure)
      })
    } finally { sendingRef.current = false; setSending(false) }
  }

  useEffect(() => {
    void refreshQueue().catch(() => {})
    const connectivity = () => { setOnline(navigator.onLine); if (navigator.onLine) void sync() }
    window.addEventListener('online', connectivity); window.addEventListener('offline', connectivity)
    return () => { window.removeEventListener('online', connectivity); window.removeEventListener('offline', connectivity) }
  }, [refreshQueue, reload, user])
  useEffect(() => {
    if (!navigator.onLine) return
    const card: ProjectCard = { id: project.id, name: project.name, package: project.package, highway: project.highway,
      demo: project.demo, revision: project.revision, role: project.role, created_at: project.created_at, banner: project.banner }
    void cacheTaskList({ id: `${user}/${project.id}`, user, project: card, tasks: project.tasks.filter(item => item.assignee === viewer)
      .map(item => ({ ...item, target: null, notes: '' })) }).catch(() => {})
  }, [project, user, viewer])
  useEffect(() => {
    const url = file ? URL.createObjectURL(file) : ''
    setPreview(url)
    return () => { if (url) URL.revokeObjectURL(url) }
  }, [file])
  const reset = () => { setLocation(undefined); setLocationMessage(''); setFile(undefined) }
  function locate() {
    if (!navigator.geolocation) { setLocationMessage('Location is unavailable. You can submit an exception.'); return }
    setLocationMessage('Requesting location…')
    navigator.geolocation.getCurrentPosition(position => {
      setLocation({ latitude: position.coords.latitude, longitude: position.coords.longitude, accuracy: position.coords.accuracy, timestamp: position.timestamp })
      setLocationMessage(`Reading received with ±${Math.round(position.coords.accuracy)} m accuracy.`)
    }, () => { setLocation(undefined); setLocationMessage('Location unavailable. Add a note and submit for manual review.') }, { enableHighAccuracy: true, timeout: 12000, maximumAge: 0 })
  }
  function capture(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file || !task) return
    const form = event.currentTarget
    const values = new FormData(form)
    void action.run(async () => {
      const limit = 24 * 1024 * 1024
      if (file.size > limit) throw new Error('Photo exceeds the 24 MiB file limit.')
      const pending = await queued(user)
      if (pending.length >= 12 || pending.reduce((sum, item) => sum + item.file.size, file.size) > 48 * 1024 * 1024) throw new Error('Outbox limit reached. Sync or discard queued photos.')
      const id = crypto.randomUUID()
      await queue({ user, project: project.id, task: task.id, id, file, captured: new Date().toISOString(), notes: String(values.get('notes') || ''), location })
      form.reset(); reset(); await refreshQueue(); await sync()
    }, 'Photo saved. Check Sync outbox for pending uploads.')
  }
  function assign(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const value = (key: string) => String(form.get(key) || '')
    void action.run(async () => {
      const created = await request<{ id: string }>(`${path}/field-tasks`, post({ observation: params.get('finding'), crossing: params.get('crossing'), title: value('title'), notes: value('notes'), asset: value('asset') || null, assignee: value('assignee'),
        latitude: value('latitude') ? Number(value('latitude')) : null, longitude: value('longitude') ? Number(value('longitude')) : null,
        radius: Number(value('radius')), accuracy: Number(value('accuracy')) }))
      setAssigning(false); setParams({ task: created.id }); await reload()
    }, 'Field assignment created.')
  }
  const localPhoto = project.photos.find(photo => photo.id === selectedPhoto)
  const taskPhotos = project.photos.filter(photo => !task || photo.task === task.id)
  return <>
    <section className="panel project-hero-banner is-field">
      <div className="project-hero-copy">
        <div className="page-kicker"><Camera size={15} /> FIELD WORKSPACE <span /> REVISION {String(project.revision).padStart(2, '0')}</div>
        <h1>{project.name}</h1>
        <p className="project-hero-subtitle">{[project.highway, project.package, 'Inspection assignments, camera capture & photo review'].filter(Boolean).join(' · ')}</p>
        <div className="dashboard-meta">
          <Badge tone={online ? 'parsed' : 'advisory'}>{online ? 'Online' : 'Offline'}</Badge>
          <span>{project.tasks.length} visible assignments</span>
        </div>
        <div className="page-actions">
          {isEditor && online && <Button variant="primary" onClick={() => setAssigning(!assigning)}><Plus size={16} /> Assign task</Button>}
          <Button type="button" onClick={() => setShowQr(value => !value)}><QrCode size={16} /> {showQr ? 'Hide phone QR' : 'Phone capture QR'}</Button>
        </div>
      </div>
      <div className="project-hero-art" style={{ background: bannerSurface(project.id, project.banner) }}>
        <ProjectBannerArt projectId={project.id} banner={project.banner} alt={`${project.name} decorative field banner`} />
      </div>
    </section>
    {showQr && qr && <section className="panel panel-footer field-qr-card" aria-label="Workspace mobile capture QR">
      <div className="field-qr-box" aria-hidden="true">
        <svg viewBox={`0 0 ${qr.length + 8} ${qr.length + 8}`} width="164" height="164" shapeRendering="crispEdges">
          <rect width={qr.length + 8} height={qr.length + 8} fill="#ffffff" />
          {qr.flatMap((row, r) => row.map((on, c) => on ? <rect key={`${r}-${c}`} x={c + 4} y={r + 4} width="1" height="1" fill="#10263f" /> : null))}
        </svg>
      </div>
      <div>
        <h2>Scan to capture on phone ({project.name})</h2>
        <p>{task ? `Opens assigned task “${task.title}” directly on mobile camera view.` : `Opens field capture for workspace ${project.name}.`}</p>
        <code>{mobileUrl}</code>
      </div>
    </section>}
    {action.notice}
    {assigning && <form className="panel form-grid" onSubmit={assign}><label>Task title<input name="title" defaultValue={params.get('title') || ''} required minLength={3} /></label>
      <label>Assignee<select name="assignee">{Object.entries(project.members || {}).filter(([, role]) => ['owner', 'officer', 'field'].includes(role)).map(([member, role]) => <option value={member} key={member}>{member === viewer ? 'Me' : member} · {role}</option>)}</select></label>
      <label>Asset<select name="asset" defaultValue={params.get('asset') || ''}><option value="">Unlinked</option>{project.assets?.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}</select></label>
      <label>Geofence radius (m)<input name="radius" type="number" defaultValue={100} min={5} max={5000} required /></label>
      <label>Target latitude<input name="latitude" type="number" min={-90} max={90} step="any" /></label><label>Target longitude<input name="longitude" type="number" min={-180} max={180} step="any" /></label>
      <label>Maximum GPS uncertainty (m)<input name="accuracy" type="number" defaultValue={30} min={1} max={1000} required /></label>
      <label>Instructions<textarea name="notes" maxLength={2000} /></label><div><Button variant="primary" disabled={action.busy}>Create assignment</Button></div>
    </form>}
    <div className="two-panels"><section className="panel source-list"><div className="panel-heading"><h2>Assignments</h2><p>{project.tasks.length} visible tasks</p></div>
      {!project.tasks.length && <Empty>No assignments available.</Empty>}{project.tasks.map(item => <button className={item.id === task?.id ? 'selected' : ''} key={item.id} onClick={() => { reset(); setParams({ task: item.id }); setSelectedPhoto('') }}>
        {item.title}<small>{readable(item.state)} · {item.asset?.split(':').at(-1) || 'Unlinked'}</small></button>)}
    </section><section className="panel">{task ? <>
      <div className="panel-heading between"><div><h2>{task.title}</h2><p>{task.notes || 'No instructions recorded.'}</p></div><Badge tone={task.state}>{readable(task.state)}</Badge></div>
      <div className="panel-footer"><p>{task.target ? `Target ${task.target[1].toFixed(5)}, ${task.target[0].toFixed(5)} · ${task.radius} m radius` : 'Target coordinates unavailable in this view.'}</p>
        {task.observation && project.role !== 'field' && <p><Link to={`${path}/observations?finding=${encodeURIComponent(task.observation)}`}>View linked finding</Link></p>}
        {task.crossing && project.role !== 'field' && <p><Link to={`${path}/crossings?crossing=${encodeURIComponent(task.crossing)}`}>View linked crossing dossier</Link></p>}</div>
      {task.assignee === viewer && task.state !== 'verified' && <form key={task.id} className="panel-footer field-form" onSubmit={capture}>
        <div className="between"><h3>Capture photo</h3><Button type="button" onClick={locate}><Crosshair size={16} /> Get location</Button></div>
        {locationMessage && <p role="status">{locationMessage}</p>}
        <label className="drop"><Camera size={22} /><strong>{file?.name || 'Take or select a photo'}</strong><input name="photo" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" required onChange={event => setFile(event.target.files?.[0])} /></label>
        {preview && <img className="photo-preview" src={preview} alt="Photo selected for submission" />}
        <label>Notes<textarea name="notes" maxLength={2000} placeholder="Include any capture or location exception." /></label>
        <label className="inline-label"><input type="checkbox" required />I consent to submit this photo and any acquired location for project review.</label>
        <Button variant="primary" disabled={action.busy || !file}><CloudUpload size={16} /> {online ? 'Queue and sync' : 'Save to outbox'}</Button>
      </form>}
    </> : <Empty>{project.tasks.length ? 'Select an assignment to capture evidence.' : isEditor ? 'No field assignments exist in this workspace yet. Select “Assign task” above to create one and enable photo capture.' : 'No field assignments are currently assigned to your account in this workspace.'}</Empty>}</section></div>
    <section className="panel"><div className="panel-heading between"><div><h2>Sync outbox</h2><p>{outbox.length} queued on this device · 12 photos / 48 MiB limit</p></div><Button onClick={() => void sync()} disabled={sending || !online || !outbox.length}><CloudUpload size={16} />{sending ? 'Syncing…' : 'Sync now'}</Button></div>
      {syncAction.notice}{outbox.length > 0 && <ul className="timeline panel-footer">{outbox.map(item => <li key={item.id}><strong>{item.file.name}</strong><small>{date(item.captured)} · Awaiting acknowledgement</small><Button disabled={sending} onClick={() => void action.run(async () => { if (window.confirm('Discard this queued photo?')) { await discard(item.id); await refreshQueue() } })}>Discard</Button></li>)}</ul>}</section>
    <section className="panel"><div className="panel-heading"><h2>Submitted photos</h2><p>Server acknowledgements and officer review</p></div>
      {!taskPhotos.length ? <Empty>{project.photos.length ? 'No photos have been received for this assignment.' : 'No photos have been received.'}</Empty> : <div className="asset-list">{taskPhotos.map(photo => <button key={photo.id} aria-pressed={photo.id === selectedPhoto} onClick={() => setSelectedPhoto(photo.id)}>
        <ImageIcon size={18} /><strong>{readable(photo.state)}</strong><small>{readable(photo.location)} · {date(photo.received)}</small></button>)}</div>}
      {localPhoto && <div className="panel-footer field-form"><div className="photo-preview"><ImagePreview path={path} photo={localPhoto} /></div><p>{localPhoto.notes || 'No notes submitted.'}</p>
        <p>Location {readable(localPhoto.location)} · Distance {localPhoto.distance === null ? 'unknown' : `${localPhoto.distance} m`}</p>{localPhoto.review_reason && <p>{localPhoto.review_reason}</p>}
        {isEditor && localPhoto.state === 'pending' && <form className="inline-form" onSubmit={event => {
          event.preventDefault(); const data = new FormData(event.currentTarget)
          void action.run(async () => { await request(`${path}/field-evidence/${localPhoto.id}/review`, post({ action: data.get('decision'), reason: data.get('reason') })); await reload() }, 'Photo review recorded.')
        }}><select aria-label="Photo decision" name="decision"><option value="verified">Verify photo</option><option value="rejected">Request recapture</option></select><input name="reason" aria-label="Review reason" placeholder="Review reason" minLength={3} required /><Button variant="primary" disabled={action.busy}>Save review</Button></form>}</div>}
    </section>
  </>
}
