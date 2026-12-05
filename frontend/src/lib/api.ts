import { createClient } from '@supabase/supabase-js'

const url = process.env.NEXT_PUBLIC_SUPABASE_URL
const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
const presentation = process.env.NEXT_PUBLIC_PRESENTATION_MODE === '1'
export const supabase = !presentation && url && key ? createClient(url, key) : null
const base = (process.env.NEXT_PUBLIC_API_URL || '').replace(/\/$/, '')

function localApiFallback() {
  if (base || typeof window === 'undefined') return ''
  const { hostname, port } = window.location
  if ((hostname === 'localhost' || hostname === '127.0.0.1') && port === '5173') {
    return `http://${hostname}:8000`
  }
  return ''
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) { super(message); this.status = status }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await raw(path, init)
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('text/html')) {
    throw new ApiError('Backend API is unreachable. Start the MARG API server on port 8000.', 503)
  }
  return response.json() as Promise<T>
}

export async function raw(path: string, init?: RequestInit) {
  const headers = new Headers(init?.headers)
  const session = (await supabase?.auth.getSession())?.data.session
  if (session) headers.set('Authorization', `Bearer ${session.access_token}`)
  const target = `${base}/api/v1${path}`
  let response: Response
  try {
    response = await fetch(target, { ...init, headers })
  } catch (error) {
    const fallback = localApiFallback()
    if (!fallback) throw error
    response = await fetch(`${fallback}/api/v1${path}`, { ...init, headers })
  }
  const contentType = response.headers.get('content-type') || ''
  const fallback = localApiFallback()
  if (fallback && (contentType.includes('text/html') || (!contentType.includes('application/json') && response.status >= 500))) {
    try {
      const direct = await fetch(`${fallback}/api/v1${path}`, { ...init, headers })
      response = direct
    } catch {
      // Keep original response if direct local API is also unreachable
    }
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new ApiError(typeof data?.detail === 'string' ? data.detail : data?.detail?.[0]?.msg || `Request failed (${response.status})`, response.status)
  }
  return response
}

export const post = (body: unknown): RequestInit => ({
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
})

function sendXhr(url: string, body: FormData, token: string | undefined, onProgress?: (fraction: number) => void) {
  return new Promise<{ status: number; contentType: string; text: string }>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', url)
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`)
    xhr.upload.onprogress = event => {
      if (event.lengthComputable && event.total > 0 && onProgress) {
        onProgress(Math.min(1, event.loaded / event.total))
      }
    }
    xhr.onload = () => resolve({
      status: xhr.status,
      contentType: xhr.getResponseHeader('content-type') || '',
      text: xhr.responseText || '',
    })
    xhr.onerror = () => reject(new Error('Network error while uploading DPR sources.'))
    xhr.send(body)
  })
}

export async function uploadForm<T>(path: string, body: FormData, onProgress?: (fraction: number) => void): Promise<T> {
  const session = (await supabase?.auth.getSession())?.data.session
  const token = session?.access_token
  const fallback = localApiFallback()
  let result: { status: number; contentType: string; text: string }
  try {
    result = await sendXhr(`${base}/api/v1${path}`, body, token, onProgress)
  } catch (error) {
    if (!fallback) throw error
    result = await sendXhr(`${fallback}/api/v1${path}`, body, token, onProgress)
  }
  if (fallback && (result.contentType.includes('text/html') || (!result.contentType.includes('application/json') && result.status >= 500))) {
    try {
      result = await sendXhr(`${fallback}/api/v1${path}`, body, token, onProgress)
    } catch {
      // Keep original response if fallback is unreachable
    }
  }
  if (result.contentType.includes('text/html')) {
    throw new ApiError('Backend API is unreachable. Start the MARG API server on port 8000.', 503)
  }
  let parsed: unknown = null
  try { parsed = result.text ? JSON.parse(result.text) : null } catch { parsed = null }
  if (result.status < 200 || result.status >= 300) {
    const data = parsed as { detail?: string | { msg?: string }[] } | null
    const message = typeof data?.detail === 'string'
      ? data.detail
      : Array.isArray(data?.detail) && data.detail[0]?.msg
        ? data.detail[0].msg
        : `Request failed (${result.status})`
    throw new ApiError(message, result.status)
  }
  return parsed as T
}

export async function download(path: string, name: string) {
  const response = await raw(path)
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 20_000)
}
