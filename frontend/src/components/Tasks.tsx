import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'

import { api } from '../lib/api'
import { formatDueDate, formatDuration, todayIso } from '../lib/format'
import type { Task, TaskKind } from '../lib/types'
import { Badge, Button, ErrorBox, Input } from './ui'

const KIND_LABEL: Record<TaskKind, string> = { homework: 'Devoir', reading: 'Lecture', exam: 'Examen', other: 'Autre' }

function useRefreshTasks() {
  const queryClient = useQueryClient()
  return () => {
    for (const key of ['tasks', 'today', 'suggestions']) void queryClient.invalidateQueries({ queryKey: [key] })
  }
}

function useSubjectNames() {
  const subjects = useQuery({ queryKey: ['subjects'], queryFn: api.subjects })
  return new Map(subjects.data?.map((s) => [s.id, s]) ?? [])
}

export function TaskItem({ task }: { task: Task }) {
  const refresh = useRefreshTasks()
  const subjects = useSubjectNames()
  const toggle = useMutation({
    mutationFn: () => api.updateTask(task.id, { status: task.status === 'done' ? 'todo' : 'done' }),
    onSuccess: refresh,
  })
  const remove = useMutation({ mutationFn: () => api.deleteTask(task.id), onSuccess: refresh })
  const subject = task.subject_id ? subjects.get(task.subject_id) : undefined
  const late = task.status === 'todo' && task.due_date !== null && task.due_date < todayIso()

  return (
    <li className="flex items-start gap-3 px-4 py-3">
      <input
        type="checkbox"
        checked={task.status === 'done'}
        onChange={() => toggle.mutate()}
        className="mt-1 h-5 w-5 shrink-0 accent-indigo-700"
        aria-label={`Marquer « ${task.title} » comme faite`}
      />
      <div className="min-w-0 flex-1">
        <p className={task.status === 'done' ? 'text-slate-400 line-through' : 'text-slate-900'}>
          {task.priority === 'high' && <span className="mr-1 text-red-600" title="Priorité haute">!</span>}
          {task.title}
        </p>
        <div className="mt-1 flex flex-wrap items-center gap-2 text-xs">
          {task.kind !== 'homework' && <Badge tone={task.kind === 'exam' ? 'red' : 'slate'}>{KIND_LABEL[task.kind]}</Badge>}
          {subject && <span className="rounded-full px-2 py-0.5 text-white" style={{ backgroundColor: subject.color }}>{subject.name}</span>}
          {task.due_date && <span className={late ? 'font-medium text-red-700' : 'text-slate-500'}>{formatDueDate(task.due_date)}</span>}
          {task.lecture_id && (
            <Link to={`/seances/${task.lecture_id}${task.evidence_ms !== null ? `?t=${task.evidence_ms}` : ''}`} className="text-indigo-700 hover:underline">
              Dit en cours
            </Link>
          )}
        </div>
      </div>
      <button onClick={() => remove.mutate()} className="text-slate-300 hover:text-slate-600" aria-label="Supprimer la tâche">✕</button>
    </li>
  )
}

export function TaskList({ title, tasks, empty }: { title: string; tasks: Task[]; empty?: string }) {
  if (!tasks.length && !empty) return null
  return (
    <section>
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">{title}</h2>
      {tasks.length ? (
        <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
          {tasks.map((task) => <TaskItem key={task.id} task={task} />)}
        </ul>
      ) : (
        <p className="text-sm text-slate-500">{empty}</p>
      )}
    </section>
  )
}

/** Proposition de l'IA : la phrase du professeur, et accepter / ignorer. */
export function SuggestionCard({ task }: { task: Task }) {
  const refresh = useRefreshTasks()
  const [dueDate, setDueDate] = useState(task.due_date ?? '')
  const accept = useMutation({ mutationFn: () => api.acceptSuggestion(task.id, { due_date: dueDate || null }), onSuccess: refresh })
  const reject = useMutation({ mutationFn: () => api.rejectSuggestion(task.id), onSuccess: refresh })

  return (
    <li className="space-y-2 rounded-xl border border-amber-200 bg-amber-50 p-4">
      <p className="font-medium text-slate-900">{task.title}</p>
      {task.evidence_quote && (
        <p className="text-sm text-slate-700">
          « {task.evidence_quote} »
          {task.lecture_id && task.evidence_ms !== null && (
            <Link to={`/seances/${task.lecture_id}?t=${task.evidence_ms}`} className="ml-2 text-indigo-700 hover:underline">
              Réécouter ({formatDuration(task.evidence_ms)})
            </Link>
          )}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <label className="flex items-center gap-2 text-sm text-slate-600">
          Pour le
          <input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-2 py-1" />
        </label>
        <Button onClick={() => accept.mutate()} disabled={accept.isPending}>Ajouter à mes tâches</Button>
        <Button variant="ghost" onClick={() => reject.mutate()} disabled={reject.isPending}>Ignorer</Button>
      </div>
    </li>
  )
}

export function QuickAddTask({ subjectId, lectureId }: { subjectId?: number; lectureId?: number }) {
  const refresh = useRefreshTasks()
  const subjects = useQuery({ queryKey: ['subjects'], queryFn: api.subjects, enabled: subjectId === undefined })
  const [title, setTitle] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [kind, setKind] = useState<TaskKind>('homework')
  const [subject, setSubject] = useState<number | ''>(subjectId ?? '')
  const create = useMutation({
    mutationFn: () =>
      api.createTask({ title, due_date: dueDate || null, kind, subject_id: subject === '' ? null : subject, lecture_id: lectureId ?? null }),
    onSuccess: () => {
      setTitle('')
      setDueDate('')
      refresh()
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (title.trim()) create.mutate()
  }

  return (
    <form onSubmit={submit} className="space-y-2 rounded-xl border border-slate-200 bg-white p-3">
      <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Nouvelle tâche (ex. Rendre le TP 2)" aria-label="Titre de la tâche" />
      <div className="flex flex-wrap gap-2">
        <input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm" aria-label="Échéance" />
        <select value={kind} onChange={(e) => setKind(e.target.value as TaskKind)} className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm" aria-label="Type">
          {Object.entries(KIND_LABEL).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        {subjectId === undefined && (
          <select value={subject} onChange={(e) => setSubject(e.target.value ? Number(e.target.value) : '')} className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm" aria-label="Matière">
            <option value="">Sans matière</option>
            {subjects.data?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
        )}
        <Button type="submit" disabled={!title.trim() || create.isPending}>Ajouter</Button>
      </div>
      {create.error && <ErrorBox error={create.error} />}
    </form>
  )
}

/** Tâches et suggestions liées à une séance (onglet de la page séance). */
export function LectureTasks({ lectureId, subjectId }: { lectureId: number; subjectId: number }) {
  const suggestions = useQuery({ queryKey: ['suggestions', lectureId], queryFn: () => api.suggestions(lectureId) })
  const tasks = useQuery({ queryKey: ['tasks', 'lecture', lectureId], queryFn: () => api.tasks({ lecture_id: lectureId }) })
  return (
    <div className="space-y-5">
      {!!suggestions.data?.length && (
        <section className="space-y-2">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Annoncé par le professeur</h2>
          <ul className="space-y-2">{suggestions.data.map((t) => <SuggestionCard key={t.id} task={t} />)}</ul>
        </section>
      )}
      <TaskList title="Tâches de cette séance" tasks={tasks.data ?? []} empty="Aucune tâche liée à cette séance." />
      <QuickAddTask subjectId={subjectId} lectureId={lectureId} />
    </div>
  )
}
