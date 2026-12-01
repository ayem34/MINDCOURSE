import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'

import AssistantChat from '../components/AssistantChat'
import { EmptyState, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'

/** Accès direct à l'assistant, matière par matière. */
export default function AssistantPage() {
  const subjects = useQuery({ queryKey: ['subjects'], queryFn: api.subjects })
  const [selected, setSelected] = useState<number | null>(null)
  const subjectId = selected ?? subjects.data?.[0]?.id ?? null
  const subject = useQuery({ queryKey: ['subject', subjectId], queryFn: () => api.subject(subjectId!), enabled: subjectId !== null })

  if (subjects.isLoading) return <Spinner />
  if (subjects.error) return <ErrorBox error={subjects.error} />
  if (!subjects.data?.length) {
    return (
      <EmptyState title="Aucune matière">
        <Link to="/matieres" className="text-indigo-700 hover:underline">Crée une matière</Link> et enregistre un cours pour interroger l'assistant.
      </EmptyState>
    )
  }
  return (
    <>
      <PageHeader
        title="Assistant"
        actions={
          <select value={subjectId ?? ''} onChange={(e) => setSelected(Number(e.target.value))} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
            {subjects.data.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        }
      />
      {subject.data ? <AssistantChat key={subject.data.id} subject={subject.data} /> : <Spinner />}
    </>
  )
}
