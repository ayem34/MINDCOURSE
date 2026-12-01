import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { api, downloadFile } from '../lib/api'
import type { Lecture, NoteLevel } from '../lib/types'
import { ExplainDialog } from './Explain'
import NotesView, { type SourceHandlers } from './NotesView'
import { Button, EmptyState, ErrorBox, Spinner } from './ui'

/** Découpe les notes en sections (titres ## et ###) pour proposer « Explique-moi » sur chacune. */
function splitSections(markdown: string): string[] {
  const sections: string[] = []
  for (const line of markdown.split('\n')) {
    if (/^#{2,3} /.test(line) || sections.length === 0) sections.push(line)
    else sections[sections.length - 1] += `\n${line}`
  }
  return sections.filter((section) => section.trim())
}

const LEVELS: { id: NoteLevel; label: string; hint: string }[] = [
  { id: 'handout', label: 'Polycopié', hint: 'Clair et complet, comme un polycopié de Master' },
  { id: 'faithful', label: 'Fidèle', hint: 'Au plus près de ce que le professeur a dit' },
  { id: 'simple', label: 'Simplifié', hint: 'Mots simples, avec des exemples' },
]

export default function NotesPanel({ lecture, sources, actions }: { lecture: Lecture; sources: SourceHandlers; actions?: React.ReactNode }) {
  const queryClient = useQueryClient()
  const [level, setLevel] = useState<NoteLevel>('handout')
  const [explaining, setExplaining] = useState<string | null>(null)
  const levels = useQuery({ queryKey: ['noteLevels', lecture.id], queryFn: () => api.noteLevels(lecture.id) })
  const available = levels.data?.includes(level) ?? false
  const notes = useQuery({
    queryKey: ['notes', lecture.id, level],
    queryFn: () => api.notes(lecture.id, level),
    enabled: available,
  })
  const exportWord = useMutation({ mutationFn: () => downloadFile(`/lectures/${lecture.id}/export.docx?level=${level}`, 'notes.docx') })
  const generate = useMutation({
    mutationFn: () => api.generateNotes(lecture.id, level),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['processing', lecture.id] }),
  })

  return (
    <div className="space-y-4">
      <div className="no-print flex flex-wrap items-center justify-between gap-2">
        <div className="flex rounded-lg border border-slate-200 bg-white p-0.5 text-sm">
          {LEVELS.map((option) => (
            <button
              key={option.id}
              onClick={() => setLevel(option.id)}
              title={option.hint}
              className={`rounded-md px-3 py-1.5 ${option.id === level ? 'bg-indigo-700 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
            >
              {option.label}
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          {available && (
            <>
              <Button variant="ghost" onClick={() => generate.mutate()} disabled={generate.isPending}>
                Réécrire
              </Button>
              <Button variant="secondary" onClick={() => exportWord.mutate()} disabled={exportWord.isPending}>
                Word
              </Button>
              <Button variant="secondary" onClick={() => window.print()} title="Choisis « Enregistrer en PDF » dans la fenêtre d'impression">
                PDF
              </Button>
            </>
          )}
          {actions}
        </div>
      </div>

      {generate.error && <ErrorBox error={generate.error} />}
      {exportWord.error && <ErrorBox error={exportWord.error} />}
      {levels.isLoading || (available && notes.isLoading) ? <Spinner /> : null}

      {!levels.isLoading && !available && (
        <EmptyState title={levels.data?.length ? `Pas encore de version « ${LEVELS.find((l) => l.id === level)?.label} »` : 'Pas encore de notes'}>
          {levels.data?.length ? (
            <Button className="mt-2" onClick={() => generate.mutate()} disabled={generate.isPending}>
              Rédiger cette version
            </Button>
          ) : (
            'Enregistre ou importe le cours : les notes sont rédigées automatiquement à la fin.'
          )}
        </EmptyState>
      )}

      {available && notes.data && (
        <article className="rounded-xl border border-slate-200 bg-white p-5 print:border-0 print:p-0">
          {splitSections(notes.data.content).map((section, index) => (
            <section key={index} className="group relative">
              <button
                onClick={() => setExplaining(section.replace(/\[\[[^\]]+\]\]/g, '').trim())}
                className="no-print absolute right-0 top-1 rounded-full bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800 opacity-80 hover:opacity-100 sm:opacity-0 sm:group-hover:opacity-100"
              >
                Explique-moi
              </button>
              <NotesView content={section} sources={sources} />
            </section>
          ))}
          <p className="no-print mt-6 border-t border-slate-100 pt-3 text-xs text-slate-500">
            Les étiquettes renvoient au passage du cours, à la photo ou à la page d'où vient chaque paragraphe. Les encadrés
            jaunes « Complément de l'IA » ne viennent pas du cours.
          </p>
        </article>
      )}
      {explaining && <ExplainDialog lectureId={lecture.id} excerpt={explaining} onClose={() => setExplaining(null)} />}
    </div>
  )
}
