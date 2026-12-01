import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'

import { api } from '../lib/api'
import { formatDateTime, isoInDays } from '../lib/format'
import type { Subject } from '../lib/types'
import FlashcardSession from './FlashcardSession'
import NotesView from './NotesView'
import QuizRunner from './QuizRunner'
import { Badge, Button, Card, EmptyState, ErrorBox, Input, Spinner, Textarea } from './ui'

function ProgressCard({ subjectId }: { subjectId: number }) {
  const progress = useQuery({ queryKey: ['progress', subjectId], queryFn: () => api.progress(subjectId) })
  if (!progress.data) return null
  const p = progress.data
  return (
    <Card className="grid gap-4 sm:grid-cols-3">
      <div>
        <p className="text-sm text-slate-500">Quiz</p>
        <p className="text-2xl font-semibold text-slate-900">{p.average_percent === null ? '—' : `${p.average_percent} %`}</p>
        <p className="text-xs text-slate-500">moyenne sur {p.quiz_count} quiz</p>
        {p.recent_scores.length > 1 && (
          <div className="mt-2 flex h-8 items-end gap-1" aria-label="Derniers scores">
            {p.recent_scores.map((score, i) => (
              <div key={i} className="w-2 rounded-sm bg-indigo-500" style={{ height: `${Math.max(8, score)}%` }} title={`${score} %`} />
            ))}
          </div>
        )}
      </div>
      <div>
        <p className="text-sm text-slate-500">Flashcards</p>
        <p className="text-2xl font-semibold text-slate-900">{p.cards_due}</p>
        <p className="text-xs text-slate-500">à revoir · {p.cards_mastered} maîtrisée(s) sur {p.cards_total}</p>
      </div>
      <div>
        <p className="text-sm text-slate-500">Notions à retravailler</p>
        {p.weak_notions.length ? (
          <div className="mt-1 flex flex-wrap gap-1">
            {p.weak_notions.map((w) => <Badge key={w.notion} tone="red">{w.notion}</Badge>)}
          </div>
        ) : (
          <p className="text-xs text-slate-500">Fais un quiz pour les repérer.</p>
        )}
      </div>
    </Card>
  )
}

function CardsSection({ subjectId }: { subjectId: number }) {
  const queryClient = useQueryClient()
  const due = useQuery({ queryKey: ['dueCards', subjectId], queryFn: () => api.dueCards(subjectId) })
  const [reviewing, setReviewing] = useState(false)
  const [front, setFront] = useState('')
  const [back, setBack] = useState('')
  const create = useMutation({
    mutationFn: () => api.createCard(subjectId, front, back),
    onSuccess: () => {
      setFront('')
      setBack('')
      for (const key of ['dueCards', 'progress']) void queryClient.invalidateQueries({ queryKey: [key] })
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (front.trim() && back.trim()) create.mutate()
  }

  if (reviewing && due.data) {
    return (
      <div className="space-y-2">
        <FlashcardSession key={due.dataUpdatedAt} cards={due.data} />
        <Button variant="ghost" onClick={() => setReviewing(false)}>Arrêter</Button>
      </div>
    )
  }
  return (
    <Card className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium text-slate-900">Flashcards</p>
        <Button onClick={() => setReviewing(true)} disabled={!due.data?.length}>
          Réviser {due.data?.length ? `(${due.data.length})` : ''}
        </Button>
      </div>
      <p className="text-sm text-slate-600">Des cartes sont créées après chaque cours. Les révisions s'espacent quand tu connais bien une carte.</p>
      <details>
        <summary className="cursor-pointer text-sm text-indigo-700">Créer une carte</summary>
        <form onSubmit={submit} className="mt-2 space-y-2">
          <Input value={front} onChange={(e) => setFront(e.target.value)} placeholder="Question (recto)" aria-label="Recto" />
          <Textarea rows={2} value={back} onChange={(e) => setBack(e.target.value)} placeholder="Réponse (verso) — formules en $...$" aria-label="Verso" />
          {create.error && <ErrorBox error={create.error} />}
          <Button type="submit" disabled={!front.trim() || !back.trim() || create.isPending}>Ajouter</Button>
        </form>
      </details>
    </Card>
  )
}

function SheetSection({ subjectId }: { subjectId: number }) {
  const queryClient = useQueryClient()
  const sheet = useQuery({ queryKey: ['sheet', subjectId], queryFn: () => api.sheet(subjectId), retry: false })
  const generate = useMutation({
    mutationFn: () => api.generateSheet(subjectId),
    onSuccess: (data) => queryClient.setQueryData(['sheet', subjectId], data),
  })
  return (
    <Card className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-medium text-slate-900">Fiche de synthèse</p>
          {sheet.data && <p className="text-xs text-slate-500">{sheet.data.lecture_count} séance(s) · {formatDateTime(sheet.data.created_at)}</p>}
        </div>
        <Button variant="secondary" onClick={() => generate.mutate()} disabled={generate.isPending}>
          {generate.isPending ? 'Rédaction…' : sheet.data ? 'Mettre à jour' : 'Rédiger la fiche'}
        </Button>
      </div>
      {generate.error && <ErrorBox error={generate.error} />}
      {sheet.data && (
        <details open>
          <summary className="cursor-pointer text-sm text-indigo-700">Afficher / masquer</summary>
          <div className="mt-3"><NotesView content={sheet.data.content} /></div>
        </details>
      )}
    </Card>
  )
}

function PlanSection({ subjectId }: { subjectId: number }) {
  const queryClient = useQueryClient()
  const [date, setDate] = useState(isoInDays(14))
  const [title, setTitle] = useState('Examen')
  const plan = useMutation({
    mutationFn: () => api.revisionPlan(subjectId, date, title),
    onSuccess: () => {
      for (const key of ['tasks', 'today']) void queryClient.invalidateQueries({ queryKey: [key] })
    },
  })
  return (
    <Card className="space-y-3">
      <p className="font-medium text-slate-900">Plan de révision avant un examen</p>
      <p className="text-sm text-slate-600">Les séances à revoir sont réparties jusqu'à l'avant-veille ; la veille, un quiz complet.</p>
      <div className="flex flex-wrap items-end gap-2">
        <Input value={title} onChange={(e) => setTitle(e.target.value)} aria-label="Nom de l'examen" />
        <input type="date" value={date} min={isoInDays(1)} onChange={(e) => setDate(e.target.value)} className="rounded-lg border border-slate-300 px-2 py-2" aria-label="Date de l'examen" />
        <Button onClick={() => plan.mutate()} disabled={plan.isPending}>Créer le plan</Button>
      </div>
      {plan.error && <ErrorBox error={plan.error} />}
      {plan.data && <p className="text-sm text-emerald-800">{plan.data.length} tâches ajoutées : retrouve-les dans Tâches et Aujourd'hui.</p>}
    </Card>
  )
}

/** Onglet « Révision » d'une matière. */
export default function RevisionPanel({ subject }: { subject: Subject }) {
  const lectures = useQuery({ queryKey: ['lectures', subject.id], queryFn: () => api.lectures(subject.id) })
  if (lectures.isLoading) return <Spinner />
  if (!lectures.data?.some((l) => l.status === 'ready')) {
    return <EmptyState title="Rien à réviser pour l'instant">Les outils de révision s'activent dès qu'un cours a ses notes rédigées.</EmptyState>
  }
  return (
    <div className="space-y-4">
      <ProgressCard subjectId={subject.id} />
      <CardsSection subjectId={subject.id} />
      <QuizRunner subject={subject} />
      <SheetSection subjectId={subject.id} />
      <PlanSection subjectId={subject.id} />
    </div>
  )
}
