// Enregistreur par tranches d'1 minute.
//
// Toutes les 60 secondes, on arrête le MediaRecorder et on en démarre un nouveau :
// chaque tranche est ainsi un fichier audio complet et autonome, qui peut être
// envoyé et transcrit seul. Si le micro est coupé (passage sur une autre appli,
// écran verrouillé), seule la minute en cours est concernée, et elle est quand
// même sauvegardée jusqu'à l'instant de la coupure.

const CHUNK_MS = 60_000
const BITRATE = 24_000

export type Chunk = { sequence: number; startedAtMs: number; durationMs: number; blob: Blob }
export type RecorderState = 'idle' | 'recording' | 'interrupted' | 'stopped'

type Options = {
  firstSequence: number
  startOffsetMs: number
  onChunk: (chunk: Chunk) => void
  onStateChange: (state: RecorderState) => void
}

function pickMimeType(): string {
  const candidates = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']
  return candidates.find((type) => MediaRecorder.isTypeSupported(type)) ?? ''
}

export function recordingSupported(): boolean {
  return typeof window !== 'undefined' && 'MediaRecorder' in window && !!navigator.mediaDevices?.getUserMedia
}

export class ChunkedRecorder {
  private stream: MediaStream | null = null
  private recorder: MediaRecorder | null = null
  private timer: number | null = null
  private wakeLock: WakeLockSentinel | null = null
  private chunkStartedAt = 0
  private nextSequence: number
  private offsetMs: number
  private state: RecorderState = 'idle'
  private readonly mimeType = pickMimeType()
  private readonly options: Options

  constructor(options: Options) {
    this.options = options
    this.nextSequence = options.firstSequence
    this.offsetMs = options.startOffsetMs
    document.addEventListener('visibilitychange', this.onVisibilityChange)
  }

  /** Position actuelle dans le cours, en millisecondes (sert aux marqueurs et photos). */
  elapsedMs(): number {
    return this.offsetMs + (this.state === 'recording' ? performance.now() - this.chunkStartedAt : 0)
  }

  getState(): RecorderState {
    return this.state
  }

  async start(): Promise<void> {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    })
    // Si le système coupe le micro, la piste se termine : on le détecte ici.
    this.stream.getAudioTracks().forEach((track) => track.addEventListener('ended', () => this.interrupt()))
    await this.keepScreenOn()
    this.setState('recording')
    this.startChunk()
  }

  /** Reprend après une coupure : nouveau flux micro, la numérotation continue. */
  async resume(): Promise<void> {
    this.releaseStream()
    await this.start()
  }

  /** Arrête définitivement et sauvegarde la dernière tranche. */
  async stop(): Promise<void> {
    this.setState('stopped')
    await this.closeChunk()
    this.releaseStream()
    void this.wakeLock?.release().catch(() => undefined)
    this.wakeLock = null
    document.removeEventListener('visibilitychange', this.onVisibilityChange)
  }

  private startChunk() {
    if (!this.stream || this.state !== 'recording') return
    const recorder = new MediaRecorder(this.stream, {
      mimeType: this.mimeType || undefined,
      audioBitsPerSecond: BITRATE,
    })
    const parts: Blob[] = []
    const startedAt = performance.now()
    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) parts.push(event.data)
    }
    recorder.onstop = () => {
      const durationMs = Math.round(performance.now() - startedAt)
      const blob = new Blob(parts, { type: recorder.mimeType || this.mimeType || 'audio/webm' })
      if (blob.size > 0 && durationMs >= 500) {
        this.options.onChunk({ sequence: this.nextSequence, startedAtMs: Math.round(this.offsetMs), durationMs, blob })
        this.nextSequence += 1
        this.offsetMs += durationMs
      }
      if (this.state === 'recording') this.startChunk()
    }
    recorder.onerror = () => this.interrupt()
    this.recorder = recorder
    this.chunkStartedAt = startedAt
    recorder.start()
    this.timer = window.setTimeout(() => void this.closeChunk(), CHUNK_MS)
  }

  /** Termine la tranche en cours ; la suivante démarre dans onstop si on enregistre encore. */
  private closeChunk(): Promise<void> {
    if (this.timer !== null) window.clearTimeout(this.timer)
    this.timer = null
    const recorder = this.recorder
    this.recorder = null
    if (!recorder || recorder.state === 'inactive') return Promise.resolve()
    return new Promise((resolve) => {
      recorder.addEventListener('stop', () => resolve(), { once: true })
      recorder.stop()
    })
  }

  private interrupt() {
    if (this.state !== 'recording') return
    this.setState('interrupted')
    void this.closeChunk()
  }

  private onVisibilityChange = () => {
    if (document.visibilityState !== 'visible') return
    void this.keepScreenOn()
    const track = this.stream?.getAudioTracks()[0]
    if (this.state === 'recording' && (!track || track.readyState === 'ended' || track.muted)) this.interrupt()
  }

  private async keepScreenOn() {
    try {
      if ('wakeLock' in navigator && (this.state === 'recording' || this.state === 'idle')) {
        this.wakeLock = await navigator.wakeLock.request('screen')
      }
    } catch {
      // Refusé (batterie faible, navigateur non compatible) : l'enregistrement continue quand même.
    }
  }

  private releaseStream() {
    this.stream?.getTracks().forEach((track) => track.stop())
    this.stream = null
  }

  private setState(state: RecorderState) {
    this.state = state
    this.options.onStateChange(state)
  }
}
