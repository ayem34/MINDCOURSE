import { formatDuration } from './format'
import type { Citation } from './types'

/** Libellé court d'une source : « Séance 4 · 32:10 », « Tableau · séance 5 », « poly.pdf p.12 ». */
export function citationLabel(citation: Citation): string {
  if (citation.source_type === 'document') return `${citation.document_name ?? 'Document'} p.${citation.page}`
  const moment = citation.start_ms !== null ? ` · ${formatDuration(citation.start_ms)}` : ''
  const prefix = citation.source_type === 'photo' ? 'Tableau · séance' : 'Séance'
  return `${prefix} ${citation.lecture_number ?? '?'}${moment}`
}

/** Lien vers le passage cité (la page séance lit ?t= pour lancer l'audio au bon moment). */
export function citationLink(citation: Citation): string | null {
  if (citation.lecture_id === null) return null
  return citation.start_ms !== null ? `/seances/${citation.lecture_id}?t=${citation.start_ms}` : `/seances/${citation.lecture_id}`
}
