import { useEffect, useRef } from 'react'
import * as echarts from 'echarts/core'
import { ScatterChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent, AriaComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([ScatterChart, GridComponent, LegendComponent, TooltipComponent, AriaComponent, CanvasRenderer])

type Point = { x: number; y: number; label: string; group: string }

export default function Chart({ points, unit, reduced }: { points: Point[]; unit: string; reduced: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!ref.current) return
    const chart = echarts.init(ref.current)
    const groups = [...new Set(points.map(point => point.group))]
    chart.setOption({ animation: !reduced && !matchMedia('(prefers-reduced-motion: reduce)').matches,
      color: ['#087e83', '#e97938', '#4169a1', '#7b56a6'], aria: { enabled: true },
      legend: { bottom: 10 }, grid: { left: 60, right: 40, top: 24, bottom: 58, containLabel: true },
      tooltip: { trigger: 'item', renderMode: 'richText' }, xAxis: { type: 'value', name: 'km', scale: true },
      yAxis: { type: 'value', name: unit, scale: true },
      series: groups.map(group => ({ type: 'scatter', name: group, symbolSize: 12,
        data: points.filter(point => point.group === group).map(point => ({ name: point.label, value: [point.x, point.y] })) })),
    })
    const observer = new ResizeObserver(() => chart.resize()); observer.observe(ref.current)
    return () => { observer.disconnect(); chart.dispose() }
  }, [points, unit, reduced])
  return <div className="chart" ref={ref} role="img" aria-label="Geometry claims by chainage and source role" />
}
