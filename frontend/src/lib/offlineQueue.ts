// File d'envoi hors ligne.
//
// Tout ce qui est capté pendant le cours (tranches audio, marqueurs, photos,
// fin d'enregistrement) est d'abord rangé dans le navigateur (IndexedDB),
// puis envoyé au serveur dans l'ordre, dès que la connexion le permet.
// Fermer l'onglet ou perdre le réseau ne fait donc rien perdre.

import { openDB, type DBSchema, type IDBPDatabase } from 'idb'

import { ApiError, request } from './api'

export type QueueItem =
  | { id?: number; lectureId: number; kind: 'chunk'; sequence: number; startedAtMs: number; durationMs: number; blob: Blob; createdAt: number }
  | { id?: number; lectureId: number; kind: 'marker'; markerKind: 'important' | 'confused'; offsetMs: number; createdAt: number }
  | { id?: number; lectureId: number; kind: 'photo'; offsetMs: number | null; blob: Blob; createdAt: number }
  | { id?: number; lectureId: number; kind: 'finish'; createdAt: number }

interface QueueDB extends DBSchema {
  queue: { key: number; value: QueueItem; indexes: { byLecture: number } }
}

let dbPromise: Promise<IDBPDatabase<QueueDB>> | null = null
function db() {
  dbPromise ??= openDB<QueueDB>('mindcourse', 1, {
    upgrade(database) {
      const store = database.createObjectStore('queue', { keyPath: 'id', autoIncrement: true })
      store.createIndex('byLecture', 'lectureId')
    },
  })
  return dbPromise
}

const listeners = new Set<() => void>()
function notify() {
  listeners.forEach((listener) => listener())
}

export function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export async function enqueue(item: QueueItem): Promise<void> {
  await (await db()).add('queue', { ...item, createdAt: Date.now() })
  notify()
  void flush()
}

export async function pendingFor(lectureId: number): Promise<QueueItem[]> {
  return (await db()).getAllFromIndex('queue', 'byLecture', lectureId)
}

export async function pendingCount(): Promise<number> {
  return (await db()).count('queue')
}

function extensionFor(type: string): string {
  if (type.includes('mp4')) return 'm4a'
  if (type.includes('ogg')) return 'ogg'
  if (type.includes('png')) return 'png'
  if (type.includes('jpeg') || type.includes('jpg')) return 'jpg'
  if (type.includes('webp')) return 'webp'
  return 'webm'
}

async function send(item: QueueItem): Promise<void> {
  switch (item.kind) {
    case 'chunk': {
      const form = new FormData()
      form.append('sequence', String(item.sequence))
      form.append('started_at_ms', String(item.startedAtMs))
      form.append('duration_ms', String(item.durationMs))
      form.append('file', item.blob, `tranche-${item.sequence}.${extensionFor(item.blob.type)}`)
      await request(`/lectures/${item.lectureId}/chunks`, { method: 'POST', form })
      return
    }
    case 'marker':
      await request(`/lectures/${item.lectureId}/markers`, {
        method: 'POST',
        body: { kind: item.markerKind, offset_ms: Math.round(item.offsetMs) },
      })
      return
    case 'photo': {
      const form = new FormData()
      if (item.offsetMs !== null) form.append('offset_ms', String(Math.round(item.offsetMs)))
      form.append('file', item.blob, `photo.${extensionFor(item.blob.type)}`)
      await request(`/lectures/${item.lectureId}/photos`, { method: 'POST', form })
      return
    }
    case 'finish':
      await request(`/lectures/${item.lectureId}/finish`, { method: 'POST' })
      return
  }
}

let flushing: Promise<void> | null = null

/** Envoie les éléments en attente, dans l'ordre. S'arrête à la première coupure réseau. */
export function flush(): Promise<void> {
  flushing ??= (async () => {
    try {
      const database = await db()
      for (;;) {
        if (!navigator.onLine) return
        const cursor = await database.transaction('queue').store.openCursor()
        if (!cursor) return
        const item = cursor.value
        try {
          await send(item)
        } catch (error) {
          // Erreur définitive du serveur (séance supprimée, fichier refusé…) : on abandonne
          // cet élément pour ne pas bloquer la file. Erreur réseau ou serveur indisponible :
          // on garde l'élément et on réessaiera plus tard.
          const definitive = error instanceof ApiError && error.status >= 400 && error.status < 500 && error.status !== 401 && error.status !== 408 && error.status !== 429
          if (!definitive) return
          console.warn('Élément abandonné dans la file d’envoi', item.kind, error)
        }
        await database.delete('queue', item.id!)
        notify()
      }
    } finally {
      flushing = null
    }
  })()
  return flushing
}

let started = false
/** À appeler une fois au démarrage : relance l'envoi au retour du réseau et régulièrement. */
export function startBackgroundSync() {
  if (started) return
  started = true
  window.addEventListener('online', () => void flush())
  setInterval(() => void flush(), 15_000)
  void flush()
}
