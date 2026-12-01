import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'

import { Button, Card, EmptyState, ErrorBox, Field, Input, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'

const COLORS = ['#2563eb', '#059669', '#d97706', '#dc2626', '#7c3aed', '#0891b2', '#db2777', '#475569']

export default function SubjectsPage() {
  const queryClient = useQueryClient()
  const subjects = useQuery({ queryKey: ['subjects'], queryFn: api.subjects })
  const [showForm, setShowForm] = useState(false)
  const [name, setName] = useState('')
  const [teacher, setTeacher] = useState('')
  const [color, setColor] = useState(COLORS[0])

  const create = useMutation({
    mutationFn: () => api.createSubject({ name, teacher: teacher || null, color }),
    onSuccess: () => {
      setName('')
      setTeacher('')
      setShowForm(false)
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    create.mutate()
  }

  return (
    <>
      <PageHeader
        title="Mes matières"
        actions={!showForm && <Button onClick={() => setShowForm(true)}>Nouvelle matière</Button>}
      />

      {showForm && (
        <Card className="mb-6">
          <form onSubmit={submit} className="space-y-4">
            <Field label="Nom de la matière">
              <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Séries temporelles" required autoFocus />
            </Field>
            <Field label="Professeur (facultatif)">
              <Input value={teacher} onChange={(e) => setTeacher(e.target.value)} placeholder="Pr Kouassi" />
            </Field>
            <div>
              <span className="mb-1 block text-sm font-medium text-slate-700">Couleur</span>
              <div className="flex gap-2">
                {COLORS.map((c) => (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setColor(c)}
                    aria-label={`Couleur ${c}`}
                    className={`h-7 w-7 rounded-full ${color === c ? 'ring-2 ring-slate-900 ring-offset-2' : ''}`}
                    style={{ backgroundColor: c }}
                  />
                ))}
              </div>
            </div>
            {create.error && <ErrorBox error={create.error} />}
            <div className="flex gap-2">
              <Button type="submit" disabled={create.isPending}>Créer</Button>
              <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>Annuler</Button>
            </div>
          </form>
        </Card>
      )}

      {subjects.isLoading && <Spinner />}
      {subjects.error && <ErrorBox error={subjects.error} />}
      {subjects.data?.length === 0 && !showForm && (
        <EmptyState title="Aucune matière pour l'instant">
          Crée ta première matière pour commencer à enregistrer tes cours.
        </EmptyState>
      )}

      <ul className="grid gap-3 sm:grid-cols-2">
        {subjects.data?.map((subject) => (
          <li key={subject.id}>
            <Link
              to={`/matieres/${subject.id}`}
              className="block rounded-xl border border-slate-200 bg-white p-4 transition-shadow hover:shadow-sm"
              style={{ borderLeft: `4px solid ${subject.color}` }}
            >
              <p className="font-semibold text-slate-900">{subject.name}</p>
              <p className="mt-1 text-sm text-slate-600">
                {subject.teacher ?? 'Professeur non précisé'} · {subject.lecture_count} séance{subject.lecture_count > 1 ? 's' : ''}
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
