import { Map, NavigationControl, type StyleSpecification } from 'maplibre-gl'
import { MapboxOverlay } from '@deck.gl/mapbox'
import { ScatterplotLayer } from '@deck.gl/layers'
import type { FeatureCollection } from 'geojson'
import { useEffect, useRef, useState } from 'react'
import 'maplibre-gl/dist/maplibre-gl.css'
import type { Asset, Project } from '../types'
import { Empty } from '../app'

type LocatedAsset = Asset & { point: [number, number] }

export default function MapView({ project, selected, onSelect }: { project: Project; selected?: string; onSelect: (id: string) => void }) {
  const container = useRef<HTMLDivElement>(null)
  const selection = useRef(onSelect)
  const overlay = useRef<MapboxOverlay | null>(null)
  const [error, setError] = useState('')
  selection.current = onSelect
  const points = (project.assets || []).filter((asset): asset is LocatedAsset => Boolean(asset.point))
  const hasGeometry = Boolean(project.geojson?.features.length || points.length)
  const paint = (assets: LocatedAsset[], id?: string) => new ScatterplotLayer<LocatedAsset>({
    id: 'source-assets', data: assets, getPosition: asset => asset.point, radiusUnits: 'pixels', getRadius: asset => asset.id === id ? 10 : 7,
    getFillColor: asset => asset.id === id ? [255, 175, 99] : [61, 223, 208], stroked: true, getLineColor: [12, 49, 64], lineWidthMinPixels: 2,
    pickable: true, onClick: ({ object }) => { if (object) selection.current(object.id) }, updateTriggers: { getRadius: id, getFillColor: id },
  })
  useEffect(() => {
    if (!container.current || !hasGeometry) return
    let map: Map | undefined
    setError('')
    try {
      const style: StyleSpecification = { version: 8, sources: {}, layers: [{ id: 'background', type: 'background', paint: { 'background-color': '#153748' } }] }
      map = new Map({ container: container.current, style, center: points[0]?.point || [0, 0], zoom: 10, attributionControl: false })
      map.addControl(new NavigationControl({ showCompass: true }), 'top-right')
      overlay.current = new MapboxOverlay({ layers: [paint(points, selected)], getTooltip: ({ object }) => object?.label || null })
      map.addControl(overlay.current)
      const activeMap = map
      map.on('load', () => {
        if (project.geojson) {
          activeMap.addSource('alignment', { type: 'geojson', data: project.geojson as FeatureCollection })
          activeMap.addLayer({ id: 'source-points', source: 'alignment', type: 'circle', filter: ['==', ['geometry-type'], 'Point'], paint: { 'circle-color': '#eaf5ff', 'circle-radius': 4 } })
          activeMap.addLayer({ id: 'alignment', source: 'alignment', type: 'line', paint: { 'line-color': '#54e5d5', 'line-width': 3 } })
        }
        const coords: [number, number][] = [...points.map(asset => asset.point)]
        for (const feature of project.geojson?.features || []) {
          const value = feature.geometry?.coordinates
          const visit = (entry: unknown) => {
            if (!Array.isArray(entry)) return
            if (typeof entry[0] === 'number' && typeof entry[1] === 'number') coords.push([entry[0], entry[1]])
            else entry.forEach(visit)
          }
          visit(value)
        }
        if (coords.length) {
          const bounds = coords.reduce(([w, s, e, n], [x, y]) => [Math.min(w, x), Math.min(s, y), Math.max(e, x), Math.max(n, y)], [Infinity, Infinity, -Infinity, -Infinity])
          activeMap.fitBounds([[bounds[0], bounds[1]], [bounds[2], bounds[3]]], { padding: 48, maxZoom: 14, duration: 0 })
        }
      })
      map.on('error', () => setError('The interactive map encountered a rendering error.'))
    } catch {
      setError('Interactive graphics are unavailable. Use the corridor schematic and asset selector.')
    }
    return () => { map?.remove(); overlay.current = null }
  }, [project, hasGeometry])
  useEffect(() => { overlay.current?.setProps({ layers: [paint(points, selected)] }) }, [project, selected])
  return !hasGeometry ? <Empty>No geographic coordinates were supplied.</Empty> : <>{error && <p className="notice error" role="alert">{error}</p>}<div ref={container} className="interactive-map" aria-label="Interactive corridor map" /></>
}
