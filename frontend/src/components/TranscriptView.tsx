import { useQuery } from '@tanstack/react-query'
import { useMemo, useState } from 'react'

import { api } from '../lib/api'
import { formatDuration } from '../lib/format'
import { EmptyState, Input, Spinner } from './ui'

/** Transcription brute (jamais modifiée), avec recherche et lecture à partir de chaque passage. */
export default function TranscriptView({ lectureId, onTime }: { lectureId: number; onTime: (ms: number) => void }) {
  const transcript = useQuery({ queryKey: ['transcript', lectureId], queryFn: () => api.transcript(lectureId) })
  const [search, setSearch] = useState('')
  const segments = useMemo(() => {
    const term = search.trim().toLowerCase()
    return (transcript.data ?? []).filter((s) => !term || s.text.toLowerCase().includes(term))
  }, [transcript.data, search])

  if (transcript.isLoading) return <Spinner />
  if (!transcript.data?.length) return <EmptyState title="Pas encore de transcription" />

  return (
    <div className="space-y-3">
      <Input placeholder="Chercher un mot dans la transcription…" value={search} onChange={(e) => setSearch(e.target.value)} />
      <p className="text-xs text-slate-500">
        Texte tel que reconnu par l'IA, jamais retouché. Clique sur l'heure pour réécouter le passage exact.
      </p>
      <ol className="space-y-2 rounded-xl border border-slate-200 bg-white p-4">
        {segments.map((segment) => (
          <li key={segment.id} className="flex gap-3">
            <button onClick={() => onTime(segment.start_ms)} className="shrink-0 font-mono text-xs text-indigo-700 hover:underline">
              {formatDuration(segment.start_ms)}
            </button>
            <p className="text-sm text-slate-800">{segment.text}</p>
          </li>
        ))}
      </ol>
    </div>
  )
}
