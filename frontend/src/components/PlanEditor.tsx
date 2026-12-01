import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'

import { api } from '../lib/api'
import type { Chapter } from '../lib/types'
import { Button, ErrorBox, Input, Textarea } from './ui'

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

  const fileInput = useRef<HTMLInputElement>(null)
  const [pasting, setPasting] = useState(false)
  const [pasted, setPasted] = useState('')
  const extract = useMutation({
    mutationFn: (source: { file?: File; text?: string }) => api.extractPlan(subjectId, source),
    onSuccess: ({ chapters: titles }) => {
      if (!titles.length) return
      const replace = rows.length === 0 || confirm(`${titles.length} chapitres trouvés. Remplacer le plan actuel ? (Annuler = les ajouter à la suite)`)
      const proposed = titles.map((title) => ({ key: `n${nextKey++}`, title }))
      update(replace ? proposed : [...rows, ...proposed])
      setPasting(false)
      setPasted('')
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
      <div className="flex flex-wrap gap-2">
        <input
          ref={fileInput}
          type="file"
          accept="image/*,.pdf,.docx,.pptx,.txt"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0]
            if (file) extract.mutate({ file })
            e.target.value = ''
          }}
        />
        <Button variant="secondary" onClick={() => fileInput.current?.click()} disabled={extract.isPending}>
          {extract.isPending ? 'Lecture du plan…' : 'Importer depuis une photo ou un fichier'}
        </Button>
        <Button variant="ghost" onClick={() => setPasting(!pasting)}>Coller le texte du plan</Button>
      </div>
      {pasting && (
        <div className="space-y-2">
          <Textarea rows={4} value={pasted} onChange={(e) => setPasted(e.target.value)} placeholder="Colle ici le syllabus ou la table des matières…" />
          <Button onClick={() => extract.mutate({ text: pasted })} disabled={pasted.trim().length < 3 || extract.isPending}>Extraire les chapitres</Button>
        </div>
      )}
      {extract.error && <ErrorBox error={extract.error} />}
      {dirty && <p className="text-sm text-amber-700">Vérifie la liste puis clique sur « Enregistrer le plan ».</p>}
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
