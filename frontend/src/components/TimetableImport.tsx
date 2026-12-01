import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'

import { api } from '../lib/api'
import { WEEKDAYS, formatHour } from '../lib/format'
import type { SlotProposal } from '../lib/types'
import { Button, Card, ErrorBox } from './ui'

type Row = SlotProposal & { keep: boolean; choice: number | 'new' }

/** Lit un emploi du temps en photo, puis laisse vérifier les créneaux avant de les ajouter. */
export default function TimetableImport() {
  const queryClient = useQueryClient()
  const input = useRef<HTMLInputElement>(null)
  const subjects = useQuery({ queryKey: ['subjects'], queryFn: api.subjects })
  const [rows, setRows] = useState<Row[] | null>(null)

  const extract = useMutation({
    mutationFn: api.extractTimetable,
    onSuccess: (proposals) => setRows(proposals.map((p) => ({ ...p, keep: true, choice: p.subject_id ?? 'new' }))),
  })

  const save = useMutation({
    mutationFn: async (selected: Row[]) => {
      // Une matière nouvelle n'est créée qu'une fois, même si elle a plusieurs créneaux.
      const created = new Map<string, number>()
      for (const row of selected) {
        let subjectId = row.choice === 'new' ? created.get(row.subject_name.toLowerCase()) : row.choice
        if (subjectId === undefined) {
          subjectId = (await api.createSubject({ name: row.subject_name })).id
          created.set(row.subject_name.toLowerCase(), subjectId)
        }
        await api.createSlot({ subject_id: subjectId, weekday: row.weekday, start_time: row.start_time, end_time: row.end_time, room: row.room })
      }
    },
    onSuccess: () => {
      setRows(null)
      for (const key of ['timetable', 'subjects', 'today']) void queryClient.invalidateQueries({ queryKey: [key] })
    },
  })

  const update = (index: number, change: Partial<Row>) => setRows((current) => current!.map((row, i) => (i === index ? { ...row, ...change } : row)))

  return (
    <Card className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-slate-600">Gagne du temps : prends ton emploi du temps en photo, l'IA lit les créneaux.</p>
        <input
          ref={input}
          type="file"
          accept="image/*,.pdf,.docx,.txt"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0]
            if (file) extract.mutate(file)
            e.target.value = ''
          }}
        />
        <Button variant="secondary" onClick={() => input.current?.click()} disabled={extract.isPending}>
          {extract.isPending ? 'Lecture…' : 'Importer une photo'}
        </Button>
      </div>
      {extract.error && <ErrorBox error={extract.error} />}
      {rows?.length === 0 && <p className="text-sm text-slate-600">Aucun créneau lisible sur ce fichier.</p>}
      {!!rows?.length && (
        <>
          <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200">
            {rows.map((row, index) => (
              <li key={index} className="flex flex-wrap items-center gap-2 px-3 py-2 text-sm">
                <input type="checkbox" checked={row.keep} onChange={(e) => update(index, { keep: e.target.checked })} className="h-4 w-4 accent-indigo-700" aria-label="Garder ce créneau" />
                <span className="w-44">
                  {WEEKDAYS[row.weekday]} {formatHour(row.start_time)} – {formatHour(row.end_time)}
                </span>
                <select
                  value={row.choice}
                  onChange={(e) => update(index, { choice: e.target.value === 'new' ? 'new' : Number(e.target.value) })}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-1"
                  aria-label="Matière"
                >
                  <option value="new">Créer « {row.subject_name} »</option>
                  {subjects.data?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
                {row.room && <span className="text-slate-500">{row.room}</span>}
              </li>
            ))}
          </ul>
          {save.error && <ErrorBox error={save.error} />}
          <div className="flex gap-2">
            <Button onClick={() => save.mutate(rows.filter((r) => r.keep))} disabled={save.isPending || !rows.some((r) => r.keep)}>
              Ajouter {rows.filter((r) => r.keep).length} créneau(x)
            </Button>
            <Button variant="ghost" onClick={() => setRows(null)}>Annuler</Button>
          </div>
        </>
      )}
    </Card>
  )
}
