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

export const WEEKDAYS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']

/** Date courte relative : « Aujourd'hui », « Demain », « Hier », sinon « jeu. 12 déc. » */
export function formatDueDate(iso: string): string {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const day = new Date(`${iso}T00:00:00`)
  const diff = Math.round((day.getTime() - today.getTime()) / 86_400_000)
  if (diff === 0) return "Aujourd'hui"
  if (diff === 1) return 'Demain'
  if (diff === -1) return 'Hier'
  return day.toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short' })
}

/** "08:00:00" → "8 h", "08:30:00" → "8 h 30" */
export function formatHour(value: string): string {
  const [h, m] = value.split(':').map(Number)
  return m ? `${h} h ${String(m).padStart(2, '0')}` : `${h} h`
}

/** Date dans `days` jours au format AAAA-MM-JJ (heure locale) */
export function isoInDays(days: number): string {
  const day = new Date()
  day.setDate(day.getDate() + days)
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
}

/** Date du jour au format AAAA-MM-JJ (heure locale) */
export function todayIso(): string {
  return isoInDays(0)
}
