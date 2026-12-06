import { CheckCircle2, Clock, FileSpreadsheet, FileText, MapPinned, ScanLine } from 'lucide-react'
import { motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'

const MAX_PARSE_SECONDS = 14 * 60 + 32

export interface DprParseState {
  active: boolean
  percent: number
  phase: string
  detail: string
  files: string[]
  completed: boolean
  startedAt?: number
}

const PHASES = [
  { label: 'Package upload', threshold: 10 },
  { label: 'Page & table reading', threshold: 38 },
  { label: 'Chainage & asset linking', threshold: 65 },
  { label: 'Proof & check validation', threshold: 88 },
]

function formatCountdown(totalSeconds: number): string {
  const clamped = Math.max(0, Math.floor(totalSeconds))
  const mins = String(Math.floor(clamped / 60)).padStart(2, '0')
  const secs = String(clamped % 60).padStart(2, '0')
  return `${mins}:${secs}`
}

export function DprParsingLoader({ state }: { state: DprParseState }) {
  const pct = Math.max(0, Math.min(100, Math.round(state.percent)))
  const currentFile = state.files[0] || 'DPR Submission Package'
  const extraCount = Math.max(0, state.files.length - 1)
  const fallbackStartRef = useRef<number>(state.startedAt ?? Date.now())
  if (state.startedAt && fallbackStartRef.current !== state.startedAt) {
    fallbackStartRef.current = state.startedAt
  }
  const [remainingSeconds, setRemainingSeconds] = useState<number>(() => {
    const startMs = state.startedAt ?? fallbackStartRef.current
    const elapsed = Math.floor((Date.now() - startMs) / 1000)
    return Math.max(0, MAX_PARSE_SECONDS - elapsed)
  })

  useEffect(() => {
    if (!state.active || state.completed) return
    const startMs = state.startedAt ?? fallbackStartRef.current
    const tick = () => {
      const elapsed = Math.floor((Date.now() - startMs) / 1000)
      setRemainingSeconds(Math.max(0, MAX_PARSE_SECONDS - elapsed))
    }
    tick()
    const timer = window.setInterval(tick, 250)
    return () => window.clearInterval(timer)
  }, [state.active, state.completed, state.startedAt])

  return (
    <motion.section
      className={`panel dpr-parser-card ${state.completed ? 'is-complete' : ''}`}
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.25 }}
      aria-live="polite"
      aria-label="DPR document parsing progress"
    >
      <div className="dpr-parser-grid">
        {/* Left/Center Decorative Illustrative Page-Parsing Stage */}
        <div className="dpr-parser-stage">
          <svg
            viewBox="0 0 540 210"
            className="dpr-parser-svg"
            role="img"
            aria-label="Animated DPR pages entering scanner and converting into verified corridor records"
          >
            <defs>
              <linearGradient id="dpr-bg" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#eef7fa" />
                <stop offset="100%" stopColor="#f8fbfd" />
              </linearGradient>
              <linearGradient id="dpr-beam" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#087e83" stopOpacity="0" />
                <stop offset="50%" stopColor="#17b5bc" stopOpacity="0.42" />
                <stop offset="100%" stopColor="#087e83" stopOpacity="0" />
              </linearGradient>
              <linearGradient id="dpr-bar" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#087e83" />
                <stop offset="100%" stopColor="#e46d22" />
              </linearGradient>
            </defs>

            <rect width="540" height="210" rx="14" fill="url(#dpr-bg)" />

            {/* Subtle Blueprint Grid */}
            <g stroke="#d7e7f0" strokeWidth="1">
              <path d="M 0 42 H 540 M 0 84 H 540 M 0 126 H 540 M 0 168 H 540" />
              <path d="M 90 0 V 210 M 180 0 V 210 M 270 0 V 210 M 360 0 V 210 M 450 0 V 210" />
            </g>

            {/* Incoming Page Stack (Far Left) */}
            <g className={state.completed ? '' : 'dpr-page-back'}>
              <rect x="28" y="42" width="96" height="124" rx="8" fill="#ffffff" stroke="#b8cede" strokeWidth="1.4" />
              <rect x="40" y="56" width="54" height="6" rx="3" fill="#c7d8e6" />
              <rect x="40" y="70" width="72" height="4" rx="2" fill="#dce7f0" />
              <rect x="40" y="80" width="64" height="4" rx="2" fill="#dce7f0" />
              <rect x="40" y="96" width="72" height="36" rx="4" fill="#edf4f9" />
            </g>

            {/* Mid-flight Gliding DPR Page */}
            <g className={state.completed ? '' : 'dpr-page-glide'}>
              <rect x="74" y="34" width="106" height="136" rx="9" fill="#ffffff" stroke="#85b4c9" strokeWidth="1.6" />
              <rect x="86" y="46" width="44" height="7" rx="3.5" fill="#087e83" opacity="0.28" />
              <rect x="86" y="61" width="82" height="5" rx="2.5" fill="#cbdbe7" />
              <rect x="86" y="72" width="72" height="5" rx="2.5" fill="#dce7f0" />
              {/* Miniature Bridge Elevation Drawing on Page */}
              <rect x="86" y="86" width="82" height="42" rx="5" fill="#f3f9fc" stroke="#b9d6e4" strokeWidth="1" />
              <path d="M 94 118 Q 112 96 127 118 Q 142 96 160 118" fill="none" stroke="#e46d22" strokeWidth="1.8" />
              <line x1="92" y1="120" x2="162" y2="120" stroke="#10263f" strokeWidth="1.4" />
              <rect x="86" y="136" width="38" height="6" rx="3" fill="#cbdbe7" />
              <rect x="130" y="136" width="38" height="6" rx="3" fill="#f2b88f" />
            </g>

            {/* Active Scanner Frame & Parsing Page (Center) */}
            <g transform="translate(198, 22)">
              {/* Corner Scanner Brackets */}
              <path d="M -8 14 V -6 H 12 M 120 -6 H 140 V 14 M -8 150 V 170 H 12 M 120 170 H 140 V 150"
                fill="none" stroke={state.completed ? '#14664f' : '#087e83'} strokeWidth="2.4" strokeLinecap="round" />

              {/* Active Page Sheet */}
              <rect width="132" height="164" rx="10" fill="#ffffff" stroke="#10263f" strokeWidth="1.8" />
              <rect x="12" y="14" width="66" height="8" rx="4" fill="#10263f" />
              <rect x="86" y="14" width="34" height="8" rx="4" fill="#e46d22" opacity="0.9" />

              {/* Parsed Schedule & BOQ Rows */}
              <g className={state.completed ? '' : 'dpr-rows-pulse'}>
                <rect x="12" y="32" width="108" height="18" rx="4" fill="#edf7f7" stroke="#b9dfe0" strokeWidth="1" />
                <rect x="18" y="38" width="42" height="5" rx="2.5" fill="#087e83" />
                <rect x="74" y="38" width="36" height="5" rx="2.5" fill="#10263f" opacity="0.45" />

                <rect x="12" y="56" width="108" height="18" rx="4" fill="#fff6ef" stroke="#f5cfb0" strokeWidth="1" />
                <rect x="18" y="62" width="52" height="5" rx="2.5" fill="#e46d22" />
                <rect x="80" y="62" width="30" height="5" rx="2.5" fill="#10263f" opacity="0.45" />

                <rect x="12" y="80" width="108" height="18" rx="4" fill="#edf7f7" stroke="#b9dfe0" strokeWidth="1" />
                <rect x="18" y="86" width="46" height="5" rx="2.5" fill="#087e83" />
                <rect x="76" y="86" width="34" height="5" rx="2.5" fill="#10263f" opacity="0.45" />
              </g>

              {/* CAD Dimension Callout Box */}
              <rect x="12" y="106" width="108" height="44" rx="6" fill="#f5f9fc" stroke="#cbdbe7" strokeWidth="1" />
              <line x1="22" y1="126" x2="110" y2="126" stroke="#087e83" strokeWidth="1.6" strokeDasharray="3 2" />
              <circle cx="22" cy="126" r="3" fill="#e46d22" />
              <circle cx="110" cy="126" r="3" fill="#e46d22" />
              <text x="66" y="142" textAnchor="middle" fontFamily="system-ui,sans-serif" fontSize="8.5" fontWeight="750" fill="#10263f">
                CH. 12+400 · SPAN 30M
              </text>

              {/* Animated Optical Scan Beam */}
              {!state.completed && (
                <g className="dpr-scan-beam">
                  <rect x="-4" y="0" width="140" height="24" fill="url(#dpr-beam)" />
                  <line x1="-6" y1="12" x2="138" y2="12" stroke="#0cb0b8" strokeWidth="2.2" />
                </g>
              )}
            </g>

            {/* Animated Extraction Stream Arrows */}
            <g className={state.completed ? '' : 'dpr-stream-lines'} stroke="#087e83" strokeWidth="1.8" strokeDasharray="5 5" fill="none">
              <path d="M 338 64 C 362 64, 366 56, 390 56" />
              <path d="M 338 104 C 364 104, 366 104, 390 104" stroke="#e46d22" />
              <path d="M 338 144 C 362 144, 366 152, 390 152" />
            </g>

            {/* Extracted Evidence Chips (Right Column) */}
            <g transform="translate(394, 34)" className={state.completed ? '' : 'dpr-chips-float'}>
              <g transform="translate(0, 0)">
                <rect width="122" height="36" rx="8" fill="#ffffff" stroke="#087e83" strokeWidth="1.4" />
                <circle cx="16" cy="18" r="7" fill="#e1f5ee" />
                <path d="M 13 18 l 2.2 2.2 l 4 -4.2" fill="none" stroke="#14664f" strokeWidth="1.6" strokeLinecap="round" />
                <text x="30" y="16" fontFamily="system-ui,sans-serif" fontSize="9.5" fontWeight="750" fill="#10263f">Schedule Rows</text>
                <text x="30" y="27" fontFamily="system-ui,sans-serif" fontSize="8" fill="#50667b">Cell locators indexed</text>
              </g>

              <g transform="translate(0, 48)">
                <rect width="122" height="36" rx="8" fill="#ffffff" stroke="#e46d22" strokeWidth="1.4" />
                <circle cx="16" cy="18" r="7" fill="#fff0dc" />
                <circle cx="16" cy="18" r="3" fill="#e46d22" />
                <text x="30" y="16" fontFamily="system-ui,sans-serif" fontSize="9.5" fontWeight="750" fill="#10263f">GAD &amp; Spans</text>
                <text x="30" y="27" fontFamily="system-ui,sans-serif" fontSize="8" fill="#50667b">Dimensions normalized</text>
              </g>

              <g transform="translate(0, 96)">
                <rect width="122" height="36" rx="8" fill="#10263f" />
                <circle cx="16" cy="18" r="7" fill="#087e83" />
                <path d="M 13 18 l 2.2 2.2 l 4 -4.2" fill="none" stroke="#ffffff" strokeWidth="1.6" strokeLinecap="round" />
                <text x="30" y="16" fontFamily="system-ui,sans-serif" fontSize="9.5" fontWeight="750" fill="#ffffff">Proof Checks</text>
                <text x="30" y="27" fontFamily="system-ui,sans-serif" fontSize="8" fill="#9fc4d4">{pct}% work complete</text>
              </g>
            </g>
          </svg>
        </div>

        {/* Right Column: Live Percentage, Active File & Stage Breakdown */}
        <div className="dpr-parser-status">
          <div className="dpr-parser-head">
            <div className="dpr-parser-badge">
              {state.completed ? <CheckCircle2 size={15} /> : <ScanLine size={15} className="dpr-spin-icon" />}
              <span>{state.completed ? 'DPR Parsing Complete' : 'Parsing DPR Package'}</span>
            </div>
            <strong className="dpr-parser-pct">{pct}%</strong>
          </div>

          <h3>{state.phase}</h3>
          <p className="dpr-parser-detail">{state.detail}</p>

          <div className="dpr-progress-track" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
            <div className="dpr-progress-fill" style={{ width: `${pct}%` }} />
          </div>

          <div className="dpr-timer-row" aria-label="Estimated maximum parsing time remaining">
            <span className="dpr-timer-label">
              <Clock size={14} />
              <span>Estimated max time to complete</span>
            </span>
            <span className="dpr-timer-value">
              <strong>{state.completed ? '00:00' : formatCountdown(remainingSeconds)}</strong>
              <small>{state.completed ? 'Complete' : '14.32 min max'}</small>
            </span>
          </div>

          <div className="dpr-file-pill">
            <FileText size={14} />
            <span>{currentFile}</span>
            {extraCount > 0 && <small>+{extraCount} more</small>}
          </div>

          <ul className="dpr-phase-list">
            {PHASES.map((step, index) => {
              const done = state.completed || pct >= (PHASES[index + 1]?.threshold ?? 100)
              const active = !done && pct >= step.threshold
              const Icon = index === 0 ? FileText : index === 1 ? FileSpreadsheet : index === 2 ? MapPinned : CheckCircle2
              return (
                <li key={step.label} className={done ? 'is-done' : active ? 'is-active' : ''}>
                  <Icon size={14} />
                  <span>{step.label}</span>
                  <small>{done ? 'Done' : active ? 'In progress' : 'Pending'}</small>
                </li>
              )
            })}
          </ul>
        </div>
      </div>
    </motion.section>
  )
}
