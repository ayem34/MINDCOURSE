import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState, type ReactNode, type RefObject } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'

import CapturePanel from '../components/CapturePanel'
import DocumentsPanel from '../components/DocumentsPanel'
import { ExplanationsPanel } from '../components/Explain'
import LecturePlayer, { type PlayerHandle } from '../components/LecturePlayer'
import NotesPanel from '../components/NotesPanel'
import type { SourceHandlers } from '../components/NotesView'
import ProcessingBanner from '../components/ProcessingBanner'
import SourceViewer, { type OpenSource } from '../components/SourceViewer'
import { LectureTasks } from '../components/Tasks'
import TranscriptView from '../components/TranscriptView'
import { Badge, Button, Card, ErrorBox, Field, Input, Spinner, Textarea } from '../components/ui'
import { api } from '../lib/api'
import { LECTURE_STATUS } from '../lib/format'
import type { Lecture, Subject } from '../lib/types'

function LectureDetails({ lecture, subject }: { lecture: Lecture; subject: Subject }) {
  const queryClient = useQueryClient()
  const [title, setTitle] = useState(lecture.title)
  const [heldOn, setHeldOn] = useState(lecture.held_on)
  const [chapterId, setChapterId] = useState(lecture.chapter_id)
  const [notes, setNotes] = useState(lecture.personal_notes)

  const save = useMutation({
    mutationFn: () =>
      api.updateLecture(lecture.id, { title, held_on: heldOn, chapter_id: chapterId, personal_notes: notes }),
    onSuccess: (updated) => {
      queryClient.setQueryData(['lecture', lecture.id], updated)
      queryClient.invalidateQueries({ queryKey: ['lectures', lecture.subject_id] })
    },
  })

  const dirty =
    title !== lecture.title || heldOn !== lecture.held_on || chapterId !== lecture.chapter_id || notes !== lecture.personal_notes

  return (
    <Card className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Titre">
          <Input value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        <Field label="Date">
          <Input type="date" value={heldOn} onChange={(e) => setHeldOn(e.target.value)} />
        </Field>
      </div>
      <Field label="Chapitre du plan" hint={subject.chapters.length === 0 ? 'Ajoute un plan du cours dans la matière.' : undefined}>
        <select
          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
          value={chapterId ?? ''}
          onChange={(e) => setChapterId(e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">Non précisé</option>
          {subject.chapters.map((c) => (
            <option key={c.id} value={c.id}>
              {c.position}. {c.title}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Mes notes personnelles">
        <Textarea rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Ce que tu veux retenir ou revoir…" />
      </Field>
      {save.error && <ErrorBox error={save.error} />}
      <Button onClick={() => save.mutate()} disabled={!dirty || save.isPending}>
        {save.isPending ? 'Enregistrement…' : 'Enregistrer'}
      </Button>
    </Card>
  )
}

type LectureTabContext = {
  lecture: Lecture
  subject: Subject
  player: RefObject<PlayerHandle | null>
  sources: SourceHandlers
}

type LectureTab = { id: string; label: string; render: (context: LectureTabContext) => ReactNode }

const LECTURE_TABS: LectureTab[] = [
  { id: 'notes', label: 'Notes', render: ({ lecture, sources }) => <NotesPanel lecture={lecture} sources={sources} /> },
  { id: 'explications', label: 'Explications', render: ({ lecture }) => <ExplanationsPanel lectureId={lecture.id} /> },
  { id: 'taches', label: 'Tâches', render: ({ lecture }) => <LectureTasks lectureId={lecture.id} subjectId={lecture.subject_id} /> },
  { id: 'transcription', label: 'Transcription', render: ({ lecture, sources }) => <TranscriptView lectureId={lecture.id} onTime={(ms) => sources.onTime?.(ms)} /> },
  { id: 'capture', label: 'Enregistrement', render: ({ lecture, player }) => <CapturePanel lecture={lecture} player={player} /> },
  { id: 'documents', label: 'Documents', render: ({ lecture, subject }) => <DocumentsPanel subjectId={subject.id} lectureId={lecture.id} /> },
  { id: 'infos', label: 'Infos', render: ({ lecture, subject }) => <LectureDetails key={lecture.id} lecture={lecture} subject={subject} /> },
]

export default function LecturePage() {
  const lectureId = Number(useParams().lectureId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const player = useRef<PlayerHandle>(null)
  const [openSource, setOpenSource] = useState<OpenSource | null>(null)
  const [tab, setTab] = useState<string | null>(null)
  const [searchParams, setSearchParams] = useSearchParams()
  const lecture = useQuery({ queryKey: ['lecture', lectureId], queryFn: () => api.lecture(lectureId) })
  const recording = useQuery({ queryKey: ['recording', lectureId], queryFn: () => api.recording(lectureId) })
  const subjectId = lecture.data?.subject_id
  const subject = useQuery({
    queryKey: ['subject', subjectId],
    queryFn: () => api.subject(subjectId!),
    enabled: subjectId !== undefined,
  })

  // Lien vers un passage cité (?t=ms) : on lance l'audio à ce moment, une seule fois.
  const startAt = searchParams.get('t')
  useEffect(() => {
    if (startAt === null || !recording.data?.chunk_count) return
    const timer = window.setTimeout(() => player.current?.playAt(Math.max(0, Number(startAt) - 3000)), 300)
    setSearchParams({}, { replace: true })
    return () => window.clearTimeout(timer)
  }, [startAt, recording.data?.chunk_count, setSearchParams])

  const remove = useMutation({
    mutationFn: () => api.deleteLecture(lectureId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['lectures', subjectId] })
      navigate(`/matieres/${subjectId}`)
    },
  })

  if (lecture.isLoading || subject.isLoading) return <Spinner />
  if (lecture.error) return <ErrorBox error={lecture.error} />
  if (!lecture.data || !subject.data) return null

  const status = LECTURE_STATUS[lecture.data.status]
  const hasAudio = (recording.data?.chunk_count ?? 0) > 0
  // Sans audio, on ouvre directement l'onglet d'enregistrement.
  const currentId = tab ?? (hasAudio || lecture.data.status === 'ready' ? 'notes' : 'capture')
  const current = LECTURE_TABS.find((t) => t.id === currentId) ?? LECTURE_TABS[0]
  const sources: SourceHandlers = {
    onTime: (ms) => player.current?.playAt(ms),
    onPhoto: (index) => setOpenSource({ kind: 'photo', index }),
    onDocument: (documentId, page) => setOpenSource({ kind: 'doc', documentId, page }),
  }

  return (
    <div className="space-y-5">
      <div className="no-print">
        <Link to={`/matieres/${subject.data.id}`} className="text-sm text-indigo-700 hover:underline">
          ← {subject.data.name}
        </Link>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-semibold text-slate-900">{lecture.data.title}</h1>
          <Badge tone={status.tone}>{status.label}</Badge>
        </div>
      </div>
      <h1 className="hidden text-2xl font-semibold print:block">
        {subject.data.name} — {lecture.data.title}
      </h1>

      <div className="no-print space-y-3">
        <ProcessingBanner lecture={lecture.data} />
        {recording.data && <LecturePlayer ref={player} chunks={recording.data.chunks} />}
      </div>

      <div className="no-print flex gap-1 overflow-x-auto border-b border-slate-200">
        {LECTURE_TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`-mb-px whitespace-nowrap border-b-2 px-3 py-2 text-sm ${t.id === current.id ? 'border-indigo-700 font-medium text-indigo-800' : 'border-transparent text-slate-600 hover:text-slate-900'}`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {current.render({ lecture: lecture.data, subject: subject.data, player, sources })}

      {current.id === 'infos' && (
        <Button
          variant="ghost"
          onClick={() => {
            if (confirm('Supprimer cette séance et tout son contenu ?')) remove.mutate()
          }}
        >
          Supprimer la séance
        </Button>
      )}

      {openSource && <SourceViewer lectureId={lecture.data.id} source={openSource} onClose={() => setOpenSource(null)} />}
    </div>
  )
}
