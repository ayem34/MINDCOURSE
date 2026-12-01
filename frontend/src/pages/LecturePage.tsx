import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import CapturePanel from '../components/CapturePanel'
import DocumentsPanel from '../components/DocumentsPanel'
import type { PlayerHandle } from '../components/LecturePlayer'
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

export default function LecturePage() {
  const lectureId = Number(useParams().lectureId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const player = useRef<PlayerHandle>(null)
  const lecture = useQuery({ queryKey: ['lecture', lectureId], queryFn: () => api.lecture(lectureId) })
  const subjectId = lecture.data?.subject_id
  const subject = useQuery({
    queryKey: ['subject', subjectId],
    queryFn: () => api.subject(subjectId!),
    enabled: subjectId !== undefined,
  })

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

  return (
    <div className="space-y-6">
      <div>
        <Link to={`/matieres/${subject.data.id}`} className="text-sm text-indigo-700 hover:underline">
          ← {subject.data.name}
        </Link>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-semibold text-slate-900">{lecture.data.title}</h1>
          <Badge tone={status.tone}>{status.label}</Badge>
        </div>
      </div>

      <CapturePanel lecture={lecture.data} player={player} />

      <section className="space-y-2">
        <h2 className="font-semibold text-slate-900">Documents de la séance</h2>
        <DocumentsPanel subjectId={subject.data.id} lectureId={lecture.data.id} />
      </section>

      <details className="rounded-xl border border-slate-200 bg-white">
        <summary className="cursor-pointer px-4 py-3 font-semibold text-slate-900">Infos de la séance et notes personnelles</summary>
        <div className="border-t border-slate-100 p-1">
          <LectureDetails key={lecture.data.id} lecture={lecture.data} subject={subject.data} />
        </div>
      </details>

      <Button
        variant="ghost"
        onClick={() => {
          if (confirm('Supprimer cette séance et tout son contenu ?')) remove.mutate()
        }}
      >
        Supprimer la séance
      </Button>
    </div>
  )
}
