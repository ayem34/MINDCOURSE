import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router'

import { QuickAddTask, SuggestionCard, TaskList } from '../components/Tasks'
import { Button, ErrorBox, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatDueDate, formatHour } from '../lib/format'
import { enableReminders, remindersEnabled, remindersSupported } from '../lib/reminders'

export default function TodayPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const today = useQuery({ queryKey: ['today'], queryFn: api.today })
  const [reminders, setReminders] = useState(remindersEnabled())

  const startLecture = useMutation({
    mutationFn: async ({ subjectId, lectureId }: { subjectId: number; lectureId: number | null }) =>
      lectureId ?? (await api.createLecture(subjectId)).id,
    onSuccess: (lectureId) => navigate(`/seances/${lectureId}/enregistrer`),
  })

  if (today.isLoading) return <Spinner />
  if (today.error) return <ErrorBox error={today.error} />
  if (!today.data) return null
  const data = today.data
  const date = new Date(`${data.date}T00:00:00`).toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })
  const nothingToDo = !data.overdue.length && !data.due_today.length

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm text-slate-500 first-letter:uppercase">{date}</p>
        <h1 className="text-2xl font-semibold text-slate-900">Bonjour {user?.full_name.split(' ')[0]}</h1>
      </div>

      <section>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Cours du jour</h2>
          <Link to="/emploi-du-temps" className="text-sm text-indigo-700 hover:underline">Emploi du temps</Link>
        </div>
        {data.slots.length === 0 ? (
          <p className="text-sm text-slate-500">
            Aucun cours prévu aujourd'hui dans ton emploi du temps.{' '}
            <Link to="/matieres" className="text-indigo-700 hover:underline">Enregistrer un cours quand même</Link>
          </p>
        ) : (
          <ul className="space-y-2">
            {data.slots.map(({ slot, subject_name, subject_color, lecture_id }) => (
              <li key={slot.id} className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4" style={{ borderLeft: `4px solid ${subject_color}` }}>
                <div>
                  <p className="font-medium text-slate-900">{subject_name}</p>
                  <p className="text-sm text-slate-500">
                    {formatHour(slot.start_time)} – {formatHour(slot.end_time)}
                    {slot.room && ` · ${slot.room}`}
                  </p>
                </div>
                <Button onClick={() => startLecture.mutate({ subjectId: slot.subject_id, lectureId: lecture_id })} disabled={startLecture.isPending}>
                  {lecture_id ? 'Continuer' : 'Démarrer'}
                </Button>
              </li>
            ))}
          </ul>
        )}
        {startLecture.error && <ErrorBox error={startLecture.error} />}
      </section>

      {data.pending_suggestions.length > 0 && (
        <section className="space-y-2">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Annoncé en cours · à confirmer ({data.pending_suggestions.length})
          </h2>
          <ul className="space-y-2">{data.pending_suggestions.map((t) => <SuggestionCard key={t.id} task={t} />)}</ul>
        </section>
      )}

      <TaskList title="En retard" tasks={data.overdue} />
      <TaskList title="Aujourd'hui" tasks={data.due_today} empty={nothingToDo ? 'Rien à rendre aujourd’hui.' : undefined} />
      <TaskList title="7 prochains jours" tasks={data.upcoming} />

      {data.upcoming_exams.length > 0 && (
        <section>
          <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">Examens à venir</h2>
          <ul className="space-y-1 text-sm">
            {data.upcoming_exams.map((exam) => (
              <li key={exam.id} className="flex justify-between rounded-lg bg-red-50 px-3 py-2 text-red-900">
                <span>{exam.title}</span>
                <span>{exam.due_date && formatDueDate(exam.due_date)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <QuickAddTask />

      {remindersSupported() && !reminders && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white p-4 text-sm">
          <span className="text-slate-600">Recevoir un rappel la veille et le jour des échéances.</span>
          <Button variant="secondary" onClick={async () => setReminders(await enableReminders())}>Activer les rappels</Button>
        </div>
      )}
    </div>
  )
}
