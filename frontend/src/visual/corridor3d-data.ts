import type { Asset, Check, Fact, Observation, Project, Task } from '../types'

export type ColorMode = 'status' | 'system' | 'category'
export type AuditTone = 'pass' | 'fail' | 'partial' | 'field' | 'neutral'
export type StructureKind = 'Bridge' | 'Culvert' | 'Underpass' | 'Roadway'

export interface CorridorStructure {
  id: string
  label: string
  kind: StructureKind
  system: string
  chainage: number | null
  point: [number, number] | null
  position: [number, number, number]
  yaw: number
  spanM: number
  widthM: number
  elevationM: number
  tone: AuditTone
  observations: Observation[]
  checks: Check[]
  tasks: Task[]
  roles: string[]
  facts: Fact[]
  crossingId?: string
}

export interface CorridorSceneModel {
  centerline: [number, number, number][]
  structures: CorridorStructure[]
  metersPerUnit: number
  boundsRadius: number
  hasGeo: boolean
}

export interface CrossingSummary {
  id: string
  title: string
  state: string
  system: string
  chainage: number | null
  open_questions: number
}

const EARTH_R_LAT = 111320

function projectPoints(
  rawPoints: [number, number][],
): { toWorld: (pt: [number, number]) => [number, number]; metersPerUnit: number } {
  if (!rawPoints.length) {
    return { toWorld: () => [0, 0], metersPerUnit: 1 }
  }
  let minLng = Infinity, maxLng = -Infinity, minLat = Infinity, maxLat = -Infinity
  for (const [lng, lat] of rawPoints) {
    minLng = Math.min(minLng, lng); maxLng = Math.max(maxLng, lng)
    minLat = Math.min(minLat, lat); maxLat = Math.max(maxLat, lat)
  }
  const cLng = (minLng + maxLng) / 2
  const cLat = (minLat + maxLat) / 2
  const cosLat = Math.cos((cLat * Math.PI) / 180) || 1
  const rawMeters = rawPoints.map(([lng, lat]) => [
    (lng - cLng) * EARTH_R_LAT * cosLat,
    -(lat - cLat) * EARTH_R_LAT,
  ] as [number, number])
  let maxExtent = 1
  for (const [mx, mz] of rawMeters) {
    maxExtent = Math.max(maxExtent, Math.abs(mx), Math.abs(mz))
  }
  const targetHalfSpan = 140
  const metersPerUnit = Math.max(1, maxExtent / targetHalfSpan)
  return {
    metersPerUnit,
    toWorld: ([lng, lat]: [number, number]) => [
      ((lng - cLng) * EARTH_R_LAT * cosLat) / metersPerUnit,
      (-(lat - cLat) * EARTH_R_LAT) / metersPerUnit,
    ],
  }
}

function classifyKind(typeText: string, label: string): StructureKind {
  const value = `${typeText} ${label}`.toLowerCase()
  if (value.includes('bridge') || value.startsWith('b-')) return 'Bridge'
  if (value.includes('underpass') || value.includes('crossing') || value.startsWith('u-')) return 'Underpass'
  if (value.includes('culvert') || value.startsWith('c-')) return 'Culvert'
  return 'Roadway'
}

function resolveTone(checks: Check[], observations: Observation[], tasks: Task[]): AuditTone {
  const activeObs = observations.filter(o => o.current)
  if (activeObs.length > 0 || checks.some(c => c.outcome === 'fail')) return 'fail'
  if (tasks.some(t => t.state !== 'verified')) return 'field'
  if (checks.some(c => c.outcome === 'insufficient_evidence')) return 'partial'
  if (checks.some(c => c.outcome === 'pass')) return 'pass'
  return 'neutral'
}

function numericFact(facts: Fact[], key: string): number | null {
  for (const fact of facts) {
    if (fact.key !== key || !fact.value) continue
    const num = Number(fact.value)
    if (Number.isFinite(num) && num > 0) return num
  }
  return null
}

function sampleAlongPolyline(
  pts: [number, number][],
  t: number,
): { x: number; z: number; yaw: number } {
  if (!pts.length) return { x: 0, z: 0, yaw: 0 }
  if (pts.length === 1) return { x: pts[0][0], z: pts[0][1], yaw: 0 }
  const clamped = Math.max(0, Math.min(1, t))
  const lengths: number[] = [0]
  let total = 0
  for (let i = 1; i < pts.length; i++) {
    const dx = pts[i][0] - pts[i - 1][0]
    const dz = pts[i][1] - pts[i - 1][1]
    total += Math.hypot(dx, dz)
    lengths.push(total)
  }
  const target = clamped * (total || 1)
  for (let i = 1; i < pts.length; i++) {
    if (lengths[i] >= target || i === pts.length - 1) {
      const segLen = Math.max(1e-5, lengths[i] - lengths[i - 1])
      const local = (target - lengths[i - 1]) / segLen
      const x = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * local
      const z = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * local
      const yaw = Math.atan2(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
      return { x, z, yaw }
    }
  }
  return { x: pts[0][0], z: pts[0][1], yaw: 0 }
}

function nearestYaw(pts: [number, number][], x: number, z: number): number {
  if (pts.length < 2) return 0
  let bestDist = Infinity
  let bestYaw = 0
  for (let i = 1; i < pts.length; i++) {
    const mx = (pts[i - 1][0] + pts[i][0]) / 2
    const mz = (pts[i - 1][1] + pts[i][1]) / 2
    const d = Math.hypot(x - mx, z - mz)
    if (d < bestDist) {
      bestDist = d
      bestYaw = Math.atan2(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
    }
  }
  return bestYaw
}

export function terrainHeightAt(x: number, z: number, centerline: [number, number, number][]): number {
  // Deterministic procedural hill relief flanking the corridor so viaduct piers sit in natural valleys.
  const wave = Math.sin(x * 0.032) * Math.cos(z * 0.028) * 5.2 + Math.sin((x + z) * 0.017) * 3.4
  let minCorridorDist = Infinity
  let nearestRoadY = 8
  for (const [cx, cy, cz] of centerline) {
    const d = Math.hypot(x - cx, z - cz)
    if (d < minCorridorDist) {
      minCorridorDist = d
      nearestRoadY = cy
    }
  }
  const valleyDrop = minCorridorDist < 22 ? Math.max(0, 1 - minCorridorDist / 22) * 5.5 : 0
  const outerRise = Math.min(18, Math.max(0, (minCorridorDist - 24) * 0.16))
  return Math.max(-4, nearestRoadY - 4.2 - valleyDrop + wave * 0.45 + outerRise)
}

export function buildCorridorSceneData(
  project: Project,
  facts: Fact[],
  crossings: CrossingSummary[],
): CorridorSceneModel {
  const geoLines: [number, number][][] = []
  const isPoint = (v: unknown): v is [number, number] =>
    Array.isArray(v) && typeof v[0] === 'number' && typeof v[1] === 'number'

  for (const feature of project.geojson?.features || []) {
    const g = feature.geometry
    if (!g) continue
    if (g.type === 'LineString' && Array.isArray(g.coordinates)) {
      const line = g.coordinates.filter(isPoint)
      if (line.length >= 2) geoLines.push(line)
    } else if (g.type === 'MultiLineString' && Array.isArray(g.coordinates)) {
      for (const part of g.coordinates) {
        if (Array.isArray(part)) {
          const line = part.filter(isPoint)
          if (line.length >= 2) geoLines.push(line)
        }
      }
    }
  }

  const assets = project.assets || []
  const locatedAssets = assets.filter((a): a is Asset & { point: [number, number] } => isPoint(a.point))
  const allGeoPoints: [number, number][] = [
    ...geoLines.flat(),
    ...locatedAssets.map(a => a.point),
  ]

  const hasGeo = allGeoPoints.length > 0
  const { toWorld, metersPerUnit } = projectPoints(allGeoPoints)

  let worldLine2D: [number, number][] = []
  if (geoLines.length > 0) {
    worldLine2D = geoLines[0].map(toWorld)
  } else if (locatedAssets.length >= 2) {
    worldLine2D = [...locatedAssets]
      .sort((a, b) => (a.chainage ?? 0) - (b.chainage ?? 0))
      .map(a => toWorld(a.point))
  } else {
    const count = Math.max(4, assets.length + 2)
    worldLine2D = Array.from({ length: count }, (_, i) => {
      const t = i / (count - 1)
      return [-120 + t * 240, Math.sin(t * Math.PI * 1.4) * 32] as [number, number]
    })
  }

  const centerline: [number, number, number][] = worldLine2D.map(([wx, wz], idx) => {
    const t = worldLine2D.length > 1 ? idx / (worldLine2D.length - 1) : 0
    const y = 10 + Math.sin(t * Math.PI) * 2.2
    return [wx, y, wz]
  })

  const chainages = assets.map(a => a.chainage).filter((c): c is number => c != null)
  const minCh = chainages.length ? Math.min(...chainages) : 0
  const maxCh = chainages.length ? Math.max(...chainages) : 1

  const factsByAsset = new Map<string, Fact[]>()
  for (const fact of facts) {
    if (!fact.asset) continue
    const list = factsByAsset.get(fact.asset) || []
    list.push(fact)
    factsByAsset.set(fact.asset, list)
  }

  const crossingByTitle = new Map(crossings.map(c => [c.title.toUpperCase(), c]))

  const spatialAssets = assets.filter(asset => {
    if (asset.chainage != null || isPoint(asset.point) || crossingByTitle.has(asset.label.toUpperCase())) return true
    const kind = classifyKind(asset.type, asset.label)
    if (kind !== 'Roadway') return true
    const assetFacts = factsByAsset.get(asset.id) || []
    return assetFacts.some(f => !['boq', 'other'].includes(f.role))
  })

  const structures: CorridorStructure[] = spatialAssets.map((asset, idx) => {
    const assetChecks = (project.checks || []).filter(c => c.asset === asset.id)
    const assetObs = (project.observations || []).filter(o => o.check.asset === asset.id)
    const assetTasks = (project.tasks || []).filter(t => t.asset === asset.id)
    const assetFacts = factsByAsset.get(asset.id) || []
    const roles = [...new Set([
      ...assetFacts.map(f => f.role),
      ...assetChecks.flatMap(c => c.inputs.map(i => i.role)),
      ...(assetTasks.length ? ['field'] : []),
    ])]

    let wx = 0
    let wz = 0
    let yaw = 0
    if (isPoint(asset.point) && hasGeo) {
      [wx, wz] = toWorld(asset.point)
      yaw = nearestYaw(worldLine2D, wx, wz)
    } else {
      const t = asset.chainage != null && maxCh > minCh
        ? (asset.chainage - minCh) / (maxCh - minCh)
        : (idx + 1) / (spatialAssets.length + 1)
      const sampled = sampleAlongPolyline(worldLine2D, t)
      wx = sampled.x
      wz = sampled.z
      yaw = sampled.yaw
    }

    const kind = classifyKind(asset.type, asset.label)
    const spanM = numericFact(assetFacts, 'span_m') ?? (kind === 'Bridge' ? 28 : kind === 'Underpass' ? 16 : 8)
    const widthM = numericFact(assetFacts, 'width_m') ?? 12
    const elevationM = numericFact(assetFacts, 'elevation_m') ?? (kind === 'Bridge' ? 12.5 : 10.2)

    let nearestY = 10.5
    let bestD = Infinity
    for (const [cx, cy, cz] of centerline) {
      const d = Math.hypot(wx - cx, wz - cz)
      if (d < bestD) {
        bestD = d
        nearestY = cy
      }
    }

    const crossing = crossingByTitle.get(asset.label.toUpperCase())
    return {
      id: asset.id,
      label: asset.label,
      kind,
      system: asset.system || 'unspecified',
      chainage: asset.chainage,
      point: asset.point,
      position: [wx, nearestY, wz],
      yaw,
      spanM,
      widthM,
      elevationM,
      tone: resolveTone(assetChecks, assetObs, assetTasks),
      observations: assetObs,
      checks: assetChecks,
      tasks: assetTasks,
      roles,
      facts: assetFacts,
      crossingId: crossing?.id,
    }
  })

  return {
    centerline,
    structures,
    metersPerUnit,
    boundsRadius: 150,
    hasGeo,
  }
}

export const TONE_COLORS: Record<AuditTone, string> = {
  fail: '#e12d24',
  partial: '#f59e0b',
  pass: '#2e9e5b',
  field: '#2563eb',
  neutral: '#94a3b8',
}

export const SYSTEM_COLORS: Record<string, string> = {
  design: '#0f766e',
  existing: '#2563eb',
  unspecified: '#f59e0b',
}

export const KIND_COLORS: Record<StructureKind, string> = {
  Bridge: '#e12d24',
  Culvert: '#2e9e5b',
  Underpass: '#2563eb',
  Roadway: '#eab308',
}
