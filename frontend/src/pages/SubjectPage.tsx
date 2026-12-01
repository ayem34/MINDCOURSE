import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import AssistantChat from '../components/AssistantChat'
import DocumentsPanel from '../components/DocumentsPanel'
import GlossaryPanel from '../components/GlossaryPanel'
import PlanEditor from '../components/PlanEditor'
import RevisionPanel from '../components/RevisionPanel'
import { Badge, Button, EmptyState, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api, downloadFile } from '../lib/api'
import { LECTURE_STATUS, formatDate } from '../lib/format'
import type { Subject } from '../lib/types'

type Tab = { id: string; label: string; render: (subject: Subject) => ReactNode }

function LecturesTab({ subject }: { subject: Subject }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const lectures = useQuery({ queryKey: ['lectures', subject.id], queryFn: () => api.lectures(subject.id) })
  const create = useMutation({
    mutationFn: () => api.createLecture(subject.id),
    onSuccess: (lecture) => {
      queryClient.invalidateQueries({ queryKey: ['lectures', subject.id] })
      navigate(`/seances/${lecture.id}`)
    },
  })
  const chapterTitle = (id: number | null) => subject.chapters.find((c) => c.id === id)?.title

  return (
    <div className="space-y-4">
      <Button onClick={() => create.mutate()} disabled={create.isPending}>Nouvelle séance</Button>
      {create.error && <ErrorBox error={create.error} />}
      {lectures.isLoading && <Spinner />}
      {lectures.error && <ErrorBox error={lectures.error} />}
      {lectures.data?.length === 0 && <EmptyState title="Aucune séance">Crée une séance au début de ton prochain cours.</EmptyState>}
      <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
        {lectures.data?.map((lecture) => (
          <li key={lecture.id}>
            <Link to={`/seances/${lecture.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-slate-50">
              <div>
                <p className="font-medium text-slate-900">{lecture.title}</p>
                <p className="text-sm text-slate-500">
                  {formatDate(lecture.held_on)}
                  {chapterTitle(lecture.chapter_id) && ` · ${chapterTitle(lecture.chapter_id)}`}
                </p>
              </div>
              <Badge tone={LECTURE_STATUS[lecture.status].tone}>{LECTURE_STATUS[lecture.status].label}</Badge>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}

const SUBJECT_TABS: Tab[] = [
  { id: 'seances', label: 'Séances', render: (s) => <LecturesTab subject={s} /> },
  { id: 'assistant', label: 'Assistant', render: (s) => <AssistantChat key={s.id} subject={s} /> },
  { id: 'revision', label: 'Révision', render: (s) => <RevisionPanel key={s.id} subject={s} /> },
  { id: 'documents', label: 'Documents', render: (s) => <DocumentsPanel subjectId={s.id} /> },
  { id: 'glossaire', label: 'Glossaire', render: (s) => <GlossaryPanel subjectId={s.id} /> },
  { id: 'plan', label: 'Plan du cours', render: (s) => <PlanEditor key={s.chapters.map((c) => c.id).join()} subjectId={s.id} chapters={s.chapters} /> },
]

export default function SubjectPage() {
  const subjectId = Number(useParams().subjectId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [tab, setTab] = useState(SUBJECT_TABS[0].id)
  const subject = useQuery({ queryKey: ['subject', subjectId], queryFn: () => api.subject(subjectId) })

  const exportWord = useMutation({ mutationFn: () => downloadFile(`/subjects/${subjectId}/export.docx`, 'cours.docx') })
  const remove = useMutation({
    mutationFn: () => api.deleteSubject(subjectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      navigate('/matieres')
    },
  })

  if (subject.isLoading) return <Spinner />
  if (subject.error) return <ErrorBox error={subject.error} />
  if (!subject.data) return null
  const current = SUBJECT_TABS.find((t) => t.id === tab) ?? SUBJECT_TABS[0]

  return (
    <>
      <PageHeader
        title={subject.data.name}
        subtitle={subject.data.teacher ?? undefined}
        actions={
          <>
            <Button variant="secondary" onClick={() => exportWord.mutate()} disabled={exportWord.isPending} title="Toutes les séances rédigées, dans un seul document Word">
              {exportWord.isPending ? 'Export…' : 'Cours complet (Word)'}
            </Button>
            <Button
              variant="ghost"
              onClick={() => {
                if (confirm(`Supprimer « ${subject.data.name} » et toutes ses séances ?`)) remove.mutate()
              }}
            >
              Supprimer
            </Button>
          </>
        }
      />
      {exportWord.error && <div className="mb-4"><ErrorBox error={exportWord.error} /></div>}
      <div className="mb-4 flex gap-1 overflow-x-auto border-b border-slate-200">
        {SUBJECT_TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`-mb-px whitespace-nowrap border-b-2 px-3 py-2 text-sm ${t.id === current.id ? 'border-indigo-700 font-medium text-indigo-800' : 'border-transparent text-slate-600 hover:text-slate-900'}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {current.render(subject.data)}
    </>
  )
}
