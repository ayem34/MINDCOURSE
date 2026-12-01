import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { api } from '../lib/api'
import type { Flashcard, Grade } from '../lib/types'
import NotesView from './NotesView'
import { Button, EmptyState } from './ui'

const GRADES: { id: Grade; label: string; hint: string; variant: 'danger' | 'secondary' | 'primary' }[] = [
  { id: 'again', label: 'Oublié', hint: 'demain', variant: 'danger' },
  { id: 'hard', label: 'Difficile', hint: 'bientôt', variant: 'secondary' },
  { id: 'good', label: 'Bien', hint: 'plus tard', variant: 'primary' },
  { id: 'easy', label: 'Facile', hint: 'bien plus tard', variant: 'secondary' },
]

/** Séance de révision : recto, on réfléchit, verso, on note sa réponse. */
export default function FlashcardSession({ cards }: { cards: Flashcard[] }) {
  const queryClient = useQueryClient()
  const [queue] = useState(cards)
  const [index, setIndex] = useState(0)
  const [revealed, setRevealed] = useState(false)
  const review = useMutation({
    mutationFn: ({ card, grade }: { card: Flashcard; grade: Grade }) => api.reviewCard(card.id, grade),
    onSuccess: () => {
      setRevealed(false)
      setIndex((i) => i + 1)
    },
  })

  if (!queue.length) return <EmptyState title="Aucune carte à revoir aujourd'hui">Reviens demain, ou crée tes propres cartes.</EmptyState>

  if (index >= queue.length) {
    return (
      <EmptyState title={`Bravo, ${queue.length} carte${queue.length > 1 ? 's' : ''} revue${queue.length > 1 ? 's' : ''} !`}>
        <Button
          className="mt-3"
          variant="secondary"
          onClick={() => {
            for (const key of ['dueCards', 'progress', 'cards']) void queryClient.invalidateQueries({ queryKey: [key] })
          }}
        >
          Terminer
        </Button>
      </EmptyState>
    )
  }

  const card = queue[index]
  return (
    <div className="space-y-4">
      <div className="flex justify-between text-sm text-slate-500">
        <span>Carte {index + 1} / {queue.length}</span>
      </div>
      <div className="min-h-48 rounded-2xl border border-slate-200 bg-white p-6 text-center">
        <div className="text-lg"><NotesView content={card.front} /></div>
        {revealed && (
          <div className="mt-4 border-t border-slate-100 pt-4 text-left">
            <NotesView content={card.back} />
          </div>
        )}
      </div>
      {!revealed ? (
        <Button className="w-full py-3" onClick={() => setRevealed(true)}>Voir la réponse</Button>
      ) : (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {GRADES.map((grade) => (
            <Button key={grade.id} variant={grade.variant} className="flex-col py-3" disabled={review.isPending} onClick={() => review.mutate({ card, grade: grade.id })}>
              <span>{grade.label}</span>
              <span className="text-xs opacity-75">{grade.hint}</span>
            </Button>
          ))}
        </div>
      )}
    </div>
  )
}
