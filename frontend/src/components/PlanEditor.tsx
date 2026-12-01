import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { api } from '../lib/api'
import type { Chapter } from '../lib/types'
import { Button, ErrorBox, Input } from './ui'

type Row = { key: string; id?: number; title: string }

let nextKey = 0
const toRows = (chapters: Chapter[]): Row[] => chapters.map((c) => ({ key: `c${c.id}`, id: c.id, title: c.title }))

/** Édition du plan du cours : ajouter, renommer, déplacer, supprimer des chapitres. */
export default function PlanEditor({ subjectId, chapters }: { subjectId: number; chapters: Chapter[] }) {
  const queryClient = useQueryClient()
  const [rows, setRows] = useState<Row[]>(() => toRows(chapters))
  const [dirty, setDirty] = useState(false)

  const save = useMutation({
    mutationFn: () =>
      api.replacePlan(
        subjectId,
        rows.filter((r) => r.title.trim()).map((r) => ({ id: r.id, title: r.title.trim() })),
      ),
    onSuccess: (saved) => {
      setRows(toRows(saved))
      setDirty(false)
      queryClient.invalidateQueries({ queryKey: ['subject', subjectId] })
    },
  })

  function update(next: Row[]) {
    setRows(next)
    setDirty(true)
  }

  function move(index: number, delta: number) {
    const target = index + delta
    if (target < 0 || target >= rows.length) return
    const next = [...rows]
    ;[next[index], next[target]] = [next[target], next[index]]
    update(next)
  }

  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-600">
        Le plan permet à l'assistant de répondre « pas encore vu en cours, prévu au chapitre 6 ».
      </p>
      <ol className="space-y-2">
        {rows.map((row, index) => (
          <li key={row.key} className="flex items-center gap-2">
            <span className="w-6 text-right text-sm text-slate-500">{index + 1}.</span>
            <Input
              value={row.title}
              onChange={(e) => update(rows.map((r) => (r.key === row.key ? { ...r, title: e.target.value } : r)))}
              placeholder="Titre du chapitre"
              aria-label={`Chapitre ${index + 1}`}
            />
            <Button variant="ghost" onClick={() => move(index, -1)} disabled={index === 0} aria-label="Monter">↑</Button>
            <Button variant="ghost" onClick={() => move(index, 1)} disabled={index === rows.length - 1} aria-label="Descendre">↓</Button>
            <Button variant="ghost" onClick={() => update(rows.filter((r) => r.key !== row.key))} aria-label="Supprimer">✕</Button>
          </li>
        ))}
      </ol>
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" onClick={() => update([...rows, { key: `n${nextKey++}`, title: '' }])}>
          Ajouter un chapitre
        </Button>
        <Button onClick={() => save.mutate()} disabled={!dirty || save.isPending}>
          {save.isPending ? 'Enregistrement…' : 'Enregistrer le plan'}
        </Button>
      </div>
      {save.error && <ErrorBox error={save.error} />}
    </div>
  )
}
