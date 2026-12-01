import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { api } from '../lib/api'
import type { QuizQuestion, Subject } from '../lib/types'
import NotesView from './NotesView'
import { Button, ErrorBox, Spinner } from './ui'

type Answered = QuizQuestion & { chosen_index: number | null }

function Runner({ subject, questions, onDone }: { subject: Subject; questions: QuizQuestion[]; onDone: () => void }) {
  const queryClient = useQueryClient()
  const [answers, setAnswers] = useState<Answered[]>([])
  const [chosen, setChosen] = useState<number | null>(null)
  const save = useMutation({
    mutationFn: (all: Answered[]) => api.saveAttempt(subject.id, all),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['progress', subject.id] }),
  })

  const index = answers.length
  if (index >= questions.length) {
    const score = answers.filter((a) => a.chosen_index === a.answer_index).length
    const missed = answers.filter((a) => a.chosen_index !== a.answer_index)
    return (
      <div className="space-y-4">
        <div className="rounded-2xl bg-slate-900 p-6 text-center text-white">
          <p className="text-sm text-slate-400">Score</p>
          <p className="text-4xl font-semibold">{score} / {questions.length}</p>
        </div>
        {missed.length > 0 && (
          <div className="space-y-2">
            <h3 className="font-semibold text-slate-900">À revoir</h3>
            {missed.map((a, i) => (
              <div key={i} className="rounded-xl border border-slate-200 bg-white p-3 text-sm">
                <NotesView content={a.question} />
                <p className="text-emerald-800">Réponse : <span className="inline-block"><NotesView content={a.choices[a.answer_index]} /></span></p>
                {a.explanation && <div className="text-slate-600"><NotesView content={a.explanation} /></div>}
              </div>
            ))}
          </div>
        )}
        {save.error && <ErrorBox error={save.error} />}
        <Button onClick={onDone}>Terminer</Button>
      </div>
    )
  }

  const question = questions[index]
  const answered = chosen !== null
  function next() {
    const all = [...answers, { ...question, chosen_index: chosen }]
    setAnswers(all)
    setChosen(null)
    if (all.length === questions.length) save.mutate(all)
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-500">Question {index + 1} / {questions.length}{question.notion && ` · ${question.notion}`}</p>
      <div className="rounded-xl border border-slate-200 bg-white p-4 font-medium"><NotesView content={question.question} /></div>
      <ul className="space-y-2">
        {question.choices.map((choice, i) => {
          const tone = !answered
            ? 'border-slate-200 bg-white hover:bg-slate-50'
            : i === question.answer_index
              ? 'border-emerald-400 bg-emerald-50'
              : i === chosen
                ? 'border-red-400 bg-red-50'
                : 'border-slate-200 bg-white opacity-60'
          return (
            <li key={i}>
              <button disabled={answered} onClick={() => setChosen(i)} className={`w-full rounded-xl border px-4 py-3 text-left ${tone}`}>
                <NotesView content={choice} />
              </button>
            </li>
          )
        })}
      </ul>
      {answered && (
        <div className="space-y-3">
          {question.explanation && <div className="rounded-lg bg-slate-50 p-3 text-sm text-slate-700"><NotesView content={question.explanation} /></div>}
          <Button onClick={next}>{index + 1 === questions.length ? 'Voir mon score' : 'Question suivante'}</Button>
        </div>
      )}
    </div>
  )
}

/** Choix du quiz (séances, nombre de questions), puis questions une par une. */
export default function QuizRunner({ subject }: { subject: Subject }) {
  const lectures = useQuery({ queryKey: ['lectures', subject.id], queryFn: () => api.lectures(subject.id) })
  const [selected, setSelected] = useState<number[]>([])
  const [count, setCount] = useState(8)
  const [focusWeak, setFocusWeak] = useState(false)
  const quiz = useMutation({ mutationFn: () => api.quiz(subject.id, { lecture_ids: selected, count, focus_weak: focusWeak }) })

  if (quiz.data) return <Runner subject={subject} questions={quiz.data.questions} onDone={() => quiz.reset()} />

  const ready = lectures.data?.filter((l) => l.status === 'ready') ?? []
  return (
    <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-4">
      <p className="font-medium text-slate-900">Quiz</p>
      <div className="flex flex-wrap gap-2">
        {ready.map((lecture) => (
          <label key={lecture.id} className={`cursor-pointer rounded-full border px-3 py-1 text-sm ${selected.includes(lecture.id) ? 'border-indigo-600 bg-indigo-50 text-indigo-800' : 'border-slate-200 text-slate-600'}`}>
            <input
              type="checkbox"
              hidden
              checked={selected.includes(lecture.id)}
              onChange={(e) => setSelected(e.target.checked ? [...selected, lecture.id] : selected.filter((id) => id !== lecture.id))}
            />
            Séance {lecture.number}
          </label>
        ))}
      </div>
      <p className="text-xs text-slate-500">{selected.length ? `${selected.length} séance(s) choisie(s)` : 'Aucune séance cochée : toute la matière.'}</p>
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <label className="flex items-center gap-2">
          Questions
          <select value={count} onChange={(e) => setCount(Number(e.target.value))} className="rounded-lg border border-slate-300 px-2 py-1">
            {[5, 8, 10, 15, 20].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={focusWeak} onChange={(e) => setFocusWeak(e.target.checked)} className="accent-indigo-700" />
          Insister sur mes points faibles
        </label>
      </div>
      {quiz.isPending && <Spinner label="Préparation du quiz…" />}
      {quiz.error && <ErrorBox error={quiz.error} />}
      <Button onClick={() => quiz.mutate()} disabled={quiz.isPending || ready.length === 0}>Lancer le quiz</Button>
      {ready.length === 0 && <p className="text-sm text-slate-500">Il faut au moins une séance avec des notes rédigées.</p>}
    </div>
  )
}
