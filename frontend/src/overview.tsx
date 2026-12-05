import { ArrowDownToLine, ArrowRight, Box, CircleAlert, ClipboardCheck, FileCheck2, FileUp, Layers3, MapPin, Route, ScanLine } from 'lucide-react'
import { useLayoutEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import gsap from 'gsap'
import { Badge, date, editor, Empty, readable, useAction, type WorkspaceProps } from './app'
import { bannerSurface, ProjectBannerArt } from './components/project-banner'
import { Button } from './components/ui/button'
import { post, request } from './lib/api'
import type { Project } from './types'

export function station(value: number | null | undefined) {
  return value == null ? 'Unknown' : `KM ${Math.floor(value / 1000)}+${String(Math.floor(value % 1000)).padStart(3, '0')}`
}

export function RouteCanvas({ project, reduced, selected }: { project: Project; reduced: boolean; selected?: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useLayoutEffect(() => {
    const canvas = ref.current
    const ctx = canvas?.getContext('2d')
    if (!canvas || !ctx) return
    const lines: [number, number][][] = []
    const markers: [number, number][] = []
    const isPoint = (value: unknown): value is [number, number] =>
      Array.isArray(value) && Number.isFinite(value[0]) && Number.isFinite(value[1])
    for (const { geometry } of project.geojson?.features || []) {
      const coords = geometry?.coordinates
      if (!Array.isArray(coords)) continue
      if (geometry?.type === 'Point' && isPoint(coords)) markers.push(coords)
      const parts = geometry?.type === 'MultiLineString' ? coords : geometry?.type === 'LineString' ? [coords] : []
      for (const part of parts) {
        if (Array.isArray(part) && part.length > 1 && part.every(isPoint)) lines.push(part)
      }
    }
    const assets = (project.assets || []).filter(asset => isPoint(asset.point))
    let west = Infinity, east = -Infinity, south = Infinity, north = -Infinity
    function include([x, y]: [number, number]) {
      west = Math.min(west, x); east = Math.max(east, x)
      south = Math.min(south, y); north = Math.max(north, y)
    }
    lines.forEach(line => line.forEach(include))
    markers.forEach(include)
    assets.forEach(asset => include(asset.point!))
    const withIssues = new Set(project.audit_summary?.affected_assets ?? project.observations?.filter(o => o.current).map(o => o.check.asset))
    const progress = { t: reduced || matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 0 }
    function draw() {
      if (!canvas || !ctx) return
      const w = canvas.clientWidth, h = canvas.clientHeight, ratio = Math.min(devicePixelRatio, 2)
      if (canvas.width !== Math.round(w * ratio)) canvas.width = Math.round(w * ratio)
      if (canvas.height !== Math.round(h * ratio)) canvas.height = Math.round(h * ratio)
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
      ctx.fillStyle = '#0c2638'; ctx.fillRect(0, 0, w, h)
      const gradient = ctx.createLinearGradient(0, 0, w, h)
      gradient.addColorStop(0, '#153748'); gradient.addColorStop(1, '#0a2332')
      ctx.fillStyle = gradient; ctx.fillRect(0, 0, w, h)
      ctx.strokeStyle = '#274b5a'; ctx.globalAlpha = .53; ctx.lineWidth = 1
      for (let x = 15; x < w; x += 31) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke() }
      for (let y = 18; y < h; y += 31) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke() }
      ctx.globalAlpha = 1
      if (!Number.isFinite(west)) {
        const linear = (project.assets || []).filter((a): a is typeof a & { chainage: number } => a.chainage != null).sort((a, b) => a.chainage - b.chainage)
        if (!linear.length) return
        const minCh = linear[0].chainage, maxCh = linear[linear.length - 1].chainage
        const padX = 48, span = Math.max(1, w - padX * 2), midY = h / 2
        ctx.strokeStyle = '#24687a'; ctx.lineWidth = 8 * progress.t; ctx.lineCap = 'round'
        ctx.beginPath(); ctx.moveTo(padX, midY); ctx.lineTo(padX + span * progress.t, midY); ctx.stroke()
        ctx.strokeStyle = '#54e5d5'; ctx.lineWidth = 2.5
        ctx.beginPath(); ctx.moveTo(padX, midY); ctx.lineTo(padX + span * progress.t, midY); ctx.stroke()
        for (const asset of linear) {
          const frac = maxCh > minCh ? (asset.chainage - minCh) / (maxCh - minCh) : 0.5
          const x = padX + frac * span
          const fill = withIssues.has(asset.id) ? '#ffae65' : '#67e0d1'
          ctx.beginPath(); ctx.arc(x, midY, selected === asset.id ? 9 : 6, 0, Math.PI * 2); ctx.fillStyle = fill; ctx.fill()
          ctx.strokeStyle = '#10263f'; ctx.lineWidth = 2; ctx.stroke()
          ctx.font = 'bold 10px system-ui'; ctx.fillStyle = '#ebf7f7'; ctx.fillText(asset.label, Math.min(w - 42, x - 10), midY - 12)
          ctx.font = '10px system-ui'; ctx.fillStyle = '#a7c6d1'; ctx.fillText(station(asset.chainage), Math.min(w - 58, x - 18), midY + 20)
        }
        return
      }
      const longitudeScale = Math.cos((north + south) * Math.PI / 360)
      const spanX = (east - west) * longitudeScale, spanY = north - south
      const scale = Math.min(spanX ? Math.max(1, w - 50) / spanX : Infinity, spanY ? Math.max(1, h - 88) / spanY : Infinity)
      const factor = Number.isFinite(scale) ? scale : 1
      const xy = ([x, y]: [number, number]) => [
        w / 2 + (x - (west + east) / 2) * longitudeScale * factor,
        h / 2 - (y - (north + south) / 2) * factor,
      ] as const
      for (const line of lines) {
        const route = line.map(xy)
        ctx.beginPath(); ctx.moveTo(...route[0])
        const count = (route.length - 1) * progress.t
        for (let i = 1; i <= count; i++) ctx.lineTo(...route[i])
        const before = route[Math.floor(count)], after = route[Math.ceil(count)]
        if (before && after) ctx.lineTo(before[0] + (after[0] - before[0]) * (count % 1), before[1] + (after[1] - before[1]) * (count % 1))
        ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.strokeStyle = '#24687a'; ctx.lineWidth = 10; ctx.stroke()
        ctx.strokeStyle = '#54e5d5'; ctx.lineWidth = 3; ctx.stroke()
      }
      for (const point of markers) {
        const [x, y] = xy(point)
        ctx.fillStyle = '#eaf5ff'; ctx.fillRect(x - 3, y - 3, 6, 6)
      }
      for (const asset of assets) {
        const [x, y] = xy(asset.point!)
        const fill = withIssues.has(asset.id) ? '#ffae65' : '#67e0d1'
        ctx.beginPath(); ctx.arc(x, y, selected === asset.id ? 9 : 5.5, 0, Math.PI * 2); ctx.fillStyle = fill; ctx.fill()
        ctx.strokeStyle = '#10263f'; ctx.lineWidth = 2; ctx.stroke()
        ctx.font = 'bold 10px system-ui'; ctx.fillStyle = '#ebf7f7'; ctx.fillText(asset.label, Math.min(w - 38, x + 8), y - 8)
      }
    }
    const observer = new ResizeObserver(draw)
    observer.observe(canvas)
    draw()
    const tween = progress.t < 1 ? gsap.to(progress, { t: 1, duration: .65, ease: 'power2.out', onUpdate: draw }) : null
    return () => { observer.disconnect(); tween?.kill() }
  }, [project, reduced, selected])
  const hasGeometry = Boolean(project.geojson?.features.length || project.assets?.some(asset => asset.point))
  const hasLinear = !hasGeometry && Boolean(project.assets?.some(asset => asset.chainage != null))
  return <div className="route-visual"><canvas ref={ref} aria-label={hasGeometry ? 'Corridor schematic with location-tagged assets' : hasLinear ? 'Linear chainage corridor schematic' : 'No corridor geometry supplied'} role="img" />
    <div className="map-chip"><MapPin size={13} />{hasGeometry ? 'Corridor schematic' : hasLinear ? 'Chainage schematic (no GPS coords)' : 'No source geometry'}</div><div className="map-legend"><span><i /> Alignment</span>{project.geojson?.features.some(f => f.geometry?.type === 'Point') && <span>▪ Source point</span>}<span><i /> Review asset</span></div></div>
}

export function Overview({ project, path, reload, reduced }: WorkspaceProps) {
  const action = useAction()
  const sources = (project.sources || []).filter(item => project.active?.includes(item.id))
  const checks = project.checks || []
  const observations = (project.observations || []).filter(item => item.current)
  const parsed = sources.filter(item => item.status === 'parsed').length
  const summary = project.audit_summary
  const coverage = project.boq_coverage
  const completed = summary?.completed ?? checks.filter(item => ['pass', 'fail'].includes(item.outcome)).length
  const kpis = [
    { title: 'Source inventory', n: sources.length, hint: `${parsed} parsed of ${sources.length} registered`, icon: FileCheck2, tone: 'teal', view: 'documents' },
    { title: 'Checks completed', n: completed, hint: `${summary?.checks ?? checks.length} results in revision ${project.revision}`, icon: ClipboardCheck, tone: 'blue', view: 'geometry' },
    { title: 'Active observations', n: summary?.current ?? observations.length, hint: `${summary?.awaiting ?? observations.filter(o => o.state === 'machine_proposed').length} awaiting initial review`, icon: CircleAlert, tone: 'orange', view: 'observations' },
    { title: 'Field assignments', n: project.tasks.length, hint: `${project.photos.filter(p => p.state === 'pending').length} photos pending review`, icon: MapPin, tone: 'purple', view: 'field' },
  ]
  return <>
    <section className="panel project-hero-banner">
      <div className="project-hero-copy">
        <div className="page-kicker"><Route size={15} /> CORRIDOR WORKSPACE <span /> REVISION {String(project.revision).padStart(2, '0')}</div>
        <h1>{project.name}</h1>
        <p className="project-hero-subtitle">{[project.highway, project.package, 'DPR review and evidence workspace'].filter(Boolean).join(' · ')}</p>
        <div className="dashboard-meta">
          <Badge tone="parsed">Active workspace</Badge>
          <span>Updated {date(project.revisions?.at(-1)?.at || project.created_at)}</span>
        </div>
        <div className="page-actions">
          <Button asChild><Link to={`${path}/reports`}><ArrowDownToLine size={16} /> Reports</Link></Button>
          {editor(project) && <Button asChild variant="primary"><Link to={`${path}/documents`}><FileUp size={16} /> Upload sources</Link></Button>}
        </div>
      </div>
      <div className="project-hero-art" style={{ background: bannerSurface(project.id, project.banner) }}>
        <ProjectBannerArt projectId={project.id} banner={project.banner} alt={`${project.name} decorative project banner`} />
      </div>
    </section>
    <div className="kpi-grid">{kpis.map(({ title, n, hint, icon: Icon, tone, view }) => <Link to={`${path}/${view}`} key={title} className="panel kpi">
      <div className="between"><span className={`kpi-icon ${tone}`}><Icon size={18} /></span><ArrowRight size={15} className="muted" /></div>
      <span>{title}</span><strong>{n}</strong><small>{hint}</small>
    </Link>)}</div>
    <div className="overview-grid">
      <section className="panel overview-map"><div className="panel-heading between"><div><h2>Corridor intelligence</h2><p>Alignment and source-linked assets</p></div><div className="page-actions"><Button asChild variant="outline"><Link to={`${path}/model`}><Box size={15} /> 3D Model</Link></Button><Button asChild variant="ghost"><Link to={`${path}/corridor`}>Explore corridor <ArrowRight size={15} /></Link></Button></div></div>
        <RouteCanvas project={project} reduced={reduced} /><div className="map-bottom">{(project.assets || []).filter(a => a.chainage != null).slice(0, 5).map(asset => <Link key={asset.id} to={`${path}/corridor?asset=${encodeURIComponent(asset.id)}`}><strong>{asset.label}</strong><small>{station(asset.chainage)}</small></Link>)}</div>
      </section>
      <section className="panel readiness"><div className="panel-heading"><h2>Submission coverage</h2><p>Current revision checklist</p></div>
        {(project.manifest || []).length ? <ul>{project.manifest?.map(role => {
          const submitted = sources.filter(source => source.role === role)
          const statuses = [...new Set(submitted.map(source => source.status))]
          const status = statuses.includes('parsed') ? 'parsed' : statuses.map(readable).join(', ') || 'Missing'
          return <li key={role}><Layers3 size={16} /><span>{readable(role)}</span><Badge tone={status === 'parsed' ? 'parsed' : 'advisory'}>{readable(status)}</Badge></li>
        })}</ul> : <Empty>No required source types configured.</Empty>}
        {coverage && (coverage.received > 0 || project.manifest?.includes('boq')) && <div className="panel-footer"><strong>BOQ arithmetic</strong><p>{coverage.received} rows received · {coverage.evaluated} checked · {coverage.failed} failed · {coverage.insufficient} awaiting evidence</p>{!coverage.active && <Link to={`${path}/rules`}>Arithmetic rule inactive · Review rules</Link>}</div>}
        {editor(project) && <div className="panel-footer"><Button disabled={action.busy} onClick={() => void action.run(async () => { await request(`${path}/validation-runs`, post({})); await reload() }, 'Validation completed.')}><ScanLine size={16} /> Run validation</Button>{action.notice}</div>}
      </section>
    </div>
    <section className="panel recent"><div className="panel-heading between"><div><h2>Observations to review</h2><p>Current checks with source-backed discrepancies</p></div>
      <Button asChild variant="ghost"><Link to={`${path}/observations`}>View queue <ArrowRight size={15} /></Link></Button></div>
      {!observations.length ? <Empty>No findings from the checks completed in this revision.</Empty> : <div className="table-wrap"><table><thead><tr><th>Finding</th><th>Asset</th><th>Severity</th><th>Review status</th></tr></thead><tbody>{observations.slice(0, 5).map(item => <tr key={item.id}>
        <td><Link to={`${path}/observations?finding=${item.id}`}>{item.check.title}</Link></td><td>{item.check.asset?.split(':').at(-1) || 'Unlinked'}</td><td><Badge tone={item.severity_override || item.check.severity}>{item.severity_override || item.check.severity}</Badge></td><td>{readable(item.state)}</td>
      </tr>)}</tbody></table></div>}
    </section>
  </>
}
