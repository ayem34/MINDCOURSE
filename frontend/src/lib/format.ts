import type { LectureStatus } from './types'

export const LECTURE_STATUS: Record<LectureStatus, { label: string; tone: 'slate' | 'green' | 'amber' | 'red' | 'indigo' }> = {
  draft: { label: 'À enregistrer', tone: 'slate' },
  recording: { label: 'Enregistrement', tone: 'indigo' },
  processing: { label: 'En préparation', tone: 'amber' },
  ready: { label: 'Notes prêtes', tone: 'green' },
  failed: { label: 'Échec', tone: 'red' },
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

/** 125000 ms → "2:05" ; 3725000 ms → "1:02:05" */
export function formatDuration(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000))
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = String(total % 60).padStart(2, '0')
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${s}` : `${m}:${s}`
}
