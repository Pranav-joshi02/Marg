import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'

export default function SectionScene({ width, label }: { width: number; label: string }) {
  const container = useRef<HTMLDivElement>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const mount = container.current
    if (!mount) return
    let renderer: THREE.WebGLRenderer
    try { renderer = new THREE.WebGLRenderer({ antialias: true }) } catch { setError(true); return }
    const scene = new THREE.Scene()
    scene.background = new THREE.Color('#eaf3f4')
    const camera = new THREE.PerspectiveCamera(35, 1, .1, 150)
    camera.position.set(11, 9, 13)
    camera.lookAt(0, 0, 0)
    const geometry = new THREE.BoxGeometry(8, .35, 4)
    const material = new THREE.MeshStandardMaterial({ color: '#3f6481' })
    scene.add(new THREE.Mesh(geometry, material))
    const vertices = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-4, .35, 2.4), new THREE.Vector3(4, .35, 2.4)])
    const lineMaterial = new THREE.LineBasicMaterial({ color: '#087e83' })
    scene.add(new THREE.Line(vertices, lineMaterial))
    scene.add(new THREE.HemisphereLight(0xffffff, 0x778091, 2))
    mount.appendChild(renderer.domElement)
    const draw = () => {
      camera.aspect = mount.clientWidth / 230
      camera.updateProjectionMatrix()
      renderer.setSize(mount.clientWidth, 230)
      renderer.render(scene, camera)
    }
    const observer = new ResizeObserver(draw)
    observer.observe(mount); draw()
    return () => { observer.disconnect(); renderer.dispose(); geometry.dispose(); material.dispose(); vertices.dispose(); lineMaterial.dispose(); renderer.domElement.remove() }
  }, [])
  return <figure className="section-scene"><div ref={container} aria-hidden="true" /><figcaption>{label} · Source width {width} m · {error ? '3D rendering unavailable' : 'Illustrative geometry'}</figcaption></figure>
}
