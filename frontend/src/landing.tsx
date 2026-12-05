import { ArrowLeft, ArrowRight } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { MarketingChrome } from './marketing-chrome'
import './landing.css'

export { AboutPage, WorkingPage } from './about-working'

const TOTAL_FRAMES = 121
const STUDIO_BG = '#e8e7de'
const MAX_CONCURRENT_LOADS = 6

const frameSrc = (index: number) => `/frames/frame_${String(index + 1).padStart(4, '0')}.webp`

const PRELOAD_ORDER: number[] = (() => {
  const order: number[] = [0, TOTAL_FRAMES - 1]
  const seen = new Set<number>(order)
  for (const stride of [16, 8, 4, 2, 1]) {
    for (let i = 0; i < TOTAL_FRAMES; i += stride) {
      if (!seen.has(i)) {
        seen.add(i)
        order.push(i)
      }
    }
  }
  return order
})()

interface FeatureItem {
  id: string
  tag: string
  title: string
  description: string
  banner: string
  linkTo: string
  icon: React.ReactNode
}

interface MissionSlide {
  label: string
  copy: string
  metric: string
}

const MISSION_SLIDES: MissionSlide[] = [
  {
    label: 'Our Mission',
    copy: 'Reconstruct every highway DPR as a single verifiable corridor model—so officers inspect exact cell, drawing, and chainage proofs instead of hunting across disconnected PDF volumes.',
    metric: '01 / 04',
  },
  {
    label: 'Zero Silent Drops',
    copy: 'Every uploaded schedule, CAD drawing, workbook, and scanned annexure is inventoried with explicit extraction diagnostics. Missing or unapproved inputs never yield a false pass.',
    metric: '02 / 04',
  },
  {
    label: 'Human-Verified Decisions',
    copy: 'Deterministic comparisons surface variances with traceable calculation steps while leaving every adjudication, severity override, and written justification with the reviewing officer.',
    metric: '03 / 04',
  },
  {
    label: 'Field-to-Office Sync',
    copy: 'Site engineers capture consent-logged, geotagged inspection photos along assigned chainages—even offline—closing the loop from desk appraisal to physical site verification.',
    metric: '04 / 04',
  },
]

const MAIN_FEATURES: FeatureItem[] = [
  {
    id: 'inventory',
    tag: 'Multi-format Intake',
    title: 'Document & Drawing Inventory',
    description:
      'Registers schedules, BOQ workbooks, PDF reports, CAD drawings, and bundled folders in one inventory—flagging unreadable or unsupported files explicitly so nothing is missed.',
    banner: '/banners/engineering-desk.svg',
    linkTo: '/working',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="8" y1="13" x2="16" y2="13" />
        <line x1="8" y1="17" x2="13" y2="17" />
      </svg>
    ),
  },
  {
    id: 'reconcile',
    tag: 'Schedule vs GAD',
    title: 'Cross-Document Reconciliation',
    description:
      'Compares bridge spans, carriageway widths, clearances, and structure counts across schedules, general arrangement drawings, and text reports to catch mismatches early.',
    banner: '/banners/blueprint-site.svg',
    linkTo: '/working',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <rect x="3" y="4" width="7" height="16" rx="1.5" />
        <rect x="14" y="4" width="7" height="16" rx="1.5" />
        <path d="M10 9h4M10 15h4" />
      </svg>
    ),
  },
  {
    id: 'boq',
    tag: 'Cost Integrity',
    title: 'BOQ & Quantity Verification',
    description:
      'Audits line-item arithmetic, unit consistency, subtotals, and schedule-to-BOQ quantities across every package chapter without double-counting.',
    banner: '/banners/drafting-tools.svg',
    linkTo: '/working',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <rect x="3" y="3" width="18" height="18" rx="2" />
        <line x1="3" y1="9" x2="21" y2="9" />
        <line x1="9" y1="21" x2="9" y2="9" />
        <path d="M13 14h4M13 17h3" />
      </svg>
    ),
  },
  {
    id: 'corridor',
    tag: 'Linear Reference',
    title: 'Chainage & Corridor Mapping',
    description:
      'Resolves bridges, culverts, interchanges, and cross-sections onto design and existing chainage systems along a single interactive corridor model.',
    banner: '/banners/civil-dome.svg',
    linkTo: '/projects',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <circle cx="6" cy="18" r="2.5" />
        <circle cx="18" cy="6" r="2.5" />
        <path d="M8.5 18H13a3 3 0 0 0 3-3V8.5" />
        <path d="M6 15.5V9a3 3 0 0 1 3-3h6.5" />
      </svg>
    ),
  },
  {
    id: 'proofs',
    tag: 'Full Traceability',
    title: 'Proof-Carrying Observations',
    description:
      'Every finding displays its exact source page, sheet cell, raw value, normalized dimension, and calculation trace—and abstains cleanly when supporting inputs are absent.',
    banner: '/banners/skyline-airlift.svg',
    linkTo: '/projects',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        <path d="m9 12 2 2 4-4" />
      </svg>
    ),
  },
  {
    id: 'field',
    tag: 'Site Evidence',
    title: 'Geotagged Field Verification',
    description:
      'Connects desktop review queues to on-site inspection photos captured at assigned chainages, recording location accuracy, consent, and offline synchronization.',
    banner: '/banners/crane-mixer.svg',
    linkTo: '/field',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
        <circle cx="12" cy="10" r="3" />
      </svg>
    ),
  },
]

const STAKEHOLDER_ROLES = [
  {
    badge: 'Governance Setup',
    title: 'Project Administrators',
    body: 'Create corridor packages, configure expected document checklists and chainage references, and assign reviewing teams without altering audit logs.',
  },
  {
    badge: 'Submission & Response',
    title: 'DPR Consultants',
    body: 'Upload initial packages and revised drawings, track extraction diagnostics, view assigned observations, and submit clarifications with supporting evidence.',
  },
  {
    badge: 'Appraisal & Standards',
    title: 'Officers & Domain Experts',
    body: 'Inspect source proofs side-by-side, adjudicate discrepancies, approve rule thresholds, assign field checks, and export signed appraisal summaries.',
  },
  {
    badge: 'Site & Compliance',
    title: 'Field Engineers & Auditors',
    body: 'Capture geotagged inspection photos along assigned chainages on mobile, while auditors review immutable event histories and exported fact records.',
  },
]

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value))

export function LandingPage() {
  const trackRef = useRef<HTMLElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const introRef = useRef<HTMLDivElement | null>(null)
  const [missionIndex, setMissionIndex] = useState(0)

  const framesRef = useRef<(HTMLImageElement | null)[]>(Array.from({ length: TOTAL_FRAMES }, () => null))
  const loadedSetRef = useRef<Set<number>>(new Set())
  const currentFrameRef = useRef(0)
  const requestFrameRef = useRef<(index: number) => void>(() => {})
  const targetFrameRef = useRef(0)
  const lastDrawnKeyRef = useRef(-1)
  const lastTimeRef = useRef<number | null>(null)
  const rafIdRef = useRef<number | null>(null)
  const canvasSizeRef = useRef({ width: 0, height: 0, dpr: 1 })

  const findNearestLoaded = useCallback((desired: number): HTMLImageElement | null => {
    const exact = framesRef.current[desired]
    if (exact && loadedSetRef.current.has(desired)) return exact
    for (let offset = 1; offset < TOTAL_FRAMES; offset++) {
      const prev = desired - offset
      if (prev >= 0 && loadedSetRef.current.has(prev) && framesRef.current[prev]) {
        return framesRef.current[prev]
      }
      const next = desired + offset
      if (next < TOTAL_FRAMES && loadedSetRef.current.has(next) && framesRef.current[next]) {
        return framesRef.current[next]
      }
    }
    return null
  }, [])

  const drawFrame = useCallback(
    (frameFloat: number, force = false) => {
      const canvas = canvasRef.current
      if (!canvas) return
      const ctx = canvas.getContext('2d', { alpha: false })
      if (!ctx) return

      const { width, height, dpr } = canvasSizeRef.current
      if (!width || !height) return

      const clamped = clamp(frameFloat, 0, TOTAL_FRAMES - 1)
      const baseIdx = Math.floor(clamped)
      const nextIdx = Math.min(TOTAL_FRAMES - 1, baseIdx + 1)
      const frac = clamped - baseIdx
      const shouldBlend = frac > 0.04 && frac < 0.96 && nextIdx !== baseIdx
      const roundedIdx = clamp(Math.round(clamped), 0, TOTAL_FRAMES - 1)

      const baseImg = loadedSetRef.current.has(baseIdx) ? framesRef.current[baseIdx] : null
      const nextImg = shouldBlend && loadedSetRef.current.has(nextIdx) ? framesRef.current[nextIdx] : null
      const canBlend = Boolean(shouldBlend && baseImg && nextImg)

      const primaryImg = canBlend
        ? baseImg
        : loadedSetRef.current.has(roundedIdx)
          ? framesRef.current[roundedIdx]
          : findNearestLoaded(roundedIdx)

      const drawKey = canBlend
        ? baseIdx * 100 + Math.round(frac * 20)
        : roundedIdx * 100

      if (!force && drawKey === lastDrawnKeyRef.current) return

      ctx.save()
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.fillStyle = STUDIO_BG
      ctx.fillRect(0, 0, width, height)

      if (primaryImg && primaryImg.naturalWidth > 0 && primaryImg.naturalHeight > 0) {
        const iw = primaryImg.naturalWidth
        const ih = primaryImg.naturalHeight
        const viewAspect = width / height
        const imgAspect = iw / ih

        const coverScale = Math.max(width / iw, height / ih)
        const containScale = Math.min(width / iw, height / ih)
        const scale = viewAspect >= 1.25 && viewAspect <= 2.05 ? coverScale : containScale * 0.98

        const dw = iw * scale
        const dh = ih * scale
        const dx = (width - dw) / 2
        const dy = (height - dh) / 2

        ctx.imageSmoothingEnabled = true
        ctx.imageSmoothingQuality = 'high'
        ctx.drawImage(primaryImg, dx, dy, dw, dh)

        if (canBlend && nextImg && nextImg.naturalWidth > 0 && nextImg.naturalHeight > 0) {
          ctx.globalAlpha = frac
          ctx.drawImage(nextImg, dx, dy, dw, dh)
          ctx.globalAlpha = 1
        }

        if (Math.abs(viewAspect - imgAspect) > 0.08) {
          const grad = ctx.createRadialGradient(
            width / 2,
            height / 2,
            Math.min(dw, dh) * 0.34,
            width / 2,
            height / 2,
            Math.max(width, height) * 0.62,
          )
          grad.addColorStop(0, 'rgba(232, 231, 222, 0)')
          grad.addColorStop(1, 'rgba(232, 231, 222, 0.35)')
          ctx.fillStyle = grad
          ctx.fillRect(0, 0, width, height)
        }
      }
      ctx.restore()
      lastDrawnKeyRef.current = drawKey
    },
    [findNearestLoaded],
  )

  const updateIntroOpacity = useCallback((frameFloat: number) => {
    if (!introRef.current) return
    const fade = clamp(1 - (frameFloat - 2) / 10, 0, 1)
    introRef.current.style.opacity = String(fade)
    introRef.current.style.transform = `translate3d(0, ${(1 - fade) * -20}px, 0)`
  }, [])

  const stepAnimation = useCallback(
    (timestamp: number) => {
      const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
      const target = targetFrameRef.current
      const current = currentFrameRef.current
      const diff = target - current

      if (reducedMotion || Math.abs(diff) < 0.015) {
        currentFrameRef.current = target
        lastTimeRef.current = null
        rafIdRef.current = null
      } else {
        const prevTime = lastTimeRef.current ?? timestamp
        const dt = Math.min(Math.max((timestamp - prevTime) / 1000, 0.001), 0.05)
        lastTimeRef.current = timestamp
        const smoothing = 1 - Math.exp(-13 * dt)
        currentFrameRef.current = current + diff * smoothing
        rafIdRef.current = window.requestAnimationFrame(stepAnimation)
      }

      const activeFloat = clamp(currentFrameRef.current, 0, TOTAL_FRAMES - 1)
      const rounded = clamp(Math.round(activeFloat), 0, TOTAL_FRAMES - 1)
      requestFrameRef.current(rounded)
      drawFrame(reducedMotion ? rounded : activeFloat)
      updateIntroOpacity(activeFloat)
    },
    [drawFrame, updateIntroOpacity],
  )

  const kickLoop = useCallback(() => {
    if (rafIdRef.current === null) {
      lastTimeRef.current = null
      rafIdRef.current = window.requestAnimationFrame(stepAnimation)
    }
  }, [stepAnimation])

  useEffect(() => {
    let cancelled = false
    let desired = 0
    let preloadCursor = 0
    const pending = new Set<number>()
    const failed = new Set<number>()
    const loaded = loadedSetRef.current
    const frames = framesRef.current

    const enqueueFrame = (index: number) => {
      if (
        cancelled ||
        index < 0 ||
        index >= TOTAL_FRAMES ||
        pending.has(index) ||
        loaded.has(index) ||
        failed.has(index)
      ) {
        return false
      }
      const image = new Image()
      pending.add(index)
      image.decoding = 'async'
      const commitLoaded = () => {
        if (cancelled) return
        pending.delete(index)
        frames[index] = image
        loaded.add(index)
        if (lastDrawnKeyRef.current < 0 || Math.abs(index - currentFrameRef.current) <= 2) {
          drawFrame(currentFrameRef.current, true)
        }
        pump()
      }
      image.onload = () => {
        if (cancelled) return
        if (typeof image.decode === 'function') {
          image.decode().then(commitLoaded, commitLoaded)
        } else {
          commitLoaded()
        }
      }
      image.onerror = () => {
        pending.delete(index)
        failed.add(index)
        pump()
      }
      image.src = frameSrc(index)
      return true
    }

    const pump = () => {
      if (cancelled) return
      const localWindow: number[] = [desired]
      for (let offset = 1; offset <= 8; offset++) {
        localWindow.push(desired + offset, desired - offset)
      }
      for (const index of localWindow) {
        if (pending.size >= MAX_CONCURRENT_LOADS) return
        enqueueFrame(index)
      }
      while (pending.size < MAX_CONCURRENT_LOADS && preloadCursor < PRELOAD_ORDER.length) {
        const nextIndex = PRELOAD_ORDER[preloadCursor++]
        enqueueFrame(nextIndex)
      }
    }

    requestFrameRef.current = (index) => {
      desired = index
      pump()
    }
    pump()
    return () => {
      cancelled = true
      requestFrameRef.current = () => {}
      frames.fill(null)
      loaded.clear()
    }
  }, [drawFrame])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const syncSize = () => {
      const rect = canvas.getBoundingClientRect()
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      const pw = Math.max(1, Math.round(rect.width * dpr))
      const ph = Math.max(1, Math.round(rect.height * dpr))
      if (canvas.width !== pw || canvas.height !== ph) {
        canvas.width = pw
        canvas.height = ph
      }
      canvasSizeRef.current = { width: rect.width, height: rect.height, dpr }
      drawFrame(clamp(currentFrameRef.current, 0, TOTAL_FRAMES - 1), true)
    }

    syncSize()
    const observer = new ResizeObserver(syncSize)
    observer.observe(canvas)
    window.addEventListener('resize', syncSize)
    return () => {
      observer.disconnect()
      window.removeEventListener('resize', syncSize)
    }
  }, [drawFrame])

  useEffect(() => {
    const onScroll = () => {
      const track = trackRef.current
      if (!track) return
      const rect = track.getBoundingClientRect()
      const scrollable = Math.max(1, track.offsetHeight - window.innerHeight)
      const progress = clamp(-rect.top / scrollable, 0, 1)
      targetFrameRef.current = progress * (TOTAL_FRAMES - 1)
      kickLoop()
    }

    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', onScroll, { passive: true })
    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onScroll)
      if (rafIdRef.current !== null) {
        window.cancelAnimationFrame(rafIdRef.current)
        rafIdRef.current = null
      }
    }
  }, [kickLoop])

  return (
    <MarketingChrome>
      {/* 121-Frame Scroll-Scrubbed Transformation */}
      <section ref={trackRef} className="cinema-track" aria-label="MARG highway corridor animation">
        <div className="cinema-sticky">
          <canvas ref={canvasRef} className="cinema-canvas" aria-hidden="true" />

          <div ref={introRef} className="cinema-intro-note">
            <span>Multi-source Audit &amp; Road Governance</span>
            <h1>Highway DPR verification, from schedule to field.</h1>
            <p>Evidence-linked review for highway corridors, drawings, BOQs, and site inspections.</p>
            <div className="cinema-intro-scroll">Scroll to explore</div>
          </div>
        </div>
      </section>

      {/* Decorative Showcase & Mission Section (Directly Below Frame Transformation) */}
      <section id="showcase" className="landing-section showcase-section">
        <img src="/banners/crane-hook.svg" alt="" className="showcase-crane-hook" aria-hidden="true" />
        <div className="landing-container">
          <motion.div
            className="showcase-header"
            initial={{ opacity: 0, y: 18 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          >
            <div className="showcase-title-block">
              <span className="eyebrow-rule"><i /> Who We Are</span>
              <h2>
                <span className="accent-warm">Crafting Rigorous Clarity</span>
                <br />
                in Every Highway Corridor
              </h2>
              <p>
                Highway DPR submissions blend structural drawings, schedules, BOQs, and site alignments. MARG
                reconciles every claim back to verifiable source evidence before construction begins.
              </p>
            </div>
            <Link to="/about" className="pill-arrow-cta">
              <span className="pill-arrow-label">Learn More</span>
              <span className="pill-arrow-circle" aria-hidden="true"><ArrowRight size={15} /></span>
            </Link>
          </motion.div>

          <div className="showcase-split">
            <motion.div
              className="showcase-visual-card"
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
            >
              <img
                src="/banners/corridor-showcase.svg"
                alt="Highway engineers inspecting bridge viaduct alignment and DPR evidence"
              />
              <div className="showcase-stat-badge">
                <strong>100%</strong>
                <span>Source-Linked<br />Evidence Proofs</span>
              </div>
            </motion.div>

            <motion.div
              className="showcase-mission-card"
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.45, delay: 0.08, ease: [0.22, 1, 0.36, 1] }}
            >
              <AnimatePresence mode="wait">
                <motion.div
                  key={MISSION_SLIDES[missionIndex].label}
                  className="showcase-mission-body"
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6 }}
                  transition={{ duration: 0.22 }}
                >
                  <p>{MISSION_SLIDES[missionIndex].copy}</p>
                </motion.div>
              </AnimatePresence>

              <div className="showcase-mission-foot">
                <div className="showcase-mission-label">
                  <span>{MISSION_SLIDES[missionIndex].label}</span>
                  <small>{MISSION_SLIDES[missionIndex].metric}</small>
                </div>
                <div className="showcase-mission-nav">
                  <button
                    type="button"
                    aria-label="Previous mission highlight"
                    onClick={() => setMissionIndex((idx) => (idx - 1 + MISSION_SLIDES.length) % MISSION_SLIDES.length)}
                  >
                    <ArrowLeft size={15} />
                  </button>
                  <button
                    type="button"
                    className="is-primary"
                    aria-label="Next mission highlight"
                    onClick={() => setMissionIndex((idx) => (idx + 1) % MISSION_SLIDES.length)}
                  >
                    <ArrowRight size={15} />
                  </button>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
        <div className="showcase-ruler" aria-hidden="true" />
      </section>

      {/* Chamfered Illustrative Capabilities Section */}
      <section id="features" className="landing-section services-showcase-section">
        <div className="landing-container">
          <motion.div
            className="section-heading is-centered"
            initial={{ opacity: 0, y: 18 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          >
            <span className="eyebrow-rule is-centered"><i /> Core Capabilities</span>
            <h2>
              Capabilities That Fit
              <br />
              <span className="accent-warm">Every Highway Package</span>
            </h2>
            <p>
              From multi-format document intake to on-site photo verification, every capability connects back to
              verifiable corridor records.
            </p>
          </motion.div>

          <div className="services-grid">
            {MAIN_FEATURES.map((item, idx) => (
              <motion.article
                key={item.id}
                className={`service-card ${idx === 0 ? 'is-featured' : ''}`}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.15 }}
                transition={{ duration: 0.38, delay: idx * 0.05, ease: [0.22, 1, 0.36, 1] }}
              >
                <div className="service-card-shell">
                  <div className="service-card-media">
                    <img src={item.banner} alt="" loading="lazy" />
                    <span className="service-card-scrim" aria-hidden="true" />
                    <span className="service-card-tag">{item.tag}</span>
                  </div>
                  <div className="service-card-medallion" aria-hidden="true">
                    {item.icon}
                  </div>
                  <div className="service-card-body">
                    <h3>{item.title}</h3>
                    <p>{item.description}</p>
                    <Link to={item.linkTo} className="service-card-link">
                      Learn more <ArrowRight size={14} aria-hidden="true" />
                    </Link>
                  </div>
                </div>
              </motion.article>
            ))}
          </div>

          <div className="services-cta-center">
            <Link to="/projects" className="pill-arrow-cta">
              <span className="pill-arrow-label">Explore All Modules</span>
              <span className="pill-arrow-circle" aria-hidden="true"><ArrowRight size={15} /></span>
            </Link>
          </div>
        </div>
      </section>

      {/* Governance Roles & Console Entry Section */}
      <section id="governance" className="landing-section roles-section">
        <div className="landing-container">
          <motion.div
            className="section-heading"
            initial={{ opacity: 0, y: 18 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.45 }}
          >
            <span className="eyebrow-rule"><i /> Governance &amp; Roles</span>
            <h2>
              Structured for <span className="accent-warm">Every Stakeholder</span> in the Appraisal Chain.
            </h2>
            <p>
              Clear operational boundaries keep submissions, technical adjudications, field inspections, and audit
              records accountable across every corridor package.
            </p>
          </motion.div>

          <div className="roles-grid">
            {STAKEHOLDER_ROLES.map((role, idx) => (
              <motion.article
                key={role.title}
                className="role-card"
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.2 }}
                transition={{ duration: 0.4, delay: idx * 0.05 }}
              >
                <div className="role-card-head">
                  <span className="role-card-num">0{idx + 1}</span>
                  <small>{role.badge}</small>
                </div>
                <h3>{role.title}</h3>
                <p>{role.body}</p>
              </motion.article>
            ))}
          </div>

          <div className="console-cta-band">
            <div>
              <h3>Open the MARG workspace console</h3>
              <p>Open the Western Bypass Corridor workspace or explore About and Working.</p>
            </div>
            <div className="console-cta-actions">
              <Link to="/projects" className="btn-console-solid">
                Go to console
                <ArrowRight size={15} aria-hidden="true" />
              </Link>
              <Link to="/working" className="btn-field-ghost">
                How MARG works
              </Link>
            </div>
          </div>
        </div>
      </section>
    </MarketingChrome>
  )
}
