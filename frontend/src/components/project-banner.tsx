import { useEffect, useState } from 'react'
import { raw } from '../lib/api'

export interface BannerPreset {
  path: string
  label: string
  surface: string
}

export const BANNER_PRESETS: BannerPreset[] = [
  { path: '/banners/civil-dome.svg', label: 'Civil Dome', surface: 'linear-gradient(135deg, #e7f6fe 0%, #f5fbff 100%)' },
  { path: '/banners/crane-mixer.svg', label: 'Crane & Mixer', surface: 'linear-gradient(135deg, #f3f3ff 0%, #fff7fa 100%)' },
  { path: '/banners/engineering-desk.svg', label: 'Engineering Desk', surface: 'linear-gradient(135deg, #e7f8fa 0%, #f5fcfd 100%)' },
  { path: '/banners/skyline-airlift.svg', label: 'Skyline Airlift', surface: 'linear-gradient(135deg, #fbf7ee 0%, #fffdf8 100%)' },
  { path: '/banners/blueprint-site.svg', label: 'Blueprint Site', surface: 'linear-gradient(135deg, #edf5ff 0%, #f8fbff 100%)' },
  { path: '/banners/drafting-tools.svg', label: 'Drafting Tools', surface: 'linear-gradient(135deg, #f3f6f9 0%, #ffffff 100%)' },
]

export function fallbackBanner(projectId: string): string {
  let hash = 0
  for (let i = 0; i < projectId.length; i++) {
    hash = (hash * 31 + projectId.charCodeAt(i)) >>> 0
  }
  return BANNER_PRESETS[hash % BANNER_PRESETS.length].path
}

export function resolveBanner(projectId: string, banner?: string): string {
  return banner && banner.trim() ? banner : fallbackBanner(projectId)
}

export function bannerSurface(projectId: string, banner?: string): string {
  const resolved = resolveBanner(projectId, banner)
  return BANNER_PRESETS.find(item => item.path === resolved)?.surface
    || 'linear-gradient(135deg, #eaf5f7 0%, #f8fbfd 100%)'
}

export function ProjectBannerArt({
  projectId,
  banner,
  alt,
  className = '',
}: {
  projectId: string
  banner?: string
  alt: string
  className?: string
}) {
  const resolved = resolveBanner(projectId, banner)
  const isCustomApi = resolved.startsWith('/projects/')
  const [objectUrl, setObjectUrl] = useState('')

  useEffect(() => {
    if (!isCustomApi) {
      setObjectUrl('')
      return
    }
    const controller = new AbortController()
    let created = ''
    raw(resolved, { signal: controller.signal })
      .then(response => response.blob())
      .then(blob => {
        if (!controller.signal.aborted) {
          created = URL.createObjectURL(blob)
          setObjectUrl(created)
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setObjectUrl('')
      })
    return () => {
      controller.abort()
      if (created) URL.revokeObjectURL(created)
    }
  }, [isCustomApi, resolved])

  const src = isCustomApi ? (objectUrl || fallbackBanner(projectId)) : resolved
  return <img src={src} alt={alt} className={className} loading="lazy" />
}
