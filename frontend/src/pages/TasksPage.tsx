import { useQuery } from '@tanstack/react-query'

import { QuickAddTask, SuggestionCard, TaskList } from '../components/Tasks'
import { EmptyState, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { isoInDays, todayIso } from '../lib/format'

export default function TasksPage() {
  const todo = useQuery({ queryKey: ['tasks', 'todo'], queryFn: () => api.tasks({ status: 'todo' }) })
  const done = useQuery({ queryKey: ['tasks', 'done'], queryFn: () => api.tasks({ status: 'done' }) })
  const suggestions = useQuery({ queryKey: ['suggestions'], queryFn: () => api.suggestions() })

  const today = todayIso()
  const inWeek = isoInDays(7)
  const tasks = todo.data ?? []
  const groups = [
    { title: 'En retard', items: tasks.filter((t) => t.due_date && t.due_date < today) },
    { title: "Aujourd'hui", items: tasks.filter((t) => t.due_date === today) },
    { title: 'Cette semaine', items: tasks.filter((t) => t.due_date && t.due_date > today && t.due_date <= inWeek) },
    { title: 'Plus tard', items: tasks.filter((t) => t.due_date && t.due_date > inWeek) },
    { title: 'Sans date', items: tasks.filter((t) => !t.due_date) },
  ]

  return (
    <div className="space-y-6">
      <PageHeader title="Tâches" subtitle="Devoirs, lectures et examens, ajoutés par toi ou repérés dans tes cours." />
      <QuickAddTask />
      {todo.isLoading && <Spinner />}
      {todo.error && <ErrorBox error={todo.error} />}

      {!!suggestions.data?.length && (
        <section className="space-y-2">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Annoncé en cours · à confirmer</h2>
          <ul className="space-y-2">{suggestions.data.map((t) => <SuggestionCard key={t.id} task={t} />)}</ul>
        </section>
      )}

      {todo.data && tasks.length === 0 && <EmptyState title="Tout est fait !" />}
      {groups.map((group) => <TaskList key={group.title} title={group.title} tasks={group.items} />)}

      {!!done.data?.length && (
        <details>
          <summary className="cursor-pointer text-sm font-semibold uppercase tracking-wide text-slate-500">
            Terminées ({done.data.length})
          </summary>
          <div className="mt-2">
            <TaskList title="" tasks={done.data} />
          </div>
        </details>
      )}
    </div>
  )
}
