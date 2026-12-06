import { Activity, ArrowUpRight, BarChart3, BookOpen, Box, Camera, ChevronDown, CircleAlert, Database, FileStack, GitCompareArrows, ImagePlus, LayoutDashboard, LogOut, Map, Menu, Route, ScrollText, Search, Settings2, ShieldCheck, Sparkles, X } from 'lucide-react'
import { MotionConfig } from 'motion/react'
import { FormEvent, useCallback, useEffect, useState } from 'react'
import { Link, Navigate, NavLink, Route as RouterRoute, Routes, useNavigate, useParams } from 'react-router-dom'
import type { Session } from '@supabase/supabase-js'
import { BANNER_PRESETS, bannerSurface, ProjectBannerArt } from './components/project-banner'
import { Button } from './components/ui/button'
import { ApiError, post, request, supabase } from './lib/api'
import { cachedTasks, clearOffline, queued } from './lib/offline'
import type { Project, ProjectCard } from './types'
import Crossings from './crossings'
import { Overview } from './overview'
import { Documents, Evidence, Facts, Observations } from './review'
import { Admin, Corridor, Cost, Geometry, Model3D, Reports, Revisions, Rules } from './modules'
import { FieldWorkspace } from './field'
import { AboutPage, LandingPage, WorkingPage } from './landing'

const navigation = [
  { title: 'Workspace', items: [['overview', 'Overview', LayoutDashboard], ['documents', 'Documents', FileStack], ['corridor', 'Corridor', Map], ['model', '3D Corridor', Box], ['crossings', 'Crossing appraisal', GitCompareArrows], ['data', 'Data explorer', Database], ['geometry', 'Geometry', Route], ['cost', 'Cost & BOQ', BarChart3]] },
  { title: 'Governance', items: [['observations', 'Observations', CircleAlert], ['evidence', 'Evidence', ShieldCheck], ['rules', 'Standards & rules', BookOpen], ['revisions', 'Revisions', GitCompareArrows], ['reports', 'Reports', ScrollText], ['admin', 'Administration', Settings2]] },
  { title: 'Field operations', items: [['field', 'Field evidence', Camera]] },
] as const

export interface WorkspaceProps {
  project: Project
  path: string
  reload: () => Promise<void>
  reduced: boolean
  user: string
}

export const readable = (value: string) => value.replaceAll('_', ' ').replace(/^./, s => s.toUpperCase())
export const date = (value: string) => new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
export const editor = (project: Project) => ['owner', 'officer'].includes(project.role)

export function Badge({ children, tone = '' }: { children: React.ReactNode; tone?: string }) {
  return <span className={`badge ${tone.toLowerCase().replaceAll(' ', '-')}`}><i />{children}</span>
}

export function Page({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: React.ReactNode }) {
  return <div className="page-heading"><div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>{actions && <div className="page-actions">{actions}</div>}</div>
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <div className="empty">{children}</div>
}

export function useAction() {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const run = async (work: () => Promise<unknown>, success = '') => {
    setError(''); setMessage(''); setBusy(true)
    try { await work(); setMessage(success); return true }
    catch (error) { setError(error instanceof Error ? error.message : String(error)); return false }
    finally { setBusy(false) }
  }
  return { busy, run, notice: <>{error && <p role="alert" className="notice error">{error}</p>}{message && <p role="status" className="notice success">{message}</p>}</> }
}

function Brand() {
  return <Link to="/" className="brand"><img src="/marg.svg" alt="" width="38" height="38" /><span>MARG<small>HIGHWAY GOVERNANCE</small></span></Link>
}

function Login() {
  const action = useAction()
  function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    void action.run(async () => {
      const response = await supabase?.auth.signInWithPassword({ email: String(form.get('email')), password: String(form.get('password')) })
      if (response?.error) throw response.error
    })
  }
  function demoSignIn() {
    void action.run(async () => {
      const tokens = await request<{ access_token: string; refresh_token: string }>('/auth/demo-session', post({}))
      const response = await supabase?.auth.setSession(tokens)
      if (response?.error) throw response.error
    })
  }
  return <main className="login"><Brand /><form className="panel login-card" onSubmit={signIn}><Page title="Sign in to MARG" subtitle="Access your assigned highway evidence workspaces." />
    <label>Email<input name="email" type="email" autoComplete="username" required /></label>
    <label>Password<input name="password" type="password" autoComplete="current-password" required /></label>
    {action.notice}<Button variant="primary" disabled={action.busy}>Sign in</Button>
    <div className="login-divider"><span>or for presentation</span></div>
    <Button type="button" variant="outline" disabled={action.busy} onClick={demoSignIn}>Continue as Demo Officer (Synthetic Data)</Button>
    <small className="muted">Opens an isolated synthetic Western Bypass Corridor workspace.</small>
  </form></main>
}

function ProjectList({ cards, refresh, field }: { cards: ProjectCard[]; refresh: () => Promise<void>; field: boolean }) {
  const [creating, setCreating] = useState(false)
  const [manifest, setManifest] = useState(['schedule', 'drawing', 'boq'])
  const [bannerChoice, setBannerChoice] = useState('auto')
  const [bannerFile, setBannerFile] = useState<File | null>(null)
  const [bannerPreview, setBannerPreview] = useState('')
  const navigate = useNavigate()
  const action = useAction()
  useEffect(() => {
    if (!bannerFile) { setBannerPreview(''); return }
    const url = URL.createObjectURL(bannerFile)
    setBannerPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [bannerFile])
  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    void action.run(async () => {
      if (bannerFile) {
        if (bannerFile.size > 5 * 1024 * 1024) throw new Error('Banner image exceeds 5 MiB.')
        if (!/\.(svg|png|jpe?g)$/i.test(bannerFile.name) && !['image/svg+xml', 'image/png', 'image/jpeg'].includes(bannerFile.type)) {
          throw new Error('Use an SVG, PNG, or JPEG banner image.')
        }
      }
      const payload = {
        ...values,
        manifest,
        ...(bannerChoice !== 'auto' && !bannerFile ? { banner: bannerChoice } : {}),
      }
      const project = await request<ProjectCard>('/projects', post(payload))
      if (bannerFile) {
        const body = new FormData()
        body.set('file', bannerFile)
        await request(`/projects/${project.id}/banner`, { method: 'POST', body })
      }
      setBannerFile(null)
      setBannerChoice('auto')
      await refresh()
      navigate(`/projects/${project.id}/overview`)
    })
  }
  return <main className="portfolio"><Brand /><Page title={field ? 'Field workspaces' : 'Project portfolio'} subtitle={field ? 'Open a project to access your inspection assignments.' : 'Choose a corridor or register a new submission package.'}
    actions={<>{field ? <Button asChild><Link to="/projects">Console</Link></Button> : <><Button asChild><Link to="/field"><Camera size={16} /> Field workspaces</Link></Button><Button variant="primary" onClick={() => setCreating(!creating)}>{creating ? 'Cancel' : 'New project'}</Button></>}</>} />
    {creating && <form className="panel form-grid" onSubmit={create}><label>Project name<input name="name" minLength={3} required /></label><label>Highway<input name="highway" /></label><label>Package<input name="package" /></label><fieldset className="span-all"><legend>Required sources</legend>{['schedule', 'drawing', 'report', 'boq', 'alignment'].map(role => <label className="inline-label" key={role}><input type="checkbox" checked={manifest.includes(role)} onChange={event => setManifest(values => event.target.checked ? [...values, role] : values.filter(value => value !== role))} />{readable(role)}</label>)}</fieldset>
      <fieldset className="span-all"><legend>Decorative project banner</legend>
        <div className="banner-picker">
          <button type="button" className={`banner-option ${bannerChoice === 'auto' && !bannerFile ? 'is-selected' : ''}`} onClick={() => { setBannerChoice('auto'); setBannerFile(null) }}>
            <div className="banner-option-auto"><Sparkles size={20} /><span>Auto-assign</span></div>
            <small>Unique SVG per project</small>
          </button>
          {BANNER_PRESETS.map(preset => <button type="button" key={preset.path} className={`banner-option ${bannerChoice === preset.path && !bannerFile ? 'is-selected' : ''}`} onClick={() => { setBannerChoice(preset.path); setBannerFile(null) }}>
            <div className="banner-option-thumb" style={{ background: preset.surface }}><img src={preset.path} alt={preset.label} /></div>
            <small>{preset.label}</small>
          </button>)}
          <label className={`banner-option banner-upload ${bannerFile ? 'is-selected' : ''}`}>
            <input type="file" accept=".svg,.png,.jpg,.jpeg,image/svg+xml,image/png,image/jpeg" onChange={event => { const picked = event.target.files?.[0] || null; setBannerFile(picked); if (picked) setBannerChoice('custom') }} />
            {bannerPreview ? <div className="banner-option-thumb"><img src={bannerPreview} alt="Custom banner preview" /></div> : <div className="banner-option-auto"><ImagePlus size={20} /><span>Upload custom</span></div>}
            <small>{bannerFile ? bannerFile.name : 'SVG, PNG or JPEG'}</small>
          </label>
        </div>
      </fieldset>
      {action.notice}<div><Button variant="primary" disabled={action.busy}>Create project</Button></div></form>}
    <div className="portfolio-grid">{cards.map(card => <Link className="panel project-card" key={card.id} to={`/projects/${card.id}/${field || card.role === 'field' ? 'field' : 'overview'}`}>
      <div className="project-card-banner" style={{ background: bannerSurface(card.id, card.banner) }}>
        <ProjectBannerArt projectId={card.id} banner={card.banner} alt="" className="project-card-art" />
        <div className="project-card-badges">
          <span className="banner-chip"><Route size={12} /> {card.highway || 'Corridor'}</span>
          {field || card.role === 'field' ? <Badge tone="parsed">Field mode</Badge> : <span className="banner-chip">Rev {String(card.revision).padStart(2, '0')}</span>}
        </div>
      </div>
      <div className="project-card-body">
        <h2>{card.name}</h2>
        <p>{[card.highway, card.package, `Revision ${card.revision}`].filter(Boolean).join(' · ')}</p>
        <span>Open {field || card.role === 'field' ? 'field workspace' : 'workspace'} <ArrowUpRight size={15} /></span>
      </div>
    </Link>)}</div>
    {!cards.length && <Empty>No projects are available for this account.</Empty>}
  </main>
}

type ShellProps = { cards: ProjectCard[]; user: string; signOut?: () => Promise<void>; onUnauthorized: () => void }

function Shell(props: ShellProps) {
  const { id, view = 'overview' } = useParams()
  const summary = view === 'overview' || view === 'observations'
  return <ProjectShell key={`${id}:${summary}`} {...props} summary={summary} />
}

function ProjectShell({ cards, user, signOut, onUnauthorized, summary }: ShellProps & { summary: boolean }) {
  const { id, view = 'overview' } = useParams()
  const [project, setProject] = useState<Project | null>(null)
  const [error, setError] = useState('')
  const [menu, setMenu] = useState(false)
  const [search, setSearch] = useState('')
  const [reduced, setReduced] = useState(localStorage.getItem('marg-motion') === 'off')
  const navigate = useNavigate()
  const path = `/projects/${id}`
  const reload = useCallback(async () => {
    try {
      const result = await request<Project>(`/projects/${id}${summary ? '?summary=true' : ''}`)
      setProject(result); setError('')
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) { onUnauthorized(); return }
      if (cause instanceof ApiError) { setProject(null); setError(cause.message); return }
      const offline = (await cachedTasks(user).catch(() => [])).find(item => item.project.id === id)
      if (offline) { setProject({ ...offline.project, tasks: offline.tasks, photos: [] }); setError('Offline. Showing the last saved task list.'); return }
      setError(cause instanceof Error ? cause.message : String(cause))
    }
  }, [id, user, onUnauthorized, summary])
  useEffect(() => { void reload() }, [reload])
  useEffect(() => {
    const interval = window.setInterval(() => { if (navigator.onLine && !document.hidden) void reload() }, 30000)
    const channel = supabase?.channel(`marg:${id}`).on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'marg_events', filter: `project_id=eq.${id}` }, () => { void reload() }).subscribe()
    window.addEventListener('online', reload)
    return () => { window.clearInterval(interval); window.removeEventListener('online', reload); if (channel) void supabase?.removeChannel(channel) }
  }, [id, reload])
  const fallbackProject = id === '00000000-0000-4000-8000-000000000001' && cards.length ? (cards.find(card => card.demo) || cards[0]) : undefined
  if (error && fallbackProject) return <Navigate to={`/projects/${fallbackProject.id}/${fallbackProject.role === 'field' ? 'field' : view}`} replace />
  if (!project || project.id !== id) return <div className="loading"><Brand />{error ? <><Empty>{error}</Empty><div className="page-actions"><Button onClick={() => void reload()}>Retry</Button><Button asChild><Link to={view === 'field' ? '/field' : '/projects'}>All workspaces</Link></Button></div></> : <Empty>Loading workspace…</Empty>}</div>
  const fieldOnly = project.role === 'field'
  if (fieldOnly && view !== 'field') return <Navigate to={`${path}/field`} replace />
  const props: WorkspaceProps = { project, path, reload, reduced, user }
  const views = { overview: Overview, crossings: Crossings, documents: Documents, corridor: Corridor, model: Model3D, data: Facts, geometry: Geometry, cost: Cost,
    observations: Observations, evidence: Evidence, rules: Rules, revisions: Revisions, field: FieldWorkspace, reports: Reports, admin: Admin }
  const View = views[view as keyof typeof views]
  const submitSearch = (event: FormEvent) => { event.preventDefault(); navigate(`${path}/data?q=${encodeURIComponent(search)}`) }
  return <MotionConfig reducedMotion={reduced ? 'always' : 'user'}><div className={reduced ? 'app reduce-motion' : 'app'}>
    <a className="skip" href="#main">Skip to workspace</a>
    {menu && <button className="scrim" onClick={() => setMenu(false)} aria-label="Close navigation" />}
    <aside className={`sidebar ${menu ? 'open' : ''}`} aria-label="Workspace navigation">
      <Brand /><Link className="back-projects" to={fieldOnly ? '/field' : '/projects'}>All projects <ArrowUpRight size={14} /></Link>
      {navigation.filter(group => !fieldOnly || group.title === 'Field operations').map(group => <nav key={group.title} aria-label={group.title}><p>{group.title}</p>
        {group.items.filter(([key]) => key !== 'admin' || ['owner', 'officer', 'auditor'].includes(project.role)).map(([key, title, Icon]) => <NavLink key={key} to={`${path}/${key}`} onClick={() => setMenu(false)}><Icon size={17} />{title}</NavLink>)}</nav>)}
      <div className="sidebar-foot"><Activity size={16} /><div>MARG Governance<small>Highway corridor workspace</small></div></div>
    </aside>
    <div className="workspace"><header className="topbar">
      <Button variant="ghost" className="menu-button" aria-label={menu ? 'Close navigation' : 'Open navigation'} onClick={() => setMenu(!menu)}>{menu ? <X size={20} /> : <Menu size={20} />}</Button>
      <div className="project-picker"><Route size={20} /><select aria-label="Current project" value={id} onChange={event => navigate(`/projects/${event.target.value}/${view}`)}>
        {(cards.length ? cards : [project]).map(card => <option key={card.id} value={card.id}>{card.name}</option>)}</select><ChevronDown size={13} /></div>
      {!fieldOnly && <form className="global-search" onSubmit={submitSearch}><Search size={16} /><input aria-label="Search project data" placeholder="Search project data" value={search} onChange={event => setSearch(event.target.value)} /></form>}
      <Button variant="ghost" aria-pressed={reduced} onClick={() => { localStorage.setItem('marg-motion', reduced ? 'on' : 'off'); setReduced(!reduced) }} className="motion-control">{reduced ? 'Motion off' : 'Motion auto'}</Button>
      {signOut && <Button variant="ghost" aria-label="Sign out" onClick={() => void signOut()}><LogOut size={16} /></Button>}
    </header><main className="workspace-content" id="main">
      <div className="breadcrumb"><Link to="/projects">Projects</Link><span>/</span>{project.package || project.name}<span>/</span><strong>{navigation.flatMap(group => [...group.items]).find(([key]) => key === view)?.[1] || 'Workspace'}</strong></div>
      {error && <p className="notice" role="status">{error}</p>}
      {View ? <View key={project.id} {...props} /> : <Empty>This workspace page does not exist.</Empty>}
    </main></div>
  </div></MotionConfig>
}

function ConsoleRoutes() {
  const [session, setSession] = useState<Session | null>(null)
  const [ready, setReady] = useState(!supabase)
  const [needsLogin, setNeedsLogin] = useState(false)
  const [cards, setCards] = useState<ProjectCard[]>([])
  const [error, setError] = useState('')
  const [loaded, setLoaded] = useState(false)
  const user = session?.user.id || 'local-reviewer'
  useEffect(() => {
    if (!supabase) return
    const { data } = supabase.auth.onAuthStateChange((event, current) => {
      setSession(current); setReady(true)
      if (current) setNeedsLogin(false)
      if (event === 'SIGNED_OUT') { setCards([]); setLoaded(false); void clearOffline().catch(() => {}) }
    })
    return () => data.subscription.unsubscribe()
  }, [])
  const refresh = useCallback(async () => {
    try { setCards(await request<ProjectCard[]>('/projects')); setNeedsLogin(false); setError('') }
    catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        if (supabase && session) await supabase.auth.signOut().catch(() => {})
        setNeedsLogin(true)
        setError('')
        return
      }
      if (!(cause instanceof ApiError)) {
        const cached = await cachedTasks(user).catch(() => [])
        if (cached.length) { setCards(cached.map(item => item.project)); setError(''); return }
      }
      setError(cause instanceof Error ? cause.message : String(cause))
    } finally { setLoaded(true) }
  }, [user, session])
  useEffect(() => { if (ready) void refresh() }, [ready, session?.user.id, refresh])
  if (!ready) return <Empty>Loading session…</Empty>
  if (needsLogin && !session) return <Login />
  const auth = supabase?.auth
  const signOut = auth && session ? async () => {
    const pending = await queued(user).catch(() => [])
    if (pending.length && !window.confirm('Signing out removes queued photos stored on this device. Sign out?')) return
    await clearOffline().catch(() => {})
    await auth.signOut()
  } : undefined
  const onUnauthorized = useCallback(() => {
    if (supabase && session) void supabase.auth.signOut().catch(() => {})
    setSession(null)
    setNeedsLogin(true)
    setError('')
  }, [session])
  const list = (field: boolean) => error ? <div className="loading"><Brand /><Empty>{error}</Empty><div className="page-actions"><Button variant="primary" onClick={() => void refresh()}>Retry</Button>{signOut && <Button onClick={() => void signOut()}>Sign out</Button>}<Button asChild><Link to="/">Back to home</Link></Button></div></div>
    : !loaded ? <div className="loading"><Brand /><Empty>Loading projects…</Empty></div> : <ProjectList cards={cards} refresh={refresh} field={field} />
  return <Routes>
    <RouterRoute path="/projects" element={list(false)} />
    <RouterRoute path="/field" element={list(true)} />
    <RouterRoute path="/projects/:id/:view?" element={<Shell cards={cards} user={user} signOut={signOut} onUnauthorized={onUnauthorized} />} />
    <RouterRoute path="*" element={<Navigate to="/projects" replace />} />
  </Routes>
}

export function App() {
  return <Routes>
    <RouterRoute path="/" element={<LandingPage />} />
    <RouterRoute path="/about" element={<AboutPage />} />
    <RouterRoute path="/working" element={<WorkingPage />} />
    <RouterRoute path="/*" element={<ConsoleRoutes />} />
  </Routes>
}
