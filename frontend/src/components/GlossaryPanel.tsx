import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'

import { api } from '../lib/api'
import type { GlossaryTerm } from '../lib/types'
import { Badge, Button, EmptyState, ErrorBox, Input, Spinner } from './ui'

function TermRow({ term, onSaved }: { term: GlossaryTerm; onSaved: () => void }) {
  const [editing, setEditing] = useState(false)
  const [value, setValue] = useState(term.term)
  const [definition, setDefinition] = useState(term.definition)
  const save = useMutation({
    mutationFn: () => api.updateTerm(term.id, { term: value, definition }),
    onSuccess: () => {
      setEditing(false)
      onSaved()
    },
  })
  const remove = useMutation({ mutationFn: () => api.deleteTerm(term.id), onSuccess: onSaved })

  if (editing) {
    return (
      <li className="space-y-2 px-4 py-3">
        <Input value={value} onChange={(e) => setValue(e.target.value)} aria-label="Terme" />
        <Input value={definition} onChange={(e) => setDefinition(e.target.value)} placeholder="Définition" aria-label="Définition" />
        {save.error && <ErrorBox error={save.error} />}
        <div className="flex gap-2">
          <Button onClick={() => save.mutate()} disabled={!value.trim() || save.isPending}>Enregistrer</Button>
          <Button variant="ghost" onClick={() => setEditing(false)}>Annuler</Button>
        </div>
      </li>
    )
  }
  return (
    <li className="flex items-start justify-between gap-3 px-4 py-3">
      <div>
        <p className="font-medium text-slate-900">
          {term.term} {term.added_by_ai && <Badge tone="amber">ajouté par l'IA</Badge>}
        </p>
        {term.definition && <p className="text-sm text-slate-600">{term.definition}</p>}
      </div>
      <div className="flex shrink-0 gap-1">
        <Button variant="ghost" onClick={() => setEditing(true)}>Modifier</Button>
        <Button variant="ghost" onClick={() => remove.mutate()} aria-label="Supprimer">✕</Button>
      </div>
    </li>
  )
}

/** Glossaire d'une matière : aide à réviser et sert à l'IA pour bien orthographier les termes. */
export default function GlossaryPanel({ subjectId }: { subjectId: number }) {
  const queryClient = useQueryClient()
  const terms = useQuery({ queryKey: ['glossary', subjectId], queryFn: () => api.glossary(subjectId) })
  const [term, setTerm] = useState('')
  const [definition, setDefinition] = useState('')
  const [search, setSearch] = useState('')
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['glossary', subjectId] })
  const add = useMutation({
    mutationFn: () => api.addTerm(subjectId, term, definition),
    onSuccess: () => {
      setTerm('')
      setDefinition('')
      void refresh()
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (term.trim()) add.mutate()
  }

  const filtered = (terms.data ?? []).filter((t) => !search || `${t.term} ${t.definition}`.toLowerCase().includes(search.toLowerCase()))

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-600">
        Le glossaire se remplit tout seul après chaque cours. Il est donné à l'IA pour qu'elle écrive correctement les termes techniques :
        corrige-le si besoin, ta version fait foi.
      </p>
      <form onSubmit={submit} className="flex flex-wrap gap-2 rounded-xl border border-slate-200 bg-white p-3">
        <div className="min-w-40 flex-1"><Input value={term} onChange={(e) => setTerm(e.target.value)} placeholder="Terme (ex. Dickey-Fuller)" aria-label="Nouveau terme" /></div>
        <div className="min-w-56 flex-[2]"><Input value={definition} onChange={(e) => setDefinition(e.target.value)} placeholder="Définition (facultatif)" aria-label="Définition" /></div>
        <Button type="submit" disabled={!term.trim() || add.isPending}>Ajouter</Button>
      </form>
      {add.error && <ErrorBox error={add.error} />}
      {terms.isLoading && <Spinner />}
      {terms.data?.length === 0 && <EmptyState title="Glossaire vide">Il se remplira après ton premier cours enregistré.</EmptyState>}
      {!!terms.data?.length && (
        <>
          <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Chercher un terme…" aria-label="Chercher" />
          <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
            {filtered.map((t) => <TermRow key={t.id} term={t} onSaved={() => void refresh()} />)}
          </ul>
        </>
      )}
    </div>
  )
}
