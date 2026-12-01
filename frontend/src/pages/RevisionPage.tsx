import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import FlashcardSession from '../components/FlashcardSession'
import RevisionPanel from '../components/RevisionPanel'
import { Button, EmptyState, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'

/** Révision : toutes les cartes du jour, puis les outils matière par matière. */
export default function RevisionPage() {
  const due = useQuery({ queryKey: ['dueCards', 'all'], queryFn: () => api.dueCards() })
  const subjects = useQuery({ queryKey: ['subjects'], queryFn: api.subjects })
  const [reviewing, setReviewing] = useState(false)
  const [selected, setSelected] = useState<number | null>(null)
  const subjectId = selected ?? subjects.data?.[0]?.id ?? null
  const subject = useQuery({ queryKey: ['subject', subjectId], queryFn: () => api.subject(subjectId!), enabled: subjectId !== null })

  if (subjects.isLoading) return <Spinner />
  if (subjects.error) return <ErrorBox error={subjects.error} />
  if (!subjects.data?.length) return <EmptyState title="Aucune matière">Crée une matière et enregistre un cours pour commencer à réviser.</EmptyState>

  return (
    <div className="space-y-6">
      <PageHeader title="Révision" />
      {reviewing && due.data ? (
        <div className="space-y-2">
          <FlashcardSession key={due.dataUpdatedAt} cards={due.data} />
          <Button variant="ghost" onClick={() => setReviewing(false)}>Arrêter</Button>
        </div>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-indigo-700 p-5 text-white">
          <div>
            <p className="text-sm text-indigo-200">Toutes matières</p>
            <p className="text-xl font-semibold">{due.data?.length ?? 0} carte(s) à revoir aujourd'hui</p>
          </div>
          <Button variant="secondary" onClick={() => setReviewing(true)} disabled={!due.data?.length}>Commencer</Button>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm text-slate-600">Matière :</span>
        <select value={subjectId ?? ''} onChange={(e) => setSelected(Number(e.target.value))} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
          {subjects.data.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
      </div>
      {subject.data ? <RevisionPanel key={subject.data.id} subject={subject.data} /> : <Spinner />}
    </div>
  )
}
