import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'

import { api } from '../lib/api'
import type { Lecture } from '../lib/types'
import { Button } from './ui'

const isActive = (status?: string) => status === 'queued' || status === 'running'

/** État du traitement IA (transcription, notes…), actualisé toutes les 3 s tant qu'il tourne. */
export default function ProcessingBanner({ lecture }: { lecture: Lecture }) {
  const queryClient = useQueryClient()
  const job = useQuery({
    queryKey: ['processing', lecture.id],
    queryFn: () => api.processing(lecture.id),
    refetchInterval: (query) => (isActive(query.state.data?.status) ? 3000 : false),
  })
  const relaunch = useMutation({
    mutationFn: () => api.processLecture(lecture.id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['processing', lecture.id] }),
  })

  // À la fin d'un traitement, on recharge la séance, les notes et la transcription.
  const wasActive = useRef(false)
  const status = job.data?.status
  useEffect(() => {
    if (isActive(status)) wasActive.current = true
    else if (wasActive.current) {
      wasActive.current = false
      for (const key of ['lecture', 'notes', 'noteLevels', 'transcript', 'photos', 'tasks', 'suggestions']) {
        void queryClient.invalidateQueries({ queryKey: [key, lecture.id] })
      }
      void queryClient.invalidateQueries({ queryKey: ['tasks'] })
    }
  }, [status, lecture.id, queryClient])

  if (!job.data) return null

  if (isActive(job.data.status)) {
    return (
      <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-4">
        <div className="flex items-center justify-between text-sm text-indigo-900">
          <span className="font-medium">{job.data.kind === 'lecture' ? 'Préparation de tes notes…' : 'Rédaction en cours…'}</span>
          <span>{job.data.progress} %</span>
        </div>
        <div className="mt-2 h-2 overflow-hidden rounded-full bg-indigo-100">
          <div className="h-full rounded-full bg-indigo-600 transition-all" style={{ width: `${Math.max(5, job.data.progress)}%` }} />
        </div>
        <p className="mt-2 text-xs text-indigo-800">{job.data.step} · tu peux quitter cette page, le travail continue.</p>
      </div>
    )
  }

  if (job.data.status === 'failed') {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-900">
        <p className="font-medium">Le traitement n'a pas abouti.</p>
        <p className="mt-1 text-sm">{job.data.error}</p>
        <Button className="mt-3" onClick={() => relaunch.mutate()} disabled={relaunch.isPending}>
          Relancer (ce qui est déjà fait est conservé)
        </Button>
      </div>
    )
  }
  return null
}
