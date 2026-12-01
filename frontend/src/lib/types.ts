// Types renvoyés par l'API (miroir des schémas Pydantic du backend).

export type HealthResponse = {
  status: 'ok'
  app: string
  environment: string
  database: 'ok' | 'indisponible'
}

export type TokenPair = {
  access_token: string
  refresh_token: string
  token_type: 'bearer'
}

export type User = {
  id: number
  email: string
  full_name: string
}

export type Chapter = {
  id: number
  position: number
  title: string
}

export type Subject = {
  id: number
  name: string
  teacher: string | null
  color: string
  created_at: string
  lecture_count: number
  chapters: Chapter[]
}

export type LectureStatus = 'draft' | 'recording' | 'processing' | 'ready' | 'failed'

export type Lecture = {
  id: number
  subject_id: number
  chapter_id: number | null
  number: number
  title: string
  held_on: string
  status: LectureStatus
  personal_notes: string
  created_at: string
}

export type AudioChunk = {
  id: number
  sequence: number
  started_at_ms: number
  duration_ms: number
  size_bytes: number
}

export type RecordingSummary = {
  chunk_count: number
  total_duration_ms: number
  next_sequence: number
  chunks: AudioChunk[]
}

export type MarkerKind = 'important' | 'confused'

export type Marker = {
  id: number
  kind: MarkerKind
  offset_ms: number
  note: string
  created_at: string
}

export type Photo = {
  id: number
  offset_ms: number | null
  extracted_text: string | null
  created_at: string
}

export type DocumentStatus = 'pending' | 'ready' | 'failed'

export type CourseDocument = {
  id: number
  subject_id: number
  lecture_id: number | null
  filename: string
  kind: 'pdf' | 'docx' | 'pptx' | 'txt' | 'image'
  size_bytes: number
  status: DocumentStatus
  error: string | null
  page_count: number
  created_at: string
}

export type DocumentPage = { number: number; text: string }

export type NoteLevel = 'faithful' | 'handout' | 'simple'

export type LectureNote = { level: NoteLevel; content: string; created_at: string }

export type TranscriptSegment = { id: number; start_ms: number; end_ms: number; text: string }

export type JobStatus = 'queued' | 'running' | 'done' | 'failed'

export type ProcessingJob = {
  id: number
  kind: string
  status: JobStatus
  step: string
  progress: number
  error: string | null
  created_at: string
  finished_at: string | null
}
