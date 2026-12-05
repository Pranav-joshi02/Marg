import { request } from './api'
import type { ProjectCard, Task } from '../types'

export interface Capture {
  user: string; project: string; task: string; id: string; file: File; captured: string; notes: string
  location?: { latitude: number; longitude: number; accuracy: number; timestamp: number }
}
export interface TaskCache {
  id: string; user: string; project: ProjectCard; tasks: Task[]
}

async function db() {
  return new Promise<IDBDatabase>((resolve, reject) => {
    const operation = indexedDB.open('marg-field', 2)
    operation.onupgradeneeded = () => {
      for (const name of ['captures', 'tasks']) {
        const store = operation.result.objectStoreNames.contains(name)
          ? operation.transaction!.objectStore(name)
          : operation.result.createObjectStore(name, { keyPath: 'id' })
        if (!store.indexNames.contains('user')) store.createIndex('user', 'user')
        if (name === 'captures' && !store.indexNames.contains('userProject')) {
          store.createIndex('userProject', ['user', 'project'])
        }
      }
    }
    operation.onsuccess = () => {
      const connection = operation.result
      connection.onversionchange = () => connection.close()
      resolve(connection)
    }
    operation.onerror = () => reject(operation.error)
  })
}

async function transaction<T>(name: 'captures' | 'tasks', mode: IDBTransactionMode, work: (store: IDBObjectStore) => IDBRequest<T>) {
  const connection = await db()
  try {
    return await new Promise<T>((resolve, reject) => {
      const tx = connection.transaction(name, mode)
      const operation = work(tx.objectStore(name))
      tx.oncomplete = () => resolve(operation.result)
      tx.onabort = () => reject(tx.error)
      tx.onerror = () => reject(tx.error)
    })
  } finally { connection.close() }
}

export const queue = (capture: Capture) => transaction('captures', 'readwrite', store => store.put(capture))
export const discard = (id: string) => transaction('captures', 'readwrite', store => store.delete(id))
export const queued = (user: string, project?: string) => transaction<Capture[]>('captures', 'readonly', store =>
  project === undefined ? store.index('user').getAll(user) : store.index('userProject').getAll([user, project]))
export const cacheTaskList = (value: TaskCache) => transaction('tasks', 'readwrite', store => store.put(value))
export const cachedTasks = (user: string) => transaction<TaskCache[]>('tasks', 'readonly', store => store.index('user').getAll(user))
export async function clearOffline() {
  await transaction('captures', 'readwrite', store => store.clear())
  await transaction('tasks', 'readwrite', store => store.clear())
}

export async function sendCapture(item: Capture) {
  const payload = new FormData()
  payload.set('file', item.file)
  payload.set('capture_id', item.id)
  payload.set('captured', item.captured)
  payload.set('consent', 'true')
  payload.set('notes', item.notes)
  if (item.location) {
    payload.set('located', new Date(item.location.timestamp).toISOString())
    payload.set('latitude', String(item.location.latitude))
    payload.set('longitude', String(item.location.longitude))
    payload.set('accuracy', String(item.location.accuracy))
  }
  return request(`/projects/${item.project}/field-tasks/${item.task}/evidence`, { method: 'POST', body: payload })
}
