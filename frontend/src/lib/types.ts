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
