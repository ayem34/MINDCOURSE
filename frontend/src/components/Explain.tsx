import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'

import { api } from '../lib/api'
import { citationLabel, citationLink } from '../lib/citations'
import { formatDateTime } from '../lib/format'
import type { Citation, ExplainMode, Explanation } from '../lib/types'
import Modal from './Modal'
import NotesView from './NotesView'
import { Button, EmptyState, ErrorBox, Spinner, Textarea } from './ui'

const EXPLAIN_MODES: { id: ExplainMode; label: string }[] = [
  { id: 'simpler', label: 'Plus simplement' },
  { id: 'example', label: 'Avec un exemple' },
  { id: 'step_by_step', label: 'Pas à pas' },
]

const MODE_LABEL: Record<Explanation['mode'], string> = {
  simpler: 'Plus simplement',
  example: 'Avec un exemple',
  step_by_step: 'Pas à pas',
  confused: 'Passage « Pas compris »',
}

function useCitationSources(citations: Citation[]) {
  const navigate = useNavigate()
  const byRef = new Map(citations.map((c) => [c.ref, c]))
  return {
    citationLabel: (ref: string) => {
      const citation = byRef.get(ref)
      return citation ? citationLabel(citation) : undefined
    },
    onCitation: (ref: string) => {
      const citation = byRef.get(ref)
      const link = citation && citationLink(citation)
      if (link) navigate(link)
    },
  }
}

export function ExplanationCard({ explanation, onDelete }: { explanation: Explanation; onDelete?: () => void }) {
  const sources = useCitationSources(explanation.citations)
  return (
    <article className="space-y-2 rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-semibold uppercase tracking-wide text-amber-700">
          {MODE_LABEL[explanation.mode]} · {formatDateTime(explanation.created_at)}
        </p>
        {onDelete && (
          <button onClick={onDelete} className="text-sm text-slate-400 hover:text-slate-700" aria-label="Supprimer l'explication">✕</button>
        )}
      </div>
      <blockquote className="line-clamp-3 border-l-2 border-slate-200 pl-3 text-sm text-slate-500">{explanation.excerpt}</blockquote>
      <NotesView content={explanation.content} sources={sources} />
    </article>
  )
}

/** Fenêtre « Explique-moi » pour un passage des notes. */
export function ExplainDialog({ lectureId, excerpt, onClose }: { lectureId: number; excerpt: string; onClose: () => void }) {
  const queryClient = useQueryClient()
  const explain = useMutation({
    mutationFn: (mode: ExplainMode) => api.explain(lectureId, excerpt, mode),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['explanations', lectureId] }),
  })
  return (
    <Modal title="Explique-moi" onClose={onClose}>
      <div className="space-y-4">
        <blockquote className="line-clamp-4 border-l-2 border-slate-200 pl-3 text-sm text-slate-600">{excerpt}</blockquote>
        <div className="flex flex-wrap gap-2">
          {EXPLAIN_MODES.map((mode) => (
            <Button key={mode.id} variant={explain.variables === mode.id ? 'primary' : 'secondary'} onClick={() => explain.mutate(mode.id)} disabled={explain.isPending}>
              {mode.label}
            </Button>
          ))}
        </div>
        {explain.isPending && <Spinner label="L'IA prépare l'explication…" />}
        {explain.error && <ErrorBox error={explain.error} />}
        {explain.data && <ExplanationCard explanation={explain.data} />}
      </div>
    </Modal>
  )
}

/** Onglet « Explications » : passages non compris expliqués automatiquement + demandes libres. */
export function ExplanationsPanel({ lectureId }: { lectureId: number }) {
  const queryClient = useQueryClient()
  const [excerpt, setExcerpt] = useState('')
  const [dialog, setDialog] = useState<string | null>(null)
  const explanations = useQuery({ queryKey: ['explanations', lectureId], queryFn: () => api.explanations(lectureId) })
  const remove = useMutation({
    mutationFn: api.deleteExplanation,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['explanations', lectureId] }),
  })

  return (
    <div className="space-y-4">
      <div className="space-y-2 rounded-xl border border-slate-200 bg-white p-4">
        <p className="font-medium text-slate-900">Un passage à réexpliquer ?</p>
        <Textarea rows={3} value={excerpt} onChange={(e) => setExcerpt(e.target.value)} placeholder="Colle ou écris le passage (ex. « le test ADF »)…" />
        <Button onClick={() => setDialog(excerpt.trim())} disabled={excerpt.trim().length < 3}>Explique-moi</Button>
      </div>
      {explanations.isLoading && <Spinner />}
      {explanations.data?.length === 0 && (
        <EmptyState title="Aucune explication pour l'instant">
          Les passages marqués « Pas compris » pendant le cours sont expliqués automatiquement ici.
        </EmptyState>
      )}
      {explanations.data?.map((explanation) => (
        <ExplanationCard key={explanation.id} explanation={explanation} onDelete={() => remove.mutate(explanation.id)} />
      ))}
      {dialog && <ExplainDialog lectureId={lectureId} excerpt={dialog} onClose={() => setDialog(null)} />}
    </div>
  )
}
