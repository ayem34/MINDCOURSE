import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState, type RefObject } from 'react'
import { Link } from 'react-router'

import { api } from '../lib/api'
import { formatDuration } from '../lib/format'
import { pendingFor, subscribe } from '../lib/offlineQueue'
import type { Lecture } from '../lib/types'
import AuthImage from './AuthImage'
import LecturePlayer, { type PlayerHandle } from './LecturePlayer'
import { Button, Card, ErrorBox } from './ui'

function usePending(lectureId: number) {
  const [count, setCount] = useState(0)
  useEffect(() => {
    const update = () => void pendingFor(lectureId).then((items) => setCount(items.length))
    update()
    return subscribe(update)
  }, [lectureId])
  return count
}

/** Audio, marqueurs et photos d'une séance. */
export default function CapturePanel({ lecture, player }: { lecture: Lecture; player: RefObject<PlayerHandle | null> }) {
  const queryClient = useQueryClient()
  const audioInput = useRef<HTMLInputElement>(null)
  const pending = usePending(lecture.id)
  const recording = useQuery({ queryKey: ['recording', lecture.id], queryFn: () => api.recording(lecture.id) })
  const markers = useQuery({ queryKey: ['markers', lecture.id], queryFn: () => api.markers(lecture.id) })
  const photos = useQuery({ queryKey: ['photos', lecture.id], queryFn: () => api.photos(lecture.id) })

  // Quand la file d'envoi se vide, on recharge ce qui vient d'arriver sur le serveur.
  useEffect(() => {
    if (pending === 0) {
      for (const key of ['recording', 'markers', 'photos', 'lecture']) {
        void queryClient.invalidateQueries({ queryKey: [key, lecture.id] })
      }
    }
  }, [pending, lecture.id, queryClient])

  const importAudio = useMutation({
    mutationFn: (file: File) => api.importAudio(lecture.id, file),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['recording', lecture.id] })
      void queryClient.invalidateQueries({ queryKey: ['lecture', lecture.id] })
    },
  })
  const removeMarker = useMutation({
    mutationFn: api.deleteMarker,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['markers', lecture.id] }),
  })
  const removePhoto = useMutation({
    mutationFn: api.deletePhoto,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['photos', lecture.id] }),
  })

  const hasAudio = (recording.data?.chunk_count ?? 0) > 0

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-semibold text-slate-900">Enregistrement</h2>
          <p className="text-sm text-slate-600">
            {hasAudio ? `${formatDuration(recording.data!.total_duration_ms)} enregistrées` : 'Pas encore d’audio'}
            {pending > 0 && ` · ${pending} élément${pending > 1 ? 's' : ''} en attente d’envoi`}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to={`/seances/${lecture.id}/enregistrer`}>
            <Button>{hasAudio ? 'Continuer l’enregistrement' : 'Enregistrer le cours'}</Button>
          </Link>
          <input
            ref={audioInput}
            type="file"
            accept="audio/*"
            hidden
            onChange={(e) => {
              const file = e.target.files?.[0]
              if (file) importAudio.mutate(file)
              e.target.value = ''
            }}
          />
          <Button variant="secondary" onClick={() => audioInput.current?.click()} disabled={importAudio.isPending}>
            {importAudio.isPending ? 'Import en cours…' : 'Importer un audio'}
          </Button>
        </div>
      </div>
      {importAudio.error && <ErrorBox error={importAudio.error} />}

      {recording.data && <LecturePlayer ref={player} chunks={recording.data.chunks} />}

      {!!markers.data?.length && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-700">Marqueurs</h3>
          <ul className="flex flex-wrap gap-2">
            {markers.data.map((marker) => (
              <li key={marker.id} className="flex items-center gap-1 rounded-full bg-slate-100 py-1 pl-3 pr-1 text-sm">
                <button onClick={() => player.current?.playAt(Math.max(0, marker.offset_ms - 10_000))} className="hover:underline">
                  {marker.kind === 'important' ? '★ Important' : '? Pas compris'} · {formatDuration(marker.offset_ms)}
                </button>
                <button onClick={() => removeMarker.mutate(marker.id)} className="rounded-full px-2 text-slate-400 hover:text-slate-700" aria-label="Supprimer le marqueur">
                  ✕
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {!!photos.data?.length && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-700">Photos du tableau</h3>
          <ul className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {photos.data.map((photo) => (
              <li key={photo.id} className="group relative">
                <AuthImage
                  queryKey={['photoFile', photo.id]}
                  load={() => api.photoFile(photo.id)}
                  alt="Photo du tableau"
                  className="aspect-[4/3] w-full rounded-lg object-cover"
                />
                <span className="absolute bottom-1 left-1 rounded bg-black/60 px-1.5 text-xs text-white">
                  {photo.offset_ms !== null ? formatDuration(photo.offset_ms) : 'ajoutée'}
                </span>
                <button
                  onClick={() => confirm('Supprimer cette photo ?') && removePhoto.mutate(photo.id)}
                  className="absolute right-1 top-1 rounded bg-black/60 px-1.5 text-xs text-white"
                  aria-label="Supprimer la photo"
                >
                  ✕
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  )
}
