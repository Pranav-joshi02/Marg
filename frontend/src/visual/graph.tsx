import cytoscape, { type ElementDefinition } from 'cytoscape'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Button } from '../components/ui/button'
import type { Asset, Observation } from '../types'

export default function Graph({ asset, observations }: { asset: Asset; observations: Observation[] }) {
  const container = useRef<HTMLDivElement>(null)
  const [page, setPage] = useState(0)
  const pages = Math.max(1, Math.ceil(observations.length / 20))
  const current = Math.min(page, pages - 1)
  const visible = useMemo(() => observations.slice(current * 20, (current + 1) * 20), [observations, current])
  useEffect(() => {
    if (!container.current) return
    const elements: ElementDefinition[] = [{ data: { id: 'asset', label: asset.label, type: 'asset' } }]
    const added = new Set()
    for (const observation of visible) {
      elements.push({ data: { id: observation.id, label: observation.check.title, type: 'finding' } }, { data: { source: 'asset', target: observation.id } })
      for (const fact of observation.check.inputs) {
        if (!added.has(fact.source)) {
          elements.push({ data: { id: fact.source, label: fact.source_name, type: 'source' } })
          added.add(fact.source)
        }
        elements.push({ data: { source: observation.id, target: fact.source } })
      }
    }
    const graph = cytoscape({ container: container.current, elements, layout: { name: 'breadthfirst', directed: true, padding: 30 },
      style: [
        { selector: 'node', style: { label: 'data(label)', 'font-size': 11, 'text-wrap': 'wrap', 'text-max-width': '140px', 'text-valign': 'bottom', 'text-margin-y': 4, 'background-color': '#087e83' } },
        { selector: 'node[type = "finding"]', style: { 'background-color': '#d97838' } },
        { selector: 'node[type = "source"]', style: { 'background-color': '#506f9c' } },
        { selector: 'edge', style: { 'line-color': '#99b0bf', width: 1.5, 'curve-style': 'bezier', 'target-arrow-shape': 'triangle', 'target-arrow-color': '#99b0bf' } },
      ],
    })
    return () => graph.destroy()
  }, [asset, visible])
  return <><div className="graph" ref={container} aria-label="Graph of the selected asset, observations and evidence" role="img" />
    {pages > 1 && <div className="panel-footer pagination"><Button disabled={!current} onClick={() => setPage(current - 1)}>Previous</Button><span>Findings {current * 20 + 1}–{current * 20 + visible.length} of {observations.length}</span><Button disabled={current + 1 >= pages} onClick={() => setPage(current + 1)}>Next</Button></div>}
    <ul className="panel-footer">{observations.length ? visible.map(item => <li key={item.id}>{item.check.title} · {[...new Set(item.check.inputs.map(fact => fact.source_name))].join(', ')}</li>) : <li>{asset.label} has no linked observations.</li>}</ul></>
}
