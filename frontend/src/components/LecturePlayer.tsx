import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react'

import { api } from '../lib/api'
import { formatDuration } from '../lib/format'
import type { AudioChunk } from '../lib/types'
import { Button } from './ui'

export type PlayerHandle = { playAt: (offsetMs: number) => void }

/**
 * Lecteur d'un cours entier, fait de tranches d'1 minute.
 * Enchaîne les tranches automatiquement ; playAt(ms) saute à un moment précis
 * (utilisé par les citations « minute 32 » et la transcription).
 */
const LecturePlayer = forwardRef<PlayerHandle, { chunks: AudioChunk[] }>(function LecturePlayer({ chunks }, ref) {
  const audio = useRef<HTMLAudioElement>(null)
  const urls = useRef(new Map<number, string>())
  const [index, setIndex] = useState<number | null>(null)
  const [position, setPosition] = useState(0)
  const total = chunks.reduce((sum, c) => sum + c.duration_ms, 0)

  useEffect(() => {
    const cache = urls.current
    return () => cache.forEach((url) => URL.revokeObjectURL(url))
  }, [])

  async function urlFor(chunk: AudioChunk) {
    let url = urls.current.get(chunk.id)
    if (!url) {
      url = URL.createObjectURL(await api.chunkAudio(chunk.id))
      urls.current.set(chunk.id, url)
    }
    return url
  }

  async function load(chunkIndex: number, secondsIntoChunk: number) {
    const element = audio.current
    const chunk = chunks[chunkIndex]
    if (!element || !chunk) return
    setIndex(chunkIndex)
    element.src = await urlFor(chunk)
    element.currentTime = secondsIntoChunk
    await element.play().catch(() => undefined)
  }

  useImperativeHandle(ref, () => ({
    playAt(offsetMs: number) {
      const chunkIndex = chunks.findIndex((c) => offsetMs < c.started_at_ms + c.duration_ms)
      const target = chunkIndex === -1 ? chunks.length - 1 : chunkIndex
      if (target < 0) return
      void load(target, Math.max(0, (offsetMs - chunks[target].started_at_ms) / 1000))
    },
  }))

  if (chunks.length === 0) return null

  return (
    <div className="space-y-2 rounded-xl border border-slate-200 bg-white p-3">
      <div className="flex items-center justify-between gap-3 text-sm text-slate-600">
        <span>Audio du cours · {formatDuration(total)}</span>
        {index === null ? (
          <Button variant="secondary" onClick={() => void load(0, 0)}>Écouter</Button>
        ) : (
          <span className="font-mono tabular-nums">{formatDuration(position)}</span>
        )}
      </div>
      <audio
        ref={audio}
        controls
        className={index === null ? 'hidden' : 'w-full'}
        onTimeUpdate={(e) => index !== null && setPosition(chunks[index].started_at_ms + e.currentTarget.currentTime * 1000)}
        onEnded={() => index !== null && index + 1 < chunks.length && void load(index + 1, 0)}
      />
    </div>
  )
})

export default LecturePlayer
