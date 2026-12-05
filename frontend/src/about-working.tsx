import {
  ArrowRight,
  Award,
  Check,
  Compass,
  Cpu,
  Database,
  FileCheck2,
  GitCompareArrows,
  Layers,
  MapPin,
  Radar,
  Ruler,
  ShieldCheck,
  Workflow,
} from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { MarketingChrome } from './marketing-chrome'

const FORMAT_BADGES = [
  { name: 'Schedules & BOQ', sub: 'WORKBOOKS · TABLES · FORMULAE', icon: FileCheck2 },
  { name: 'GAD & Drawings', sub: 'PDF · CAD · VECTOR', icon: Ruler },
  { name: 'GIS & Chainage', sub: 'ALIGNMENT · KML · GEOMETRY', icon: Compass },
  { name: 'Clause Registry', sub: 'IRC · MORTH · EDITIONS', icon: Layers },
  { name: 'Field Evidence', sub: 'MOBILE · GEOFENCE · SYNC', icon: MapPin },
]

const ABOUT_GUARANTEES = [
  {
    code: 'G1 · Inventory',
    title: 'Universal Evidence Inventory',
    body: 'Every accepted source, sheet, PDF page, table cell, figure, and attachment is registered with verified provenance—unreadable or unsupported items are surfaced explicitly.',
    icon: Database,
    link: '/working',
  },
  {
    code: 'G2 · Validation',
    title: 'Reliable Engineering Checks',
    body: 'Reproducible cross-document comparisons across schedules, drawings, and BOQs using exact arithmetic. Unknown inputs or unapproved tolerances yield Insufficient Evidence, never a false pass.',
    icon: GitCompareArrows,
    link: '/working',
  },
  {
    code: 'G3 · Traceability',
    title: 'Proof-Carrying Observations',
    body: 'Each finding links directly to its exact source page, sheet cell, raw value, normalized dimension, calculation trace, severity rationale, and officer decision history.',
    icon: ShieldCheck,
    link: '/projects',
  },
  {
    code: 'G4–G5 · Governance',
    title: 'Corridor & Field Connection',
    body: 'Interactive linear chainage and GIS corridor models link desktop review queues to consent-logged, location-checked mobile inspection photos captured on site.',
    icon: MapPin,
    link: '/field',
  },
]

const CORRIDOR_SHOWCASES = [
  {
    tag: 'Schedule vs GAD',
    title: 'Bridge B-07 Span Reconciliation',
    summary: 'Detects 30 m schedule span vs 25 m GAD span (5 m variance) with exact cell & drawing locators—and revalidates cleanly on Revision 2.',
    banner: '/banners/blueprint-site.svg',
    to: '/projects',
  },
  {
    tag: 'Crossings · BOQ Impact',
    title: 'Crossing Appraisal & Take-Off',
    summary: 'Traces consultation decisions for structures U-04, U-09, and U-11 across drawings, schedules, and draft dimension cost impacts.',
    banner: '/banners/drafting-tools.svg',
    to: '/projects',
  },
  {
    tag: 'Geotagged Site Evidence',
    title: 'Offline-Ready Field Verification',
    summary: 'Classifies site captures against target radius and GPS accuracy (within, outside, uncertain, unverified) with seamless retry sync.',
    banner: '/banners/civil-dome.svg',
    to: '/field',
  },
]

const ENGINEERING_DOMAINS = [
  'Structures & Bridges',
  'Alignment & Chainage',
  'Horizontal & Vertical Geometry',
  'Typical Cross-Sections',
  'Pavement Design',
  'Hydrology & Drainage',
  'BOQ & Cost Abstracts',
  'Traffic & Demand',
  'Geotechnical & Soil',
  'Utilities & Land ROW',
  'Road Safety & Facilities',
  'Field Inspection Evidence',
]

const STAKEHOLDER_ROLES = [
  {
    badge: 'Governance Setup',
    title: 'Project Administrators',
    body: 'Create corridor packages, configure expected document checklists and chainage references, and assign reviewing teams without altering audit logs.',
    accent: '/banners/engineering-desk.svg',
  },
  {
    badge: 'Submission & Response',
    title: 'DPR Consultants',
    body: 'Upload initial packages and revised drawings, track extraction diagnostics, view assigned observations, and submit clarifications with supporting evidence.',
    accent: '/banners/crane-mixer.svg',
  },
  {
    badge: 'Appraisal & Standards',
    title: 'Officers & Domain Experts',
    body: 'Inspect source proofs side-by-side, adjudicate discrepancies, approve rule thresholds, assign field checks, and export signed appraisal summaries.',
    accent: '/banners/skyline-airlift.svg',
  },
  {
    badge: 'Site & Compliance',
    title: 'Field Engineers & Auditors',
    body: 'Capture geotagged inspection photos along assigned chainages on mobile, while auditors review immutable event histories and exported fact records.',
    accent: '/banners/civil-dome.svg',
  },
]

interface OperationalStage {
  id: string
  num: string
  shortLabel: string
  role: string
  title: string
  summary: string
  inputs: string
  outputs: string
  description: string
  banner: string
  steps: string[]
}

const OPERATIONAL_STAGES: OperationalStage[] = [
  {
    id: 'submit',
    num: '01',
    shortLabel: 'Package Intake',
    role: 'Intake Registry',
    title: 'Project Setup & Package Submission',
    summary: 'Format verification, checksums, manifest & archive safety',
    inputs: 'DPR folders, schedules, drawings, BOQs, alignment files, archives',
    outputs: 'Immutable source versions, unit inventory & completeness status',
    description:
      'The intake registry receives mixed DPR uploads, verifies file headers, blocks unsafe paths or macros, enumerates every page, sheet, and layer, and logs Accepted, Parsed, Partial, Unsupported, or Quarantined statuses with zero silent drops.',
    banner: '/banners/engineering-desk.svg',
    steps: [
      'Every submitted file retains its original document integrity and revision lineage',
      'Missing mandatory documents or unsupported formats surface immediately in the manifest',
      'Duplicate uploads preserve separate document identity across revisions',
    ],
  },
  {
    id: 'extract',
    num: '02',
    shortLabel: 'Source Extraction',
    role: 'Document Reading',
    title: 'Structured Extraction of Tables, Text & Drawings',
    summary: 'Native tables & vector drawings first, targeted vision, officer queue',
    inputs: 'Spreadsheets, native & scanned PDFs, CAD/vector drawings',
    outputs: 'Indexed evidence blocks with exact page & cell locators',
    description:
      'MARG routes each source progressively: native document and spreadsheet readers run first; layout segmentation crops complex regions; targeted recognition handles scanned tables and labels; ambiguous safety-critical fields route to officer review.',
    banner: '/banners/blueprint-site.svg',
    steps: [
      'Spreadsheets retain sheet name, merged headers, formulas, and unit text',
      'Drawings extract vector title blocks, chainage markers, and span labels directly',
      'Unmapped custom fields remain discoverable in Data Explorer rather than disappearing',
    ],
  },
  {
    id: 'model',
    num: '03',
    shortLabel: 'Corridor Model',
    role: 'Corridor Graph',
    title: 'Canonical Facts, Identity & Highway Graph',
    summary: 'Design vs existing chainages unified onto corridor assets',
    inputs: 'Raw extracted claims, asset aliases, design & existing chainages',
    outputs: 'Normalized facts, asset ledger, alignment & corridor graph',
    description:
      'Normalization converts units and chainage notations (Km 12.450, 12+450) strictly within their reference system. Bridges, culverts, and segments link into a single Highway Evidence Graph with geographic or linear schematic views.',
    banner: '/banners/civil-dome.svg',
    steps: [
      'Keeps design and existing chainage systems distinct unless an explicit equation maps them',
      'Never fabricates geographic coordinates when alignment files are absent',
      'Queues ambiguous candidate asset matches for officer confirmation instead of blind merging',
    ],
  },
  {
    id: 'validate',
    num: '04',
    shortLabel: 'Validation Proofs',
    role: 'Rules & Support Gate',
    title: 'Cross-Document Checks & Proof Support Gate',
    summary: 'Schedule vs GAD, BOQ arithmetic & expert-approved clauses',
    inputs: 'Canonical asset facts & versioned expert-approved rules',
    outputs: 'Proof-carrying observations with severity, variance & locators',
    description:
      'Deterministic comparisons check spans, widths, clearances, and BOQ totals across schedules, drawings, and abstracts using approved rules. The support gate blocks unsupported claims and outputs Insufficient Evidence when inputs are missing.',
    banner: '/banners/drafting-tools.svg',
    steps: [
      'Cross-checks bridge spans, carriageway widths, clearances, and structure counts',
      'Audits BOQ quantity × rate arithmetic and chapter subtotals without double counting',
      'Unapproved technical rules remain in draft and cannot issue official compliance findings',
    ],
  },
  {
    id: 'review',
    num: '05',
    shortLabel: 'Review & Field',
    role: 'Officer & Field Team',
    title: 'Officer Appraisal & Geotagged Field Sync',
    summary: 'Side-by-side proof review and offline mobile inspection capture',
    inputs: 'Proposed observations & assigned field inspection targets',
    outputs: 'Audited officer decisions & location-classified site evidence',
    description:
      'Officers inspect side-by-side sources to confirm, reject, or request clarification with mandatory reasons. Field tasks route to mobile field workspaces where engineers capture consent-logged photos with verified geofence status.',
    banner: '/banners/crane-mixer.svg',
    steps: [
      'Version concurrency prevents stale decisions from overwriting newer revisions',
      'Offline outbox queues site captures and synchronizes automatically on reconnect',
      'Locations are classified against target radius as within, outside, uncertain, or unverified',
    ],
  },
  {
    id: 'close',
    num: '06',
    shortLabel: 'Revision Closure',
    role: 'Revisions & Exports',
    title: 'Selective Revalidation & Appraisal Exports',
    summary: 'Unchanged document reuse, dependency diff & audit packs',
    inputs: 'Revised consultant documents & updated officer adjudications',
    outputs: 'Revision diff, stale-check revalidation & source-backed export packs',
    description:
      'Revision management compares submitted versions, reuses unchanged extraction results, revalidates only affected downstream checks, preserves prior observation history, and generates filtered appraisal review packs.',
    banner: '/banners/skyline-airlift.svg',
    steps: [
      'Side-by-side revision diff surfaces newly passing checks alongside prior discrepancies',
      'Resolution is blocked until a passing recheck confirms the revised document reconciles',
      'Append-only audit events record actor, timestamp, prior state, and justification',
    ],
  },
]

const LIFECYCLES = [
  {
    title: 'Project Package Lifecycle',
    states: ['Draft', 'Uploaded', 'Indexing', 'Extracting', 'Validating', 'Review Ready', 'Under Review', 'Archived'],
  },
  {
    title: 'Observation Lifecycle',
    states: ['Machine Proposed', 'Needs Verification', 'Clarification Requested', 'Revalidation', 'Resolved'],
  },
  {
    title: 'Field Task Lifecycle',
    states: ['Assigned', 'In Progress', 'Submitted Offline / Online', 'Location Classified', 'Verified & Closed'],
  },
]

const QUALITY_PILLARS = [
  {
    key: 'extraction',
    label: 'Adaptive Reading',
    title: 'Structured-First Document Extraction',
    body: 'Native spreadsheet, report, and CAD readers process structured files directly before targeted vision crops read scanned tables or drawing labels—keeping processing fast and verifiable.',
  },
  {
    key: 'graph',
    label: 'Evidence Graph',
    title: 'Relational Provenance & Support Gate',
    body: 'Every normalized fact retains a direct link to its exact document page, bounding region, or sheet cell. The support gate withholds any observation lacking valid source proof.',
  },
  {
    key: 'revisions',
    label: 'Revision Impact',
    title: 'Incremental Check Revalidation',
    body: 'When consultants submit revised drawings or schedules, unchanged extraction outputs are preserved and only affected checks revalidate—retaining prior officer overrides and audit history.',
  },
]

export function AboutPage() {
  return (
    <MarketingChrome>
      {/* 1. Editorial Split Hero matching Reference 1 */}
      <section className="landing-section about-hero-section">
        <div className="landing-container">
          <div className="about-hero-grid">
            <motion.div
              className="about-hero-left"
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
            >
              <span className="eyebrow-rule"><i /> Highway Evidence Governance</span>
              <h1 className="about-hero-title">
                Building <span className="inline-oval-pill"><img src="/banners/civil-dome.svg" alt="" /></span> Clarity
                <br />
                <span className="inline-rig-badge" aria-hidden="true">
                  <Ruler size={20} />
                </span>{' '}
                With DPR <span className="accent-warm">Precision</span>
              </h1>
              <p className="about-hero-lead">
                MARG (Multi-source Audit and Road Governance) reconstructs thousand-page highway Detailed Project Reports
                as an evidence-linked corridor model—extracting once, normalizing once, and showing officers exact
                proofs behind every check.
              </p>

              <div className="about-hero-actions">
                <Link to="/projects" className="pill-arrow-cta">
                  <span className="pill-arrow-label">Open Console</span>
                  <span className="pill-arrow-circle" aria-hidden="true"><ArrowRight size={15} /></span>
                </Link>
                <Link to="/working" className="about-hero-secondary">
                  Explore Working Architecture <ArrowRight size={14} />
                </Link>
              </div>

              <div className="about-hero-strip">
                <img src="/banners/civil-dome.svg" alt="Highway corridor construction schematic" />
                <Link to="/projects" className="about-circular-stamp" aria-label="Launch MARG project console">
                  <span>MARG · DPR</span>
                  <ArrowRight size={16} />
                  <small>CONSOLE</small>
                </Link>
              </div>
            </motion.div>

            <motion.div
              className="about-hero-right"
              initial={{ opacity: 0, scale: 0.98 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
            >
              <div className="about-hero-art-card">
                <img
                  src="/banners/about-hero-team.svg"
                  alt="Highway appraisal officers reviewing corridor bridge and DPR evidence"
                />
                <div className="about-hero-float-note">
                  <strong>Product Thesis</strong>
                  <span>Evidence-linked highway model, never blind automation.</span>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* 2. Supported Formats & Governance Strip */}
      <section className="about-logo-strip" aria-label="Supported engineering formats and modules">
        <div className="landing-container about-logo-grid">
          {FORMAT_BADGES.map((item) => {
            const Icon = item.icon
            return (
              <div key={item.name} className="about-logo-item">
                <Icon size={22} aria-hidden="true" />
                <div>
                  <strong>{item.name}</strong>
                  <small>{item.sub}</small>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* 3. Isometric Tower & PRD Scope Showcase ("About Us") */}
      <section className="landing-section about-tower-section">
        <div className="landing-container">
          <div className="about-tower-grid">
            <motion.div
              className="about-tower-art"
              initial={{ opacity: 0, x: -16 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.48 }}
            >
              <img
                src="/banners/about-tower-site.svg"
                alt="Sunlit tower crane and highway corridor governance hub illustration"
              />
            </motion.div>

            <motion.div
              className="about-tower-copy"
              initial={{ opacity: 0, x: 16 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.48 }}
            >
              <span className="eyebrow-rule"><i /> About MARG</span>
              <h2>
                MARG is an <span className="accent-warm">Evidence-Linked</span> Highway Appraisal Platform
              </h2>
              <p>
                Highway DPR submissions span thousands of pages across structure schedules, general arrangement drawings,
                BOQ abstracts, and alignment files. Manual sample-based review often leaves arithmetic conflicts,
                dimension mismatches, and missing evidence undiscovered until late stages.
              </p>
              <p>
                Built around core governance guarantees, MARG inventories every submitted source with zero silent drops,
                executes deterministic validation rules, and pairs desktop adjudication with geotagged mobile field
                evidence across every revision.
              </p>

              <div className="about-counters-row">
                <div className="about-counter">
                  <strong>14</strong>
                  <span>Core Modules<small>Intake to appraisal exports</small></span>
                </div>
                <div className="about-counter">
                  <strong>15</strong>
                  <span>Visual Views<small>Corridor, geometry &amp; proof UI</small></span>
                </div>
                <div className="about-counter">
                  <strong>9</strong>
                  <span>Check Families<small>Cross-document &amp; BOQ checks</small></span>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* 4. Core Guarantees We Provide (Reference 1 "Service We Provide") */}
      <section className="landing-section about-guarantees-section">
        <div className="landing-container">
          <div className="section-heading is-centered">
            <span className="eyebrow-rule is-centered"><i /> Product Goals (G1–G6)</span>
            <h2>
              Guarantees <span className="accent-warm">We Enforce</span>
            </h2>
            <p>
              Every design decision prioritizes verifiable provenance, explicit handling of missing inputs, and
              officer-controlled governance.
            </p>
          </div>

          <div className="about-guarantees-grid">
            {ABOUT_GUARANTEES.map((item) => {
              const Icon = item.icon
              return (
                <article key={item.code} className="guarantee-card">
                  <div className="guarantee-icon">
                    <Icon size={24} aria-hidden="true" />
                  </div>
                  <small>{item.code}</small>
                  <h3>{item.title}</h3>
                  <p>{item.body}</p>
                  <Link to={item.link} className="guarantee-link">
                    Discover more <ArrowRight size={13} aria-hidden="true" />
                  </Link>
                </article>
              )
            })}
          </div>
        </div>
      </section>

      {/* 5. Dark Corridor Highlights (Reference 1 Dark Portfolio Band) */}
      <section className="landing-section about-dark-showcase">
        <div className="landing-container">
          <div className="about-dark-head">
            <div>
              <span className="eyebrow-rule is-light"><i /> Corridor Workspace · Western Bypass Corridor</span>
              <h2>Discover Real Proof Flows in the Console</h2>
              <p>
                Explore corridor findings on NH 48 · PKG-07—every check traces straight to source rows, drawing
                dimensions, and field tasks.
              </p>
            </div>
            <Link to="/projects" className="pill-arrow-cta">
              <span className="pill-arrow-label">Open Corridor Project</span>
              <span className="pill-arrow-circle" aria-hidden="true"><ArrowRight size={15} /></span>
            </Link>
          </div>

          <div className="about-dark-cards">
            {CORRIDOR_SHOWCASES.map((card) => (
              <Link key={card.title} to={card.to} className="dark-showcase-card">
                <div className="dark-showcase-media">
                  <img src={card.banner} alt="" loading="lazy" />
                  <span>{card.tag}</span>
                </div>
                <div className="dark-showcase-body">
                  <h3>{card.title}</h3>
                  <p>{card.summary}</p>
                </div>
              </Link>
            ))}
          </div>

          <div className="domains-band is-dark-band">
            <span className="domains-band-label">12 Engineering Field Domains Captured Across Every Corridor</span>
            <div className="domains-tags is-dark-tags">
              {ENGINEERING_DOMAINS.map((domain) => (
                <span key={domain}>{domain}</span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* 6. Stakeholder Governance Roles + Final Console CTA */}
      <section className="landing-section roles-section">
        <div className="landing-container">
          <div className="section-heading is-centered">
            <span className="eyebrow-rule is-centered"><i /> Accountability Matrix</span>
            <h2>
              Built for <span className="accent-warm">7 Governance Roles</span>
            </h2>
            <p>
              Role-scoped access ensures consultants, reviewing officers, domain experts, field engineers, committee
              members, and auditors operate within auditable boundaries.
            </p>
          </div>

          <div className="roles-grid">
            {STAKEHOLDER_ROLES.map((role, idx) => (
              <article key={role.title} className="role-card is-illustrated">
                <div className="role-card-banner">
                  <img src={role.accent} alt="" loading="lazy" />
                </div>
                <div className="role-card-head">
                  <span className="role-card-num">0{idx + 1}</span>
                  <small>{role.badge}</small>
                </div>
                <h3>{role.title}</h3>
                <p>{role.body}</p>
              </article>
            ))}
          </div>

          <div className="console-cta-band">
            <div>
              <h3>See how every stage connects end to end</h3>
              <p>Inspect the interactive workflow diagrams or launch the workspace console directly.</p>
            </div>
            <div className="console-cta-actions">
              <Link to="/projects" className="btn-console-solid">
                Go to console
                <ArrowRight size={15} aria-hidden="true" />
              </Link>
              <Link to="/working" className="btn-field-ghost">
                View Working Architecture
              </Link>
            </div>
          </div>
        </div>
      </section>
    </MarketingChrome>
  )
}

export function WorkingPage() {
  const [activeStageId, setActiveStageId] = useState(OPERATIONAL_STAGES[0].id)
  const [activePillarKey, setActivePillarKey] = useState(QUALITY_PILLARS[0].key)
  const activeStage = OPERATIONAL_STAGES.find((s) => s.id === activeStageId) ?? OPERATIONAL_STAGES[0]
  const activePillar = QUALITY_PILLARS.find((p) => p.key === activePillarKey) ?? QUALITY_PILLARS[0]

  return (
    <MarketingChrome dark>
      {/* 1. Atmospheric Construction Panorama Hero (Reference 2 Top Hero) */}
      <section className="working-hero-banner">
        <img
          src="/banners/working-hero-banner.svg"
          alt=""
          className="working-hero-bg"
          aria-hidden="true"
        />
        <div className="working-hero-scrim" aria-hidden="true" />
        <div className="landing-container working-hero-content">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.48, ease: [0.22, 1, 0.36, 1] }}
          >
            <span className="eyebrow-rule is-light"><i /> Corridor Appraisal Workflow</span>
            <h1>
              Building Evidence <br />
              <span className="accent-warm">Better in Precision.</span>
            </h1>
            <p>
              From mixed DPR upload intake and structured extraction to Highway Evidence Graph linking,
              deterministic rule proofs, and geofenced mobile field sync.
            </p>
            <div className="working-hero-actions">
              <Link to="/projects" className="pill-arrow-cta">
                <span className="pill-arrow-label">Open Console</span>
                <span className="pill-arrow-circle" aria-hidden="true"><ArrowRight size={15} /></span>
              </Link>
              <a href="#system-blueprint" className="btn-field-ghost">
                View System Blueprint
              </a>
            </div>
          </motion.div>
        </div>
      </section>

      {/* 2. 4-Column Engineering Credentials Strip (Reference 2 Below Hero) */}
      <section className="working-credentials-strip">
        <div className="landing-container working-credentials-grid">
          <div className="credential-card">
            <Award size={22} aria-hidden="true" />
            <strong>Universal Package Intake</strong>
            <span>Reports, spreadsheets, drawings, alignments, and archives tracked with zero silent drops.</span>
          </div>
          <div className="credential-card">
            <Cpu size={22} aria-hidden="true" />
            <strong>Adaptive Reading Tiers</strong>
            <span>Native document &amp; CAD readers run first before targeted vision extracts scanned tables.</span>
          </div>
          <div className="credential-card">
            <Workflow size={22} aria-hidden="true" />
            <strong>Proof Support Gate</strong>
            <span>Every finding carries exact source locators and deterministic calculation traces.</span>
          </div>
          <div className="credential-card">
            <MapPin size={22} aria-hidden="true" />
            <strong>Geofenced Field Capture</strong>
            <span>Offline-ready site outbox with target radius &amp; accuracy status classification.</span>
          </div>
        </div>
      </section>

      {/* 3. Quality & Architecture Split + 4 Big Metrics + Crane Hook (Reference 2) */}
      <section className="landing-section working-quality-section">
        <img src="/banners/crane-hook.svg" alt="" className="showcase-crane-hook" aria-hidden="true" />
        <div className="landing-container">
          <div className="working-quality-grid">
            <div className="working-collage">
              <div className="working-collage-main">
                <img src="/banners/engineering-desk.svg" alt="Engineering workstation and DPR document grid" />
              </div>
              <div className="working-collage-sub">
                <img src="/banners/civil-dome.svg" alt="Highway corridor infrastructure site" />
              </div>
              <div className="working-seal-badge" aria-hidden="true">
                <ShieldCheck size={20} />
                <strong>PROVENANCE</strong>
                <small>SOURCE VERIFIED</small>
              </div>
            </div>

            <div className="working-quality-copy">
              <span className="eyebrow-rule"><i /> Appraisal Contract</span>
              <h2>
                Committed to <span className="accent-warm">Traceable Quality</span> and Reproducible Proofs.
              </h2>

              <div className="quality-mini-tabs" role="tablist" aria-label="Appraisal principles">
                {QUALITY_PILLARS.map((pillar) => (
                  <button
                    key={pillar.key}
                    type="button"
                    role="tab"
                    aria-selected={pillar.key === activePillar.key}
                    className={pillar.key === activePillar.key ? 'is-active' : ''}
                    onClick={() => setActivePillarKey(pillar.key)}
                  >
                    {pillar.label}
                  </button>
                ))}
              </div>

              <div className="quality-mini-panel" role="tabpanel">
                <h3>{activePillar.title}</h3>
                <p>{activePillar.body}</p>
              </div>

              <div className="working-quality-actions">
                <Link to="/projects" className="pill-arrow-cta">
                  <span className="pill-arrow-label">Launch Workspace</span>
                  <span className="pill-arrow-circle" aria-hidden="true"><ArrowRight size={15} /></span>
                </Link>
              </div>
            </div>
          </div>

          <div className="working-metrics-band">
            <div className="working-metric">
              <strong>6 Stages</strong>
              <span>End-to-End Pipeline<small>Intake through revision closure</small></span>
            </div>
            <div className="working-metric">
              <strong>12 Domains</strong>
              <span>Corridor Field Coverage<small>Structures, geometry, BOQ &amp; field</small></span>
            </div>
            <div className="working-metric">
              <strong>9 Families</strong>
              <span>Engineering Checks<small>Cross-document &amp; arithmetic rules</small></span>
            </div>
            <div className="working-metric">
              <strong>100%</strong>
              <span>Traceable Findings<small>Exact cell, page &amp; drawing locators</small></span>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Deep-Teal Interactive 6-Stage Pipeline Explorer (Reference 2 Dark Teal Section) */}
      <section className="landing-section working-teal-pipeline">
        <div className="landing-container">
          <div className="working-teal-head">
            <div>
              <span className="eyebrow-rule is-light"><i /> 6-Stage Execution Flow</span>
              <h2>Let&apos;s See How MARG Operates.</h2>
            </div>
            <Link to="/projects" className="pill-arrow-cta">
              <span className="pill-arrow-label">Open Live Workspace</span>
              <span className="pill-arrow-circle" aria-hidden="true"><ArrowRight size={15} /></span>
            </Link>
          </div>

          <div className="working-teal-grid">
            <div className="working-teal-tabs" role="tablist" aria-label="Operational stages">
              {OPERATIONAL_STAGES.map((stage) => {
                const active = stage.id === activeStage.id
                return (
                  <button
                    key={stage.id}
                    type="button"
                    role="tab"
                    aria-selected={active}
                    className={`teal-stage-tab ${active ? 'is-active' : ''}`}
                    onClick={() => setActiveStageId(stage.id)}
                  >
                    <span className="teal-stage-num">{stage.num}</span>
                    <div>
                      <strong>{stage.title}</strong>
                      <small>{stage.role} · {stage.summary}</small>
                    </div>
                  </button>
                )
              })}
            </div>

            <AnimatePresence mode="wait">
              <motion.div
                key={activeStage.id}
                role="tabpanel"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.22 }}
                className="working-teal-detail"
              >
                <div className="teal-stage-illustration">
                  <img src={activeStage.banner} alt={activeStage.title} />
                  <span>Stage {activeStage.num} · {activeStage.role}</span>
                </div>
                <h3>{activeStage.title}</h3>
                <p>{activeStage.description}</p>
                <div className="working-io">
                  <div className="working-io-box">
                    <small>Inputs</small>
                    <span>{activeStage.inputs}</span>
                  </div>
                  <div className="working-io-box">
                    <small>Outputs</small>
                    <span>{activeStage.outputs}</span>
                  </div>
                </div>
                <div className="working-points">
                  {activeStage.steps.map((step) => (
                    <div key={step} className="working-point">
                      <Check size={16} aria-hidden="true" />
                      <span>{step}</span>
                    </div>
                  ))}
                </div>
              </motion.div>
            </AnimatePresence>
          </div>
        </div>
      </section>

      {/* 5. Central Engineer + Blueprint Callout Schematic & Full S01-S14 Diagram (Reference 2) */}
      <section id="system-blueprint" className="landing-section working-blueprint-section">
        <div className="landing-container">
          <div className="section-heading is-centered">
            <span className="eyebrow-rule is-centered"><i /> System Anatomy</span>
            <h2>
              We&apos;re Not Just Parsing Files—We&apos;re <span className="accent-warm">Linking Every Proof.</span>
            </h2>
            <p>
              Six core technical pillars bind raw DPR artifacts to verifiable observations, revision impact graphs, and
              geotagged field checks.
            </p>
          </div>

          <div className="blueprint-callout-hub">
            <div className="blueprint-col">
              <div className="blueprint-callout-item">
                <span className="bp-icon"><Database size={18} /></span>
                <div>
                  <h3>Immutable Source Registry</h3>
                  <p>Verifies uploads, records file checksums, unpacks archives safely, and tracks page coverage.</p>
                </div>
              </div>
              <div className="blueprint-callout-item">
                <span className="bp-icon"><Ruler size={18} /></span>
                <div>
                  <h3>Exact BOQ Arithmetic</h3>
                  <p>Preserves spreadsheet formulas, merged headers, and units—checking quantity × rate totals safely.</p>
                </div>
              </div>
              <div className="blueprint-callout-item">
                <span className="bp-icon"><Compass size={18} /></span>
                <div>
                  <h3>Linear Corridor Graph</h3>
                  <p>Maps bridges and culverts across design and existing chainages without merging distinct systems.</p>
                </div>
              </div>
            </div>

            <div className="blueprint-center-figure">
              <img
                src="/banners/working-blueprint-inspect.svg"
                alt="Highway engineer illustrating bridge span and DPR cross-section blueprint"
              />
            </div>

            <div className="blueprint-col">
              <div className="blueprint-callout-item">
                <span className="bp-icon"><Layers size={18} /></span>
                <div>
                  <h3>Vector-First Drawing Read</h3>
                  <p>Extracts drawing layers, title blocks, and span labels directly before targeted visual crops.</p>
                </div>
              </div>
              <div className="blueprint-callout-item">
                <span className="bp-icon"><ShieldCheck size={18} /></span>
                <div>
                  <h3>Expert-Approved Rules</h3>
                  <p>Deterministic engineering checks approved by domain experts; draft rules never flag non-compliance.</p>
                </div>
              </div>
              <div className="blueprint-callout-item">
                <span className="bp-icon"><Radar size={18} /></span>
                <div>
                  <h3>Geofenced Field Sync</h3>
                  <p>Computes distance vs target radius &amp; accuracy, syncing offline field photos seamlessly.</p>
                </div>
              </div>
            </div>
          </div>

          {/* Full Workflow Blueprint SVG */}
          <div className="system-blueprint-frame">
            <img
              src="/banners/working-system-blueprint.svg"
              alt="MARG highway evidence workflow and corridor verification blueprint diagram"
            />
          </div>
        </div>
      </section>

      {/* 6. Interactive SVG Flow Diagrams & Lifecycle State Tracks */}
      <section className="landing-section working-section">
        <div className="landing-container">
          <div className="diagram-card">
            <div className="diagram-header">
              <h3>Interactive Pipeline Selector</h3>
              <span>Select any stage node below to synchronize the pipeline explorer above</span>
            </div>

            <div className="diagram-scroll">
              <svg
                className="flow-diagram-svg"
                viewBox="0 0 1080 192"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                role="img"
                aria-label="MARG six-stage operational flow diagram"
              >
                <defs>
                  <marker
                    id="arrow-teal"
                    viewBox="0 0 10 10"
                    refX="8"
                    refY="5"
                    markerWidth="6"
                    markerHeight="6"
                    orient="auto-start-reverse"
                  >
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#6cc2bf" />
                  </marker>
                </defs>

                <path
                  d="M 982 118 L 982 156 L 626 156 L 626 122"
                  stroke="rgba(108, 194, 191, 0.45)"
                  strokeWidth="1.4"
                  strokeDasharray="5 4"
                  markerEnd="url(#arrow-teal)"
                />
                <text x="804" y="175" textAnchor="middle" fill="#8fa2aa" fontSize="10.5" fontWeight="600">
                  Revised upload triggers selective recheck &amp; closure
                </text>

                {OPERATIONAL_STAGES.map((stage, idx) => {
                  const x = 12 + idx * 178
                  const isActive = stage.id === activeStage.id
                  return (
                    <g key={stage.id}>
                      {idx < OPERATIONAL_STAGES.length - 1 && (
                        <line
                          x1={x + 162}
                          y1={72}
                          x2={x + 176}
                          y2={72}
                          stroke="#6cc2bf"
                          strokeWidth="1.6"
                          markerEnd="url(#arrow-teal)"
                        />
                      )}
                      <g onClick={() => setActiveStageId(stage.id)} style={{ cursor: 'pointer' }}>
                        <rect
                          x={x}
                          y={26}
                          width={160}
                          height={92}
                          rx={12}
                          fill={isActive ? '#17383c' : '#1b242b'}
                          stroke={isActive ? '#6cc2bf' : 'rgba(236, 235, 228, 0.16)'}
                          strokeWidth={isActive ? 1.8 : 1}
                        />
                        <text x={x + 12} y={48} fill="#6cc2bf" fontSize="9.5" fontWeight="700">
                          {stage.num} · {stage.shortLabel.toUpperCase()}
                        </text>
                        <text x={x + 12} y={72} fill="#f5f4ee" fontSize="13.5" fontWeight="700">
                          {stage.role}
                        </text>
                        <text x={x + 12} y={96} fill="#9aa5ad" fontSize="10.5">
                          {idx === 0 && 'Reports · Sheets · CAD'}
                          {idx === 1 && 'Cells · Pages · Labels'}
                          {idx === 2 && 'Assets · Chainages'}
                          {idx === 3 && 'Rules · Proofs · Math'}
                          {idx === 4 && 'Decisions · Photos'}
                          {idx === 5 && 'Diff · Export Packs'}
                        </text>
                      </g>
                    </g>
                  )
                })}
              </svg>
            </div>
          </div>

          <div className="diagram-card" style={{ marginBottom: 20 }}>
            <div className="diagram-header">
              <h3>How a Single Observation Is Verified (Bridge B-07)</h3>
              <span>Traceable path from raw source cell to officer closure</span>
            </div>
            <div className="diagram-scroll">
              <svg
                className="flow-diagram-svg"
                viewBox="0 0 1080 120"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                role="img"
                aria-label="Evidence to decision traceability diagram"
              >
                <defs>
                  <marker
                    id="arrow-muted"
                    viewBox="0 0 10 10"
                    refX="8"
                    refY="5"
                    markerWidth="6"
                    markerHeight="6"
                    orient="auto-start-reverse"
                  >
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#8fa2aa" />
                  </marker>
                </defs>
                {[
                  { label: 'SOURCE LOCATOR', title: 'Schedule Row + GAD Page', sub: 'Raw 30 m & 25 m values' },
                  { label: 'CORRIDOR IDENTITY', title: 'Asset B-07 · Ch. 12+400', sub: 'Unified structure record' },
                  { label: 'RULE EVALUATION', title: 'Span Variance: 5 m', sub: 'Reproducible trace' },
                  { label: 'OFFICER & FIELD', title: 'Inspect & Assign Site Task', sub: 'Geotagged photo & note' },
                  { label: 'REVISION RECHECK', title: 'Revised GAD Verified', sub: 'Closed with audit reason' },
                ].map((node, i) => {
                  const x = 14 + i * 214
                  return (
                    <g key={node.label}>
                      {i < 4 && (
                        <line
                          x1={x + 194}
                          y1={60}
                          x2={x + 212}
                          y2={60}
                          stroke="#8fa2aa"
                          strokeWidth="1.4"
                          markerEnd="url(#arrow-muted)"
                        />
                      )}
                      <rect
                        x={x}
                        y={18}
                        width={192}
                        height={84}
                        rx={10}
                        fill="#182026"
                        stroke="rgba(236, 235, 228, 0.14)"
                      />
                      <text x={x + 14} y={40} fill="#6cc2bf" fontSize="10" fontWeight="700">
                        {node.label}
                      </text>
                      <text x={x + 14} y={62} fill="#f4f3ec" fontSize="12.5" fontWeight="700">
                        {node.title}
                      </text>
                      <text x={x + 14} y={82} fill="#9aa5ad" fontSize="11">
                        {node.sub}
                      </text>
                    </g>
                  )
                })}
              </svg>
            </div>
          </div>

          <div className="lifecycles-grid">
            {LIFECYCLES.map((lc) => (
              <div key={lc.title} className="lifecycle-card">
                <small>{lc.title}</small>
                <div className="lifecycle-states">
                  {lc.states.map((st, idx) => (
                    <span key={st} style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <span className="state-pill">{st}</span>
                      {idx < lc.states.length - 1 && <span className="state-arrow">→</span>}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <div className="console-cta-band" style={{ marginTop: 32, border: '1px solid rgba(236, 235, 228, 0.14)' }}>
            <div>
              <h3>Ready to inspect the corridor workspace?</h3>
              <p>Open the live console to review observations, evidence locators, and field tasks.</p>
            </div>
            <div className="console-cta-actions">
              <Link to="/projects" className="btn-console-solid">
                Go to console
                <ArrowRight size={15} aria-hidden="true" />
              </Link>
              <Link to="/field" className="btn-field-ghost">
                Field Operations
              </Link>
            </div>
          </div>
        </div>
      </section>
    </MarketingChrome>
  )
}
