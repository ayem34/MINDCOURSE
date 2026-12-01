import { useMutation, useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router'

import { api } from '../lib/api'
import { citationLabel, citationLink } from '../lib/citations'
import type { AnswerCase, AskResponse, Citation, Subject } from '../lib/types'
import NotesView from './NotesView'
import SourceViewer, { type OpenSource } from './SourceViewer'
import { Badge, Button, ErrorBox, Textarea } from './ui'

type Turn = { question: string; response: AskResponse }

const CASES: Record<AnswerCase, { label: string; tone: 'green' | 'indigo' | 'amber' | 'slate' }> = {
  covered: { label: 'Dit en cours', tone: 'green' },
  partial: { label: 'En partie dans tes cours', tone: 'indigo' },
  planned: { label: 'Pas encore vu en cours', tone: 'amber' },
  not_in_course: { label: 'Non trouvé dans tes cours', tone: 'slate' },
}

const SUGGESTIONS = [
  'Explique-moi plus simplement la dernière séance',
  'Quelle est la différence entre … et … ?',
  'Donne-moi un exemple chiffré de …',
]

function Answer({ turn, onOpenDocument }: { turn: Turn; onOpenDocument: (citation: Citation) => void }) {
  const navigate = useNavigate()
  const { response } = turn
  const byRef = new Map(response.citations.map((c) => [c.ref, c]))
  const open = (ref: string) => {
    const citation = byRef.get(ref)
    if (!citation) return
    if (citation.source_type === 'document') return onOpenDocument(citation)
    const link = citationLink(citation)
    if (link) navigate(link)
  }
  const sources = {
    citationLabel: (ref: string) => {
      const citation = byRef.get(ref)
      return citation ? citationLabel(citation) : undefined
    },
    onCitation: open,
  }
  const status = CASES[response.case]

  return (
    <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-4">
      <Badge tone={status.tone}>{response.case === 'planned' && response.planned_chapter ? `${status.label} · prévu : ${response.planned_chapter}` : status.label}</Badge>
      {response.answer && <NotesView content={response.answer} sources={sources} />}
      {response.complement && (
        <div className="rounded-r-lg border-l-4 border-amber-400 bg-amber-50 px-4 py-2">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-amber-800">Complément de l'IA (pas dit en cours)</p>
          <NotesView content={response.complement} sources={sources} />
        </div>
      )}
      {response.citations.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer text-slate-500">Voir les {response.citations.length} passage(s) cité(s)</summary>
          <ul className="mt-2 space-y-2">
            {response.citations.map((citation) => (
              <li key={citation.ref} className="rounded-lg bg-slate-50 p-2">
                <button className="font-medium text-indigo-700 hover:underline" onClick={() => open(citation.ref)}>
                  {citationLabel(citation)}
                </button>
                <p className="mt-1 text-slate-600">{citation.excerpt}</p>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}

/** Discussion avec l'assistant d'une matière (éventuellement limitée à une séance). */
export default function AssistantChat({ subject }: { subject: Subject }) {
  const [turns, setTurns] = useState<Turn[]>([])
  const [question, setQuestion] = useState('')
  const [scope, setScope] = useState<number | ''>('')
  const [openSource, setOpenSource] = useState<OpenSource | null>(null)
  const lectures = useQuery({ queryKey: ['lectures', subject.id], queryFn: () => api.lectures(subject.id) })

  const ask = useMutation({
    mutationFn: (text: string) =>
      api.ask(subject.id, {
        question: text,
        lecture_id: scope === '' ? null : scope,
        history: turns.slice(-3).flatMap((t) => [
          { role: 'user' as const, content: t.question },
          { role: 'assistant' as const, content: `${t.response.answer}\n${t.response.complement}`.trim() },
        ]),
      }),
    onSuccess: (response, text) => {
      setTurns((previous) => [...previous, { question: text, response }])
      setQuestion('')
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (question.trim().length >= 2) ask.mutate(question.trim())
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-600">
        L'assistant répond à partir de tes séances, photos et documents de <strong>{subject.name}</strong>. Il distingue ce qui a été dit en
        cours, ce qui est prévu au plan et ce qu'il ajoute lui-même.
      </p>

      {turns.length === 0 && (
        <div className="flex flex-wrap gap-2">
          {SUGGESTIONS.map((suggestion) => (
            <button key={suggestion} onClick={() => setQuestion(suggestion)} className="rounded-full border border-slate-200 bg-white px-3 py-1 text-sm text-slate-600 hover:bg-slate-50">
              {suggestion}
            </button>
          ))}
        </div>
      )}

      <div className="space-y-4">
        {turns.map((turn, index) => (
          <div key={index} className="space-y-2">
            <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-indigo-700 px-4 py-2 text-white">{turn.question}</p>
            <Answer
              turn={turn}
              onOpenDocument={(c) => c.document_id && c.page && setOpenSource({ kind: 'doc', documentId: c.document_id, page: c.page })}
            />
          </div>
        ))}
        {ask.isPending && <p className="text-sm text-slate-500">L'assistant cherche dans tes cours…</p>}
      </div>

      {ask.error && <ErrorBox error={ask.error} />}

      <form onSubmit={submit} className="space-y-2 rounded-xl border border-slate-200 bg-white p-3">
        <Textarea
          rows={2}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Pose ta question sur le cours…"
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) submit(e)
          }}
        />
        <div className="flex flex-wrap items-center justify-between gap-2">
          <select value={scope} onChange={(e) => setScope(e.target.value ? Number(e.target.value) : '')} className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm">
            <option value="">Toute la matière</option>
            {lectures.data?.map((lecture) => (
              <option key={lecture.id} value={lecture.id}>
                Séance {lecture.number} : {lecture.title}
              </option>
            ))}
          </select>
          <div className="flex gap-2">
            {turns.length > 0 && <Button type="button" variant="ghost" onClick={() => setTurns([])}>Nouvelle discussion</Button>}
            <Button type="submit" disabled={ask.isPending || question.trim().length < 2}>Envoyer</Button>
          </div>
        </div>
      </form>

      {openSource && <SourceViewer lectureId={0} source={openSource} onClose={() => setOpenSource(null)} />}
    </div>
  )
}
