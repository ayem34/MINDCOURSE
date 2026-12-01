import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'

import TimetableImport from '../components/TimetableImport'
import { Button, Card, EmptyState, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { WEEKDAYS, formatHour } from '../lib/format'

export default function TimetablePage() {
  const queryClient = useQueryClient()
  const slots = useQuery({ queryKey: ['timetable'], queryFn: api.timetable })
  const subjects = useQuery({ queryKey: ['subjects'], queryFn: api.subjects })
  const [subjectId, setSubjectId] = useState<number | ''>('')
  const [weekday, setWeekday] = useState(0)
  const [start, setStart] = useState('08:00')
  const [end, setEnd] = useState('10:00')
  const [room, setRoom] = useState('')
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['timetable'] })
    void queryClient.invalidateQueries({ queryKey: ['today'] })
  }

  const create = useMutation({
    mutationFn: () => api.createSlot({ subject_id: Number(subjectId), weekday, start_time: start, end_time: end, room }),
    onSuccess: refresh,
  })
  const remove = useMutation({ mutationFn: api.deleteSlot, onSuccess: refresh })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (subjectId !== '') create.mutate()
  }

  const subjectById = new Map(subjects.data?.map((s) => [s.id, s]) ?? [])

  return (
    <div className="space-y-6">
      <PageHeader title="Emploi du temps" subtitle="Tes créneaux de cours de la semaine : l'écran Aujourd'hui te propose d'enregistrer au bon moment." />

      <TimetableImport />

      <Card>
        <form onSubmit={submit} className="flex flex-wrap items-end gap-2">
          <select value={subjectId} onChange={(e) => setSubjectId(e.target.value ? Number(e.target.value) : '')} className="rounded-lg border border-slate-300 bg-white px-2 py-2 text-sm" aria-label="Matière" required>
            <option value="">Matière…</option>
            {subjects.data?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select value={weekday} onChange={(e) => setWeekday(Number(e.target.value))} className="rounded-lg border border-slate-300 bg-white px-2 py-2 text-sm" aria-label="Jour">
            {WEEKDAYS.map((day, index) => <option key={day} value={index}>{day}</option>)}
          </select>
          <input type="time" value={start} onChange={(e) => setStart(e.target.value)} className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm" aria-label="Début" />
          <input type="time" value={end} onChange={(e) => setEnd(e.target.value)} className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm" aria-label="Fin" />
          <input value={room} onChange={(e) => setRoom(e.target.value)} placeholder="Salle" className="w-28 rounded-lg border border-slate-300 px-2 py-1.5 text-sm" aria-label="Salle" />
          <Button type="submit" disabled={subjectId === '' || create.isPending}>Ajouter</Button>
        </form>
        {create.error && <div className="mt-2"><ErrorBox error={create.error} /></div>}
      </Card>

      {slots.isLoading && <Spinner />}
      {slots.data?.length === 0 && <EmptyState title="Aucun créneau">Ajoute tes cours de la semaine ci-dessus.</EmptyState>}

      <div className="grid gap-3 sm:grid-cols-2">
        {WEEKDAYS.map((day, index) => {
          const daySlots = slots.data?.filter((s) => s.weekday === index) ?? []
          if (!daySlots.length) return null
          return (
            <section key={day} className="rounded-xl border border-slate-200 bg-white p-4">
              <h2 className="mb-2 font-semibold text-slate-900">{day}</h2>
              <ul className="space-y-2">
                {daySlots.map((slot) => {
                  const subject = subjectById.get(slot.subject_id)
                  return (
                    <li key={slot.id} className="flex items-center justify-between gap-2 text-sm">
                      <span className="flex items-center gap-2">
                        <span className="h-3 w-3 rounded-full" style={{ backgroundColor: subject?.color }} />
                        {formatHour(slot.start_time)} – {formatHour(slot.end_time)} · {subject?.name}
                        {slot.room && <span className="text-slate-500">({slot.room})</span>}
                      </span>
                      <button onClick={() => remove.mutate(slot.id)} className="text-slate-300 hover:text-slate-600" aria-label="Supprimer le créneau">✕</button>
                    </li>
                  )
                })}
              </ul>
            </section>
          )
        })}
      </div>
    </div>
  )
}
