import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import { Button, ErrorBox, Spinner, Textarea } from '../components/ui'
import { api } from '../lib/api'
import { formatDuration } from '../lib/format'
import { enqueue, pendingFor, subscribe } from '../lib/offlineQueue'
import { ChunkedRecorder, recordingSupported, type RecorderState } from '../lib/recorder'

function usePendingCount(lectureId: number) {
  const [count, setCount] = useState(0)
  useEffect(() => {
    const update = () => void pendingFor(lectureId).then((items) => setCount(items.length))
    update()
    return subscribe(update)
  }, [lectureId])
  return count
}

function useOnline() {
  const [online, setOnline] = useState(navigator.onLine)
  useEffect(() => {
    const on = () => setOnline(true)
    const off = () => setOnline(false)
    window.addEventListener('online', on)
    window.addEventListener('offline', off)
    return () => {
      window.removeEventListener('online', on)
      window.removeEventListener('offline', off)
    }
  }, [])
  return online
}

/** Où reprendre : après les tranches déjà sur le serveur ET celles encore dans le téléphone. */
async function resumePoint(lectureId: number) {
  const server = await api.recording(lectureId)
  const local = (await pendingFor(lectureId)).filter((item) => item.kind === 'chunk')
  let sequence = server.next_sequence
  let offset = server.total_duration_ms
  for (const item of local) {
    if (item.kind !== 'chunk') continue
    if (item.sequence >= sequence) {
      sequence = item.sequence + 1
      offset = Math.max(offset, item.startedAtMs + item.durationMs)
    }
  }
  return { sequence, offset }
}

export default function RecordPage() {
  const lectureId = Number(useParams().lectureId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const lecture = useQuery({ queryKey: ['lecture', lectureId], queryFn: () => api.lecture(lectureId) })
  const recorder = useRef<ChunkedRecorder | null>(null)
  const [state, setState] = useState<RecorderState>('idle')
  const [elapsed, setElapsed] = useState(0)
  const [error, setError] = useState<unknown>(null)
  const [notes, setNotes] = useState<string | null>(null)
  const [flash, setFlash] = useState<string | null>(null)
  const photoInput = useRef<HTMLInputElement>(null)
  const pending = usePendingCount(lectureId)
  const online = useOnline()

  useEffect(() => {
    if (state !== 'recording') return
    const id = window.setInterval(() => setElapsed(recorder.current?.elapsedMs() ?? 0), 500)
    return () => window.clearInterval(id)
  }, [state])

  // Avertit avant de quitter la page pendant l'enregistrement.
  useEffect(() => {
    if (state !== 'recording' && state !== 'interrupted') return
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [state])

  useEffect(() => () => void recorder.current?.stop(), [])

  function showFlash(message: string) {
    setFlash(message)
    window.setTimeout(() => setFlash(null), 1500)
  }

  async function start() {
    setError(null)
    try {
      const { sequence, offset } = await resumePoint(lectureId)
      recorder.current = new ChunkedRecorder({
        firstSequence: sequence,
        startOffsetMs: offset,
        onChunk: (chunk) => void enqueue({ lectureId, kind: 'chunk', ...chunk, createdAt: Date.now() }),
        onStateChange: setState,
      })
      setElapsed(offset)
      await recorder.current.start()
    } catch (err) {
      setError(err instanceof DOMException && err.name === 'NotAllowedError'
        ? new Error('Autorise l’accès au micro dans ton navigateur pour enregistrer.')
        : err)
    }
  }

  async function resume() {
    try {
      await recorder.current?.resume()
    } catch (err) {
      setError(err)
    }
  }

  async function finish() {
    await recorder.current?.stop()
    await enqueue({ lectureId, kind: 'finish', createdAt: Date.now() })
    if (notes !== null && lecture.data && notes !== lecture.data.personal_notes) {
      await api.updateLecture(lectureId, { personal_notes: notes }).catch(() => undefined)
    }
    queryClient.invalidateQueries({ queryKey: ['lecture', lectureId] })
    navigate(`/seances/${lectureId}`)
  }

  function mark(kind: 'important' | 'confused') {
    void enqueue({ lectureId, kind: 'marker', markerKind: kind, offsetMs: recorder.current?.elapsedMs() ?? 0, createdAt: Date.now() })
    showFlash(kind === 'important' ? 'Marqué comme important' : 'Noté : à réexpliquer')
  }

  function addPhoto(file: File) {
    const offset = recorder.current && state !== 'idle' ? recorder.current.elapsedMs() : null
    void enqueue({ lectureId, kind: 'photo', offsetMs: offset, blob: file, createdAt: Date.now() })
    showFlash('Photo ajoutée')
  }

  if (lecture.isLoading) return <Spinner />
  if (!lecture.data) return <ErrorBox error={lecture.error} />
  if (!recordingSupported()) {
    return <ErrorBox error={new Error('Ce navigateur ne permet pas d’enregistrer. Utilise Chrome, Edge ou Firefox récent.')} />
  }

  const active = state === 'recording' || state === 'interrupted'
  return (
    <div className="mx-auto max-w-md space-y-5">
      <div>
        <Link to={`/seances/${lectureId}`} className="text-sm text-indigo-700 hover:underline">← Retour à la séance</Link>
        <h1 className="mt-2 text-xl font-semibold text-slate-900">{lecture.data.title}</h1>
      </div>

      <div className="rounded-2xl bg-slate-900 p-6 text-center text-white">
        <p className="text-sm uppercase tracking-wide text-slate-400">
          {state === 'recording' ? '● Enregistrement' : state === 'interrupted' ? 'Micro coupé' : 'Prêt'}
        </p>
        <p className="mt-2 font-mono text-5xl tabular-nums">{formatDuration(elapsed)}</p>
        <p className="mt-3 text-xs text-slate-400">
          {online ? 'En ligne' : 'Hors ligne : tout est gardé dans le téléphone'}
          {pending > 0 && ` · ${pending} élément${pending > 1 ? 's' : ''} à envoyer`}
        </p>
      </div>

      {state === 'interrupted' && (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-900">
          <p className="font-medium">L'enregistrement a été coupé.</p>
          <p className="text-sm">Tout ce qui précède est sauvegardé. Reprends pour continuer.</p>
          <Button className="mt-3 w-full" onClick={resume}>Reprendre l'enregistrement</Button>
        </div>
      )}

      {error !== null && <ErrorBox error={error} />}

      {state === 'idle' && (
        <Button className="w-full py-4 text-base" onClick={start}>Démarrer l'enregistrement</Button>
      )}

      {active && (
        <>
          <div className="grid grid-cols-2 gap-3">
            <Button variant="secondary" className="py-4" onClick={() => mark('important')}>★ Important</Button>
            <Button variant="secondary" className="py-4" onClick={() => mark('confused')}>? Pas compris</Button>
          </div>
          <input
            ref={photoInput}
            type="file"
            accept="image/*"
            capture="environment"
            hidden
            onChange={(e) => {
              const file = e.target.files?.[0]
              if (file) addPhoto(file)
              e.target.value = ''
            }}
          />
          <Button variant="secondary" className="w-full py-4" onClick={() => photoInput.current?.click()}>
            Photographier le tableau
          </Button>
          <Textarea
            rows={3}
            placeholder="Notes rapides…"
            value={notes ?? lecture.data.personal_notes}
            onChange={(e) => setNotes(e.target.value)}
          />
          <Button variant="danger" className="w-full py-3" onClick={finish}>Terminer le cours</Button>
          <p className="text-center text-xs text-slate-500">
            Garde l'écran allumé. Si tu changes d'application, l'enregistrement peut être coupé : tu pourras le reprendre.
          </p>
        </>
      )}

      {flash && (
        <div className="fixed inset-x-0 bottom-6 mx-auto w-fit rounded-full bg-slate-900 px-4 py-2 text-sm text-white shadow-lg">
          {flash}
        </div>
      )}
    </div>
  )
}
