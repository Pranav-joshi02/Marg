import {
  Camera,
  CheckCircle2,
  Compass,
  Eye,
  Filter,
  GitCompareArrows,
  Hand,
  Layers,
  MapPin,
  Maximize2,
  Move3d,
  Play,
  Ruler,
  SlidersHorizontal,
  Square,
  X,
} from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { Empty, readable } from '../app'
import { request } from '../lib/api'
import { station } from '../overview'
import type { Fact, Project } from '../types'
import {
  buildCorridorSceneData,
  KIND_COLORS,
  SYSTEM_COLORS,
  terrainHeightAt,
  TONE_COLORS,
  type AuditTone,
  type ColorMode,
  type CorridorStructure,
  type CrossingSummary,
  type StructureKind,
} from './corridor3d-data'

type CameraPreset = 'iso' | 'top' | 'left' | 'front'

interface CalloutScreen {
  id: string
  label: string
  detail: string
  tone: AuditTone
  x: number
  y: number
  visible: boolean
}

const TONE_LABELS: Record<AuditTone, string> = {
  fail: 'Discrepancy / Fail',
  partial: 'Insufficient Evidence',
  pass: 'Verified Pass',
  field: 'Field Inspection',
  neutral: 'Registered Asset',
}

function structureColor(item: CorridorStructure, mode: ColorMode): string {
  if (mode === 'system') return SYSTEM_COLORS[item.system] || SYSTEM_COLORS.unspecified
  if (mode === 'category') return KIND_COLORS[item.kind]
  return TONE_COLORS[item.tone]
}

function polygonAreaMeters(pts: THREE.Vector3[], metersPerUnit: number): number {
  if (pts.length < 3) return 0
  let sum = 0
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i]
    const b = pts[(i + 1) % pts.length]
    sum += a.x * b.z - b.x * a.z
  }
  return Math.abs(sum * 0.5) * metersPerUnit * metersPerUnit
}

function polylineLengthMeters(pts: THREE.Vector3[], metersPerUnit: number): number {
  let len = 0
  for (let i = 1; i < pts.length; i++) {
    len += pts[i].distanceTo(pts[i - 1])
  }
  return len * metersPerUnit
}

function buildTerrainGeometry(centerline: [number, number, number][]): THREE.BufferGeometry {
  const segX = 72
  const segZ = 56
  const sizeX = 360
  const sizeZ = 280
  const geo = new THREE.PlaneGeometry(sizeX, sizeZ, segX, segZ)
  geo.rotateX(-Math.PI / 2)
  const pos = geo.attributes.position
  const colors = new Float32Array(pos.count * 3)
  const lowColor = new THREE.Color('#cfd5d9')
  const midColor = new THREE.Color('#dfe3e6')
  const highColor = new THREE.Color('#edf0f2')
  const c = new THREE.Color()

  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i)
    const z = pos.getZ(i)
    const h = terrainHeightAt(x, z, centerline)
    pos.setY(i, h)
    const norm = Math.max(0, Math.min(1, (h + 2) / 22))
    if (norm < 0.5) c.lerpColors(lowColor, midColor, norm * 2)
    else c.lerpColors(midColor, highColor, (norm - 0.5) * 2)
    colors[i * 3] = c.r
    colors[i * 3 + 1] = c.g
    colors[i * 3 + 2] = c.b
  }
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  geo.computeVertexNormals()
  return geo
}

function buildRoadRibbon(
  curve: THREE.CatmullRomCurve3,
  halfWidth: number,
  heightOffset: number,
  colorHex: string,
): { mesh: THREE.Mesh; leftEdge: THREE.Line; rightEdge: THREE.Line } {
  const steps = 110
  const positions: number[] = []
  const indices: number[] = []
  const leftPts: THREE.Vector3[] = []
  const rightPts: THREE.Vector3[] = []
  const up = new THREE.Vector3(0, 1, 0)

  for (let i = 0; i <= steps; i++) {
    const t = i / steps
    const p = curve.getPointAt(t)
    const tangent = curve.getTangentAt(t).setY(0).normalize()
    const side = new THREE.Vector3().crossVectors(up, tangent).normalize()
    const lx = p.x - side.x * halfWidth
    const lz = p.z - side.z * halfWidth
    const rx = p.x + side.x * halfWidth
    const rz = p.z + side.z * halfWidth
    const y = p.y + heightOffset
    positions.push(lx, y, lz, rx, y, rz)
    leftPts.push(new THREE.Vector3(lx, y + 0.06, lz))
    rightPts.push(new THREE.Vector3(rx, y + 0.06, rz))
    if (i < steps) {
      const a = i * 2
      const b = i * 2 + 1
      const c = i * 2 + 2
      const d = i * 2 + 3
      indices.push(a, c, b, b, c, d)
    }
  }

  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  const mat = new THREE.MeshStandardMaterial({
    color: colorHex,
    roughness: 0.65,
    metalness: 0.08,
    side: THREE.DoubleSide,
  })
  const mesh = new THREE.Mesh(geo, mat)
  mesh.name = 'Roadway Corridor'
  const edgeMat = new THREE.LineBasicMaterial({ color: '#dc2626' })
  const leftEdge = new THREE.Line(new THREE.BufferGeometry().setFromPoints(leftPts), edgeMat)
  const rightEdge = new THREE.Line(new THREE.BufferGeometry().setFromPoints(rightPts), edgeMat)
  return { mesh, leftEdge, rightEdge }
}

function createStructureGroup(
  item: CorridorStructure,
  centerline: [number, number, number][],
  colorHex: string,
  isSelected: boolean,
  wireframe: boolean,
): THREE.Group {
  const group = new THREE.Group()
  group.position.set(item.position[0], item.position[1], item.position[2])
  group.rotation.y = item.yaw
  group.userData = { structureId: item.id }

  const deckMat = new THREE.MeshStandardMaterial({
    color: colorHex,
    roughness: 0.45,
    metalness: 0.14,
    wireframe,
  })
  const pierMat = new THREE.MeshStandardMaterial({
    color: item.tone === 'fail' ? '#ef4444' : '#64748b',
    roughness: 0.6,
    metalness: 0.1,
    transparent: true,
    opacity: 0.88,
    wireframe,
  })

  const len = Math.max(8, Math.min(34, item.spanM * 0.72))
  const wid = Math.max(6, Math.min(18, item.widthM * 0.7))
  const groundY = terrainHeightAt(item.position[0], item.position[2], centerline)
  const drop = Math.max(4, item.position[1] - groundY + 2)

  if (item.kind === 'Bridge') {
    const deck = new THREE.Mesh(new THREE.BoxGeometry(wid, 1.35, len), deckMat)
    deck.position.y = 0.65
    deck.userData = { structureId: item.id }
    group.add(deck)

    for (const zOff of [-len * 0.28, len * 0.28]) {
      const pier = new THREE.Mesh(new THREE.BoxGeometry(wid * 0.62, drop, 1.8), pierMat)
      pier.position.set(0, -drop / 2, zOff)
      pier.userData = { structureId: item.id }
      group.add(pier)
    }
  } else if (item.kind === 'Underpass') {
    const roof = new THREE.Mesh(new THREE.BoxGeometry(wid * 1.45, 0.9, len * 0.65), deckMat)
    roof.position.y = 0.2
    roof.userData = { structureId: item.id }
    group.add(roof)
    for (const xOff of [-wid * 0.55, wid * 0.55]) {
      const wall = new THREE.Mesh(new THREE.BoxGeometry(1.1, 4.2, len * 0.72), pierMat)
      wall.position.set(xOff, -2.0, 0)
      wall.userData = { structureId: item.id }
      group.add(wall)
    }
  } else {
    const box = new THREE.Mesh(new THREE.BoxGeometry(wid * 1.3, 1.6, len * 0.55), deckMat)
    box.position.y = -0.6
    box.userData = { structureId: item.id }
    group.add(box)
  }

  // Top beacon pin + stem matching BIM inspection callout pins.
  const stem = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 1.2, 0), new THREE.Vector3(0, 7.5, 0)]),
    new THREE.LineBasicMaterial({ color: isSelected ? '#0ea5e9' : '#e11d48' }),
  )
  group.add(stem)

  const pin = new THREE.Mesh(
    new THREE.SphereGeometry(isSelected ? 1.45 : 1.05, 16, 16),
    new THREE.MeshStandardMaterial({
      color: isSelected ? '#38bdf8' : '#fda4af',
      emissive: isSelected ? '#0284c7' : '#be123c',
      emissiveIntensity: 0.35,
    }),
  )
  pin.position.y = 8.1
  pin.userData = { structureId: item.id }
  group.add(pin)

  if (isSelected) {
    const ring = new THREE.Mesh(
      new THREE.BoxGeometry(wid + 2.4, 2.4, len + 2.4),
      new THREE.MeshBasicMaterial({ color: '#0ea5e9', wireframe: true }),
    )
    ring.position.y = 0.5
    group.add(ring)
  }
  return group
}

export default function Corridor3D({
  project,
  path,
  selectedAsset,
  onSelectAsset,
  reduced = false,
}: {
  project: Project
  path: string
  selectedAsset?: string
  onSelectAsset?: (id: string) => void
  reduced?: boolean
}) {
  const stageRef = useRef<HTMLDivElement>(null)
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null)
  const sceneRef = useRef<THREE.Scene | null>(null)
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null)
  const controlsRef = useRef<OrbitControls | null>(null)
  const pickablesRef = useRef<THREE.Object3D[]>([])
  const surfacePickablesRef = useRef<THREE.Object3D[]>([])

  const [facts, setFacts] = useState<Fact[]>([])
  const [crossings, setCrossings] = useState<CrossingSummary[]>([])
  const [webglError, setWebglError] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [propertiesOpen, setPropertiesOpen] = useState(true)
  const [showTerrain, setShowTerrain] = useState(true)
  const [wireframe, setWireframe] = useState(false)
  const [showLabels, setShowLabels] = useState(true)
  const [navMode, setNavMode] = useState<'orbit' | 'pan'>('orbit')
  const [measureMode, setMeasureMode] = useState(false)
  const [flyAlong, setFlyAlong] = useState(false)
  const [colorMode, setColorMode] = useState<ColorMode>('status')

  const [selectedId, setSelectedId] = useState<string>(selectedAsset || '')
  const [systemFilter, setSystemFilter] = useState<string[]>([])
  const [kindFilter, setKindFilter] = useState<StructureKind[]>([])
  const [roleFilter, setRoleFilter] = useState<string[]>([])
  const [toneFilter, setToneFilter] = useState<AuditTone[]>([])

  const [measurePts, setMeasurePts] = useState<THREE.Vector3[]>([])
  const [measureScreen, setMeasureScreen] = useState<{ x: number; y: number; text: string } | null>(null)
  const [callouts, setCallouts] = useState<CalloutScreen[]>([])
  const [preset, setPreset] = useState<CameraPreset>('iso')

  useEffect(() => {
    if (selectedAsset) {
      setSelectedId(selectedAsset)
      setPropertiesOpen(true)
    }
  }, [selectedAsset])

  useEffect(() => {
    const controller = new AbortController()
    async function loadData() {
      try {
        const allFacts: Fact[] = []
        let offset = 0
        while (!controller.signal.aborted && offset < 2000) {
          const res = await request<{ data: Fact[]; total: number }>(`${path}/facts?limit=200&offset=${offset}`, { signal: controller.signal })
          allFacts.push(...(res.data || []))
          if (!res.data?.length || allFacts.length >= res.total) break
          offset += res.data.length
        }
        if (!controller.signal.aborted) setFacts(allFacts)
      } catch { /* keep prior facts on abort */ }
    }
    void loadData()
    request<{ rows: CrossingSummary[] }>(`${path}/crossings?summary=true`, { signal: controller.signal })
      .then(res => { if (!controller.signal.aborted) setCrossings(res.rows || []) })
      .catch(() => {})
    return () => controller.abort()
  }, [path, project.revision])

  const model = useMemo(
    () => buildCorridorSceneData(project, facts, crossings),
    [project, facts, crossings],
  )

  const filteredStructures = useMemo(() => {
    return model.structures.filter(item => {
      if (systemFilter.length && !systemFilter.includes(item.system)) return false
      if (kindFilter.length && !kindFilter.includes(item.kind)) return false
      if (toneFilter.length && !toneFilter.includes(item.tone)) return false
      if (roleFilter.length && !roleFilter.some(r => item.roles.includes(r))) return false
      return true
    })
  }, [model.structures, systemFilter, kindFilter, toneFilter, roleFilter])

  const activeStructure = useMemo(
    () =>
      filteredStructures.find(s => s.id === selectedId) ||
      model.structures.find(s => s.id === selectedId) ||
      filteredStructures[0] ||
      null,
    [filteredStructures, model.structures, selectedId],
  )

  const availableSystems = useMemo(
    () => [...new Set(model.structures.map(s => s.system))],
    [model.structures],
  )
  const availableKinds = useMemo(
    () => [...new Set(model.structures.map(s => s.kind))],
    [model.structures],
  )
  const availableRoles = useMemo(
    () => [...new Set(model.structures.flatMap(s => s.roles))],
    [model.structures],
  )

  const legendItems = useMemo(() => {
    if (colorMode === 'system') {
      return [
        { key: 'design', label: 'Design chainage', color: SYSTEM_COLORS.design },
        { key: 'existing', label: 'Existing chainage', color: SYSTEM_COLORS.existing },
        { key: 'unspecified', label: 'Unspecified', color: SYSTEM_COLORS.unspecified },
      ]
    }
    if (colorMode === 'category') {
      return [
        { key: 'Bridge', label: 'Bridges', color: KIND_COLORS.Bridge },
        { key: 'Underpass', label: 'Underpasses & Crossings', color: KIND_COLORS.Underpass },
        { key: 'Culvert', label: 'Culverts', color: KIND_COLORS.Culvert },
        { key: 'Roadway', label: 'Roadway Alignment', color: KIND_COLORS.Roadway },
      ]
    }
    return [
      { key: 'fail', label: 'Discrepancy / Fail', color: TONE_COLORS.fail },
      { key: 'partial', label: 'Insufficient Evidence', color: TONE_COLORS.partial },
      { key: 'pass', label: 'Verified Pass', color: TONE_COLORS.pass },
      { key: 'field', label: 'Field Inspection', color: TONE_COLORS.field },
      { key: 'neutral', label: 'Registered Asset', color: TONE_COLORS.neutral },
    ]
  }, [colorMode])

  const snapCamera = (view: CameraPreset) => {
    const cam = cameraRef.current
    const ctrls = controlsRef.current
    if (!cam || !ctrls) return
    setPreset(view)
    setFlyAlong(false)
    const target = activeStructure
      ? new THREE.Vector3(...activeStructure.position)
      : new THREE.Vector3(0, 10, 0)
    ctrls.target.copy(target)
    if (view === 'top') cam.position.set(target.x, target.y + 185, target.z + 0.01)
    else if (view === 'left') cam.position.set(target.x - 165, target.y + 38, target.z)
    else if (view === 'front') cam.position.set(target.x, target.y + 32, target.z + 165)
    else cam.position.set(target.x + 95, target.y + 72, target.z + 115)
    ctrls.update()
  }

  // Initialize Three.js WebGL context once per mount.
  useEffect(() => {
    const mount = stageRef.current
    if (!mount) return
    let renderer: THREE.WebGLRenderer
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })
    } catch {
      setWebglError(true)
      return
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    mount.appendChild(renderer.domElement)
    rendererRef.current = renderer

    const scene = new THREE.Scene()
    scene.background = new THREE.Color('#eef2f4')
    scene.fog = new THREE.Fog('#eef2f4', 220, 480)
    sceneRef.current = scene

    const camera = new THREE.PerspectiveCamera(44, 1, 0.5, 900)
    camera.position.set(95, 76, 118)
    cameraRef.current = camera

    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = !reduced
    controls.dampingFactor = 0.08
    controls.maxPolarAngle = Math.PI * 0.48
    controls.minDistance = 18
    controls.maxDistance = 380
    controls.target.set(0, 10, 0)
    controls.update()
    controlsRef.current = controls

    const resize = () => {
      const w = Math.max(1, mount.clientWidth)
      const h = Math.max(1, mount.clientHeight)
      camera.aspect = w / h
      camera.updateProjectionMatrix()
      renderer.setSize(w, h)
    }
    const observer = new ResizeObserver(resize)
    observer.observe(mount)
    resize()

    return () => {
      observer.disconnect()
      controls.dispose()
      renderer.dispose()
      renderer.domElement.remove()
      rendererRef.current = null
      sceneRef.current = null
      cameraRef.current = null
      controlsRef.current = null
    }
  }, [reduced])

  // Sync mouse button mode (Orbit vs Pan).
  useEffect(() => {
    const controls = controlsRef.current
    if (!controls) return
    if (navMode === 'pan') {
      controls.mouseButtons.LEFT = THREE.MOUSE.PAN
    } else {
      controls.mouseButtons.LEFT = THREE.MOUSE.ROTATE
    }
  }, [navMode])

  // Rebuild 3D meshes whenever corridor model, filters, colors, or measurements change.
  useEffect(() => {
    const scene = sceneRef.current
    if (!scene) return
    const disposable: { dispose: () => void }[] = []
    while (scene.children.length > 0) {
      scene.remove(scene.children[0])
    }
    pickablesRef.current = []
    surfacePickablesRef.current = []

    const hemi = new THREE.HemisphereLight('#ffffff', '#94a3b8', 1.45)
    scene.add(hemi)
    const sun = new THREE.DirectionalLight('#fffdf8', 1.35)
    sun.position.set(110, 160, 80)
    scene.add(sun)
    const fill = new THREE.DirectionalLight('#bae6fd', 0.45)
    fill.position.set(-90, 60, -80)
    scene.add(fill)

    const curve = new THREE.CatmullRomCurve3(
      model.centerline.map(([x, y, z]) => new THREE.Vector3(x, y, z)),
    )

    if (showTerrain) {
      const terrainGeo = buildTerrainGeometry(model.centerline)
      const terrainMat = new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.94,
        metalness: 0.02,
        wireframe,
      })
      const terrain = new THREE.Mesh(terrainGeo, terrainMat)
      scene.add(terrain)
      surfacePickablesRef.current.push(terrain)
      disposable.push(terrainGeo, terrainMat)
    } else {
      const grid = new THREE.GridHelper(320, 32, '#94a3b8', '#cbd5e1')
      grid.position.y = 0
      scene.add(grid)
      disposable.push(grid.geometry)
      if (Array.isArray(grid.material)) grid.material.forEach(m => disposable.push(m))
      else disposable.push(grid.material)
    }

    const deckColor = colorMode === 'status' ? '#f59e0b' : colorMode === 'system' ? '#0f766e' : '#eab308'
    const shoulders = buildRoadRibbon(curve, 5.4, 0, deckColor)
    const carriageway = buildRoadRibbon(curve, 3.6, 0.14, '#334155')
    const median = buildRoadRibbon(curve, 0.55, 0.22, '#2563eb')
    scene.add(shoulders.mesh, shoulders.leftEdge, shoulders.rightEdge, carriageway.mesh, median.mesh)
    surfacePickablesRef.current.push(shoulders.mesh, carriageway.mesh)
    disposable.push(
      shoulders.mesh.geometry, shoulders.mesh.material as THREE.Material,
      shoulders.leftEdge.geometry, shoulders.rightEdge.geometry,
      carriageway.mesh.geometry, carriageway.mesh.material as THREE.Material,
      median.mesh.geometry, median.mesh.material as THREE.Material,
    )

    // Render 3D structure meshes.
    for (const item of filteredStructures) {
      const hex = structureColor(item, colorMode)
      const isSelected = activeStructure?.id === item.id
      const group = createStructureGroup(item, model.centerline, hex, isSelected, wireframe)
      scene.add(group)
      pickablesRef.current.push(group)
      surfacePickablesRef.current.push(group)
      group.traverse(obj => {
        if (obj instanceof THREE.Mesh || obj instanceof THREE.Line) {
          disposable.push(obj.geometry)
          if (Array.isArray(obj.material)) obj.material.forEach(m => disposable.push(m))
          else disposable.push(obj.material)
        }
      })
    }

    // Render active measurement polygon/line if any points exist.
    if (measurePts.length > 0) {
      const elevated = measurePts.map(p => new THREE.Vector3(p.x, p.y + 0.45, p.z))
      for (const p of elevated) {
        const dotGeo = new THREE.SphereGeometry(0.95, 12, 12)
        const dotMat = new THREE.MeshBasicMaterial({ color: '#0284c7' })
        const dot = new THREE.Mesh(dotGeo, dotMat)
        dot.position.copy(p)
        scene.add(dot)
        disposable.push(dotGeo, dotMat)
      }
      if (elevated.length >= 2) {
        const linePts = elevated.length >= 3 ? [...elevated, elevated[0]] : elevated
        const lineGeo = new THREE.BufferGeometry().setFromPoints(linePts)
        const lineMat = new THREE.LineBasicMaterial({ color: '#38bdf8', linewidth: 2 })
        scene.add(new THREE.Line(lineGeo, lineMat))
        disposable.push(lineGeo, lineMat)
      }
    }

    return () => {
      disposable.forEach(item => item.dispose())
    }
  }, [model, filteredStructures, colorMode, showTerrain, wireframe, activeStructure?.id, measurePts])

  // Render loop: updates controls, fly-along animation, and 3D-to-2D projected callouts.
  useEffect(() => {
    const renderer = rendererRef.current
    const scene = sceneRef.current
    const camera = cameraRef.current
    const controls = controlsRef.current
    const mount = stageRef.current
    if (!renderer || !scene || !camera || !controls || !mount) return

    let raf = 0
    let flyT = 0
    const curve = new THREE.CatmullRomCurve3(
      model.centerline.map(([x, y, z]) => new THREE.Vector3(x, y, z)),
    )
    const proj = new THREE.Vector3()
    let frameCount = 0
    let lastCalloutSig = ''
    let lastMeasureSig = ''

    const tick = () => {
      raf = window.requestAnimationFrame(tick)
      if (flyAlong && !reduced) {
        flyT = (flyT + 0.0014) % 1
        const pos = curve.getPointAt(flyT)
        const look = curve.getPointAt((flyT + 0.08) % 1)
        camera.position.set(pos.x + 28, pos.y + 24, pos.z + 32)
        controls.target.copy(look)
      }
      controls.update()
      renderer.render(scene, camera)

      frameCount += 1
      if (frameCount % 2 === 0) {
        const w = mount.clientWidth
        const h = mount.clientHeight
        if (showLabels) {
          const nextCallouts: CalloutScreen[] = filteredStructures.slice(0, 10).map(item => {
            proj.set(item.position[0], item.position[1] + 9.2, item.position[2])
            proj.project(camera)
            const x = Math.round((proj.x * 0.5 + 0.5) * w)
            const y = Math.round((-proj.y * 0.5 + 0.5) * h)
            const inFront = proj.z >= -1 && proj.z <= 1 && x >= 12 && x <= w - 12 && y >= 12 && y <= h - 12
            return {
              id: item.id,
              label: item.label,
              detail: item.tone === 'fail' ? 'Discrepancy' : station(item.chainage),
              tone: item.tone,
              x,
              y,
              visible: inFront,
            }
          })
          const sig = nextCallouts.map(c => `${c.id}:${c.x}:${c.y}:${c.visible ? 1 : 0}:${c.detail}`).join('|')
          if (sig !== lastCalloutSig) {
            lastCalloutSig = sig
            setCallouts(nextCallouts)
          }
        } else if (lastCalloutSig !== '') {
          lastCalloutSig = ''
          setCallouts([])
        }

        if (measurePts.length >= 2) {
          const center = new THREE.Vector3()
          measurePts.forEach(p => center.add(p))
          center.divideScalar(measurePts.length)
          center.y += 2.2
          center.project(camera)
          const mx = Math.round((center.x * 0.5 + 0.5) * w)
          const my = Math.round((-center.y * 0.5 + 0.5) * h)
          const text = measurePts.length >= 3
            ? `~ ${polygonAreaMeters(measurePts, model.metersPerUnit).toFixed(2)} m²`
            : `~ ${polylineLengthMeters(measurePts, model.metersPerUnit).toFixed(2)} m`
          const msig = `${mx}:${my}:${text}`
          if (msig !== lastMeasureSig) {
            lastMeasureSig = msig
            setMeasureScreen({ x: mx, y: my, text })
          }
        } else if (lastMeasureSig !== '') {
          lastMeasureSig = ''
          setMeasureScreen(null)
        }
      }
    }

    tick()
    return () => window.cancelAnimationFrame(raf)
  }, [filteredStructures, showLabels, flyAlong, reduced, model.centerline, model.metersPerUnit, measurePts])

  const handleStageClick = (event: React.MouseEvent<HTMLDivElement>) => {
    const renderer = rendererRef.current
    const camera = cameraRef.current
    const mount = stageRef.current
    if (!renderer || !camera || !mount) return
    const rect = mount.getBoundingClientRect()
    const ndc = new THREE.Vector2(
      ((event.clientX - rect.left) / rect.width) * 2 - 1,
      -((event.clientY - rect.top) / rect.height) * 2 + 1,
    )
    const raycaster = new THREE.Raycaster()
    raycaster.setFromCamera(ndc, camera)

    if (measureMode) {
      const hits = raycaster.intersectObjects(surfacePickablesRef.current, true)
      if (hits.length > 0) {
        setMeasurePts(prev => [...prev.slice(-11), hits[0].point.clone()])
      }
      return
    }

    const hits = raycaster.intersectObjects(pickablesRef.current, true)
    if (hits.length > 0) {
      let obj: THREE.Object3D | null = hits[0].object
      while (obj && !obj.userData?.structureId) obj = obj.parent
      const id = obj?.userData?.structureId as string | undefined
      if (id) {
        setSelectedId(id)
        setPropertiesOpen(true)
        onSelectAsset?.(id)
      }
    }
  }

  const takeSnapshot = () => {
    const renderer = rendererRef.current
    const scene = sceneRef.current
    const camera = cameraRef.current
    if (!renderer || !scene || !camera) return
    renderer.render(scene, camera)
    const url = renderer.domElement.toDataURL('image/png')
    const link = document.createElement('a')
    link.href = url
    link.download = `${project.package || 'marg'}-corridor-3d.png`
    link.click()
  }

  const toggleItem = <T,>(list: T[], value: T, setter: (next: T[]) => void) => {
    setter(list.includes(value) ? list.filter(item => item !== value) : [...list, value])
  }

  if (webglError) {
    return <Empty>WebGL 3D rendering is unavailable on this browser. Use the Schematic or Interactive map view.</Empty>
  }

  const activeObs = activeStructure?.observations.filter(o => o.current) || []
  const spanFacts = activeStructure?.facts.filter(f => f.key === 'span_m') || []
  const widthFacts = activeStructure?.facts.filter(f => f.key === 'width_m') || []

  return (
    <div className="bim-shell">
      {sidebarOpen && (
        <aside className="bim-sidebar" aria-label="3D visualization filters">
          <div className="bim-sidebar-section">
            <div className="between">
              <h3>Color Visualization</h3>
              <button
                type="button"
                className="bim-clear"
                onClick={() => { setColorMode('status'); setSystemFilter([]); setKindFilter([]); setRoleFilter([]); setToneFilter([]) }}
              >
                CLEAR
              </button>
            </div>
            <label className="bim-select-label">
              <span className="sr-only">Color mode</span>
              <select value={colorMode} onChange={e => setColorMode(e.target.value as ColorMode)}>
                <option value="status">Audit Status</option>
                <option value="system">Chainage System</option>
                <option value="category">Structure Category</option>
              </select>
            </label>
            <ul className="bim-legend">
              {legendItems.map(item => (
                <li key={item.key}>
                  <button
                    type="button"
                    onClick={() => {
                      if (colorMode === 'status') toggleItem(toneFilter, item.key as AuditTone, setToneFilter)
                      else if (colorMode === 'system') toggleItem(systemFilter, item.key, setSystemFilter)
                      else toggleItem(kindFilter, item.key as StructureKind, setKindFilter)
                    }}
                  >
                    <i style={{ background: item.color }} />
                    <span>{item.label}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <div className="bim-sidebar-section">
            <h4>Chainage System</h4>
            <div className="bim-chips">
              {availableSystems.map(sys => (
                <button
                  key={sys}
                  type="button"
                  aria-pressed={systemFilter.includes(sys)}
                  onClick={() => toggleItem(systemFilter, sys, setSystemFilter)}
                >
                  {readable(sys)}
                </button>
              ))}
            </div>
          </div>

          <div className="bim-sidebar-section">
            <h4>Structure Category</h4>
            <div className="bim-chips">
              {availableKinds.map(kind => (
                <button
                  key={kind}
                  type="button"
                  aria-pressed={kindFilter.includes(kind)}
                  onClick={() => toggleItem(kindFilter, kind, setKindFilter)}
                >
                  {kind}
                </button>
              ))}
            </div>
          </div>

          <div className="bim-sidebar-section">
            <h4>Source Discipline</h4>
            <div className="bim-chips">
              {availableRoles.map(role => (
                <button
                  key={role}
                  type="button"
                  aria-pressed={roleFilter.includes(role)}
                  onClick={() => toggleItem(roleFilter, role, setRoleFilter)}
                >
                  {readable(role)}
                </button>
              ))}
            </div>
          </div>

          <div className="bim-sidebar-section">
            <h4>Audit State</h4>
            <div className="bim-chips">
              {(['fail', 'partial', 'pass', 'field'] as AuditTone[]).map(tone => (
                <button
                  key={tone}
                  type="button"
                  aria-pressed={toneFilter.includes(tone)}
                  onClick={() => toggleItem(toneFilter, tone, setToneFilter)}
                >
                  {TONE_LABELS[tone]}
                </button>
              ))}
            </div>
          </div>
        </aside>
      )}

      <div className="bim-viewport">
        <div
          ref={stageRef}
          className={`bim-canvas-host ${measureMode ? 'is-measuring' : ''}`}
          onClick={handleStageClick}
          role="img"
          aria-label="Interactive 3D highway corridor model"
        />

        {/* Top-left floating toggle pills */}
        <div className="bim-top-tools">
          <button
            type="button"
            className={`bim-icon-pill ${sidebarOpen ? 'is-active' : ''}`}
            title="Toggle color & filter panel"
            aria-label="Toggle color and filter panel"
            onClick={() => setSidebarOpen(v => !v)}
          >
            <SlidersHorizontal size={16} />
          </button>
          <button
            type="button"
            className="bim-icon-pill"
            title="Reset corridor view"
            aria-label="Reset corridor view"
            onClick={() => snapCamera('iso')}
          >
            <Filter size={16} />
          </button>
        </div>

        {/* Top-right view cube */}
        <div className="bim-cube" aria-label="Camera orientation presets">
          {(['iso', 'top', 'left', 'front'] as CameraPreset[]).map(view => (
            <button
              key={view}
              type="button"
              className={preset === view ? 'is-active' : ''}
              onClick={() => snapCamera(view)}
            >
              {view.toUpperCase()}
            </button>
          ))}
        </div>

        {/* Projected 3D callout labels */}
        {callouts.filter(c => c.visible).map(callout => (
          <button
            key={callout.id}
            type="button"
            className={`bim-callout tone-${callout.tone} ${activeStructure?.id === callout.id ? 'is-selected' : ''}`}
            style={{ left: `${callout.x}px`, top: `${callout.y}px` }}
            onClick={() => {
              setSelectedId(callout.id)
              setPropertiesOpen(true)
              onSelectAsset?.(callout.id)
            }}
          >
            <strong>{callout.label}</strong>
            <span>{callout.detail}</span>
          </button>
        ))}

        {/* Measurement readout badge */}
        {measureScreen && (
          <div className="bim-measure-pill" style={{ left: `${measureScreen.x}px`, top: `${measureScreen.y}px` }}>
            {measureScreen.text}
          </div>
        )}

        {/* Dark floating Properties inspector (matches reference image) */}
        {propertiesOpen && activeStructure && (
          <aside className="bim-properties" aria-label="Selected structure properties">
            <div className="bim-properties-head">
              <div>
                <strong>Properties</strong>
                <small>{activeStructure.label} · {activeStructure.kind}</small>
              </div>
              <button type="button" aria-label="Close properties" onClick={() => setPropertiesOpen(false)}>
                <X size={15} />
              </button>
            </div>
            <dl className="bim-properties-list">
              <div><dt>Asset ID</dt><dd>{activeStructure.label}</dd></div>
              <div><dt>Category</dt><dd>{activeStructure.kind}</dd></div>
              <div><dt>Chainage</dt><dd>{station(activeStructure.chainage)}</dd></div>
              <div><dt>Reference</dt><dd>{readable(activeStructure.system)}</dd></div>
              <div><dt>Audit State</dt><dd>{TONE_LABELS[activeStructure.tone]}</dd></div>
              <div>
                <dt>Span claims</dt>
                <dd>{spanFacts.length ? spanFacts.map(f => `${f.value ?? f.raw} ${f.unit || ''} (${readable(f.role)})`).join(' vs ') : 'Not recorded'}</dd>
              </div>
              <div>
                <dt>Width</dt>
                <dd>{widthFacts.length ? widthFacts.map(f => `${f.value ?? f.raw} ${f.unit || ''}`).join(', ') : 'Not recorded'}</dd>
              </div>
              <div><dt>Observations</dt><dd>{activeObs.length ? `${activeObs.length} active · ${activeObs[0].check.title}` : 'None active'}</dd></div>
              <div><dt>Field tasks</dt><dd>{activeStructure.tasks.length ? `${activeStructure.tasks.length} (${readable(activeStructure.tasks[0].state)})` : 'None assigned'}</dd></div>
              {activeStructure.point && (
                <div><dt>Coordinates</dt><dd>{activeStructure.point[1].toFixed(4)}, {activeStructure.point[0].toFixed(4)}</dd></div>
              )}
            </dl>
            <div className="bim-properties-links">
              <Link to={`${path}/observations?asset=${encodeURIComponent(activeStructure.id)}`}>
                <CheckCircle2 size={13} /> Observations
              </Link>
              <Link to={`${path}/data?asset=${encodeURIComponent(activeStructure.id)}`}>
                <Layers size={13} /> Claims
              </Link>
              {activeStructure.crossingId && (
                <Link to={`${path}/crossings?crossing=${encodeURIComponent(activeStructure.crossingId)}`}>
                  <GitCompareArrows size={13} /> Crossing
                </Link>
              )}
              {activeStructure.tasks[0] && (
                <Link to={`${path}/field?task=${encodeURIComponent(activeStructure.tasks[0].id)}`}>
                  <MapPin size={13} /> Field
                </Link>
              )}
            </div>
          </aside>
        )}

        {/* Measure mode helper */}
        {measureMode && (
          <div className="bim-measure-hint">
            <span>Click points on the 3D corridor to measure distance or polygon area.</span>
            {measurePts.length > 0 && (
              <button type="button" onClick={() => setMeasurePts([])}>Clear ({measurePts.length})</button>
            )}
          </div>
        )}

        {/* Bottom floating dark toolbar */}
        <div className="bim-toolbar" role="toolbar" aria-label="3D corridor tools">
          <button type="button" className={navMode === 'orbit' && !measureMode ? 'is-active' : ''} title="Orbit camera" onClick={() => { setNavMode('orbit'); setMeasureMode(false) }}>
            <Move3d size={16} />
          </button>
          <button type="button" className={navMode === 'pan' && !measureMode ? 'is-active' : ''} title="Pan camera" onClick={() => { setNavMode('pan'); setMeasureMode(false) }}>
            <Hand size={16} />
          </button>
          <button type="button" title="Fit corridor" onClick={() => snapCamera('iso')}>
            <Maximize2 size={16} />
          </button>
          <button type="button" className={flyAlong ? 'is-active' : ''} title="Auto-fly along alignment" onClick={() => setFlyAlong(v => !v)}>
            <Play size={16} />
          </button>
          <span className="bim-divider" />
          <button type="button" className={showTerrain ? 'is-active' : ''} title="Toggle terrain surface" onClick={() => setShowTerrain(v => !v)}>
            <Compass size={16} />
          </button>
          <button type="button" className={wireframe ? 'is-active' : ''} title="Toggle structural wireframe" onClick={() => setWireframe(v => !v)}>
            <Square size={16} />
          </button>
          <button type="button" className={showLabels ? 'is-active' : ''} title="Toggle 3D callout labels" onClick={() => setShowLabels(v => !v)}>
            <Eye size={16} />
          </button>
          <button type="button" className={measureMode ? 'is-active' : ''} title="Measure distance or area" onClick={() => setMeasureMode(v => !v)}>
            <Ruler size={16} />
          </button>
          <span className="bim-divider" />
          <button type="button" className={propertiesOpen ? 'is-active' : ''} title="Toggle properties inspector" onClick={() => setPropertiesOpen(v => !v)}>
            <Layers size={16} />
          </button>
          <button type="button" title="Download 3D snapshot" onClick={takeSnapshot}>
            <Camera size={16} />
          </button>
        </div>
      </div>
    </div>
  )
}
