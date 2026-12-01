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

export type AnswerCase = 'covered' | 'partial' | 'planned' | 'not_in_course'

export type Citation = {
  ref: string
  source_type: 'transcript' | 'photo' | 'document'
  lecture_id: number | null
  lecture_number: number | null
  lecture_title: string | null
  start_ms: number | null
  document_id: number | null
  document_name: string | null
  page: number | null
  photo_id: number | null
  excerpt: string
}

export type AskResponse = {
  case: AnswerCase
  answer: string
  complement: string
  planned_chapter: string | null
  citations: Citation[]
}

export type ExplainMode = 'simpler' | 'example' | 'step_by_step'

export type Explanation = {
  id: number
  marker_id: number | null
  mode: ExplainMode | 'confused'
  excerpt: string
  content: string
  created_at: string
  citations: Citation[]
}

export type TaskKind = 'homework' | 'reading' | 'exam' | 'other'
export type TaskPriority = 'low' | 'normal' | 'high'

export type Task = {
  id: number
  title: string
  notes: string
  kind: TaskKind
  priority: TaskPriority
  status: 'todo' | 'done'
  due_date: string | null
  completed_at: string | null
  subject_id: number | null
  lecture_id: number | null
  suggestion_status: 'pending' | 'accepted' | 'rejected' | null
  evidence_quote: string | null
  evidence_ms: number | null
  created_at: string
}

export type TaskInput = {
  title: string
  notes?: string
  kind?: TaskKind
  priority?: TaskPriority
  due_date?: string | null
  subject_id?: number | null
  lecture_id?: number | null
}

export type Slot = {
  id: number
  subject_id: number
  weekday: number
  start_time: string
  end_time: string
  room: string
}

export type Today = {
  date: string
  slots: { slot: Slot; subject_name: string; subject_color: string; lecture_id: number | null }[]
  overdue: Task[]
  due_today: Task[]
  upcoming: Task[]
  upcoming_exams: Task[]
  pending_suggestions: Task[]
}

export type GlossaryTerm = { id: number; term: string; definition: string; added_by_ai: boolean }

export type SlotProposal = {
  subject_name: string
  subject_id: number | null
  weekday: number
  start_time: string
  end_time: string
  room: string
}

export type Flashcard = {
  id: number
  subject_id: number
  lecture_id: number | null
  front: string
  back: string
  interval_days: number
  repetitions: number
  due_on: string
}

export type Grade = 'again' | 'hard' | 'good' | 'easy'

export type QuizQuestion = {
  question: string
  choices: string[]
  answer_index: number
  explanation: string
  notion: string
}

export type Progress = {
  quiz_count: number
  average_percent: number | null
  recent_scores: number[]
  weak_notions: { notion: string; misses: number }[]
  cards_total: number
  cards_due: number
  cards_mastered: number
}

export type RevisionSheet = { content: string; lecture_count: number; created_at: string }
