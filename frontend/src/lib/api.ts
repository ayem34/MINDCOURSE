// Point d'accès unique à l'API : toutes les requêtes passent par ici.
// Gère les jetons : si le jeton d'accès a expiré (401), on le renouvelle
// une fois avec le jeton de rafraîchissement, puis on rejoue la requête.

import type {
  AskResponse,
  Chapter,
  CourseDocument,
  DocumentPage,
  ExplainMode,
  Flashcard,
  Grade,
  Explanation,
  GlossaryTerm,
  HealthResponse,
  Lecture,
  LectureNote,
  Marker,
  NoteLevel,
  ProcessingJob,
  Progress,
  QuizQuestion,
  Photo,
  RecordingSummary,
  RevisionSheet,
  Slot,
  SlotProposal,
  Subject,
  Task,
  TaskInput,
  Today,
  TokenPair,
  TranscriptSegment,
  User,
} from './types'

const ACCESS_KEY = 'mindcourse.access'
const REFRESH_KEY = 'mindcourse.refresh'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export const tokens = {
  access: () => localStorage.getItem(ACCESS_KEY),
  refresh: () => localStorage.getItem(REFRESH_KEY),
  save(pair: TokenPair) {
    localStorage.setItem(ACCESS_KEY, pair.access_token)
    localStorage.setItem(REFRESH_KEY, pair.refresh_token)
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
  },
}

// Appelée quand la session ne peut plus être renouvelée (déconnexion forcée).
let onSessionExpired: () => void = () => {}
export function setSessionExpiredHandler(handler: () => void) {
  onSessionExpired = handler
}

let refreshing: Promise<boolean> | null = null

async function refreshTokens(): Promise<boolean> {
  const refresh = tokens.refresh()
  if (!refresh) return false
  // Une seule tentative de renouvellement à la fois, même si plusieurs requêtes échouent ensemble.
  refreshing ??= fetch('/api/v1/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refresh }),
  })
    .then(async (response) => {
      if (!response.ok) return false
      tokens.save((await response.json()) as TokenPair)
      return true
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

async function errorMessage(response: Response): Promise<string> {
  try {
    const body = await response.json()
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail) && body.detail[0]?.msg) return 'Certains champs sont invalides.'
  } catch {
    // corps vide ou non JSON
  }
  return `Erreur ${response.status}`
}

type RequestOptions = { method?: string; body?: unknown; form?: FormData; auth?: boolean }

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, form, auth = true } = options

  const send = () => {
    const headers: Record<string, string> = {}
    if (body !== undefined) headers['Content-Type'] = 'application/json'
    const access = tokens.access()
    if (auth && access) headers.Authorization = `Bearer ${access}`
    return fetch(`/api/v1${path}`, {
      method,
      headers,
      body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
    })
  }

  let response = await send()
  if (response.status === 401 && auth) {
    if (await refreshTokens()) {
      response = await send()
    } else {
      tokens.clear()
      onSessionExpired()
    }
  }
  if (!response.ok) throw new ApiError(response.status, await errorMessage(response))
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export async function requestBlob(path: string): Promise<Blob> {
  const send = () =>
    fetch(`/api/v1${path}`, { headers: { Authorization: `Bearer ${tokens.access() ?? ''}` } })
  let response = await send()
  if (response.status === 401 && (await refreshTokens())) response = await send()
  if (!response.ok) throw new ApiError(response.status, await errorMessage(response))
  return response.blob()
}

/** Télécharge un fichier protégé (export Word…) sous le nom donné par le serveur. */
export async function downloadFile(path: string, fallbackName: string): Promise<void> {
  const send = () => fetch(`/api/v1${path}`, { headers: { Authorization: `Bearer ${tokens.access() ?? ''}` } })
  let response = await send()
  if (response.status === 401 && (await refreshTokens())) response = await send()
  if (!response.ok) throw new ApiError(response.status, await errorMessage(response))
  const disposition = response.headers.get('content-disposition') ?? ''
  const match = disposition.match(/filename\*=UTF-8''([^;]+)/)
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = match ? decodeURIComponent(match[1]) : fallbackName
  link.click()
  URL.revokeObjectURL(url)
}

export const api = {
  health: () => request<HealthResponse>('/health', { auth: false }),

  register: (data: { email: string; full_name: string; password: string }) =>
    request<TokenPair>('/auth/register', { method: 'POST', body: data, auth: false }),
  login: (data: { email: string; password: string }) =>
    request<TokenPair>('/auth/login', { method: 'POST', body: data, auth: false }),
  logout: (refresh_token: string) =>
    request<void>('/auth/logout', { method: 'POST', body: { refresh_token }, auth: false }),
  me: () => request<User>('/auth/me'),

  subjects: () => request<Subject[]>('/subjects'),
  subject: (id: number) => request<Subject>(`/subjects/${id}`),
  createSubject: (data: { name: string; teacher?: string | null; color?: string }) =>
    request<Subject>('/subjects', { method: 'POST', body: data }),
  updateSubject: (id: number, data: Partial<Pick<Subject, 'name' | 'teacher' | 'color'>>) =>
    request<Subject>(`/subjects/${id}`, { method: 'PATCH', body: data }),
  deleteSubject: (id: number) => request<void>(`/subjects/${id}`, { method: 'DELETE' }),
  replacePlan: (id: number, chapters: { id?: number; title: string }[]) =>
    request<Chapter[]>(`/subjects/${id}/chapters`, { method: 'PUT', body: chapters }),

  lectures: (subjectId: number) => request<Lecture[]>(`/subjects/${subjectId}/lectures`),
  createLecture: (subjectId: number, data: { title?: string; chapter_id?: number | null } = {}) =>
    request<Lecture>(`/subjects/${subjectId}/lectures`, { method: 'POST', body: data }),
  lecture: (id: number) => request<Lecture>(`/lectures/${id}`),
  updateLecture: (
    id: number,
    data: Partial<Pick<Lecture, 'title' | 'held_on' | 'chapter_id' | 'personal_notes'>>,
  ) => request<Lecture>(`/lectures/${id}`, { method: 'PATCH', body: data }),
  deleteLecture: (id: number) => request<void>(`/lectures/${id}`, { method: 'DELETE' }),

  recording: (lectureId: number) => request<RecordingSummary>(`/lectures/${lectureId}/recording`),
  importAudio: (lectureId: number, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<RecordingSummary>(`/lectures/${lectureId}/audio-import`, { method: 'POST', form })
  },
  finishRecording: (lectureId: number) => request<Lecture>(`/lectures/${lectureId}/finish`, { method: 'POST' }),
  chunkAudio: (chunkId: number) => requestBlob(`/chunks/${chunkId}/audio`),

  markers: (lectureId: number) => request<Marker[]>(`/lectures/${lectureId}/markers`),
  deleteMarker: (id: number) => request<void>(`/markers/${id}`, { method: 'DELETE' }),

  photos: (lectureId: number) => request<Photo[]>(`/lectures/${lectureId}/photos`),
  photoFile: (id: number) => requestBlob(`/photos/${id}/file`),
  deletePhoto: (id: number) => request<void>(`/photos/${id}`, { method: 'DELETE' }),

  subjectDocuments: (subjectId: number) => request<CourseDocument[]>(`/subjects/${subjectId}/documents`),
  lectureDocuments: (lectureId: number) => request<CourseDocument[]>(`/lectures/${lectureId}/documents`),
  uploadDocument: (subjectId: number, file: File, lectureId?: number) => {
    const form = new FormData()
    form.append('file', file)
    if (lectureId !== undefined) form.append('lecture_id', String(lectureId))
    return request<CourseDocument>(`/subjects/${subjectId}/documents`, { method: 'POST', form })
  },
  documentPages: (id: number) => request<DocumentPage[]>(`/documents/${id}/pages`),
  documentFile: (id: number) => requestBlob(`/documents/${id}/file`),
  deleteDocument: (id: number) => request<void>(`/documents/${id}`, { method: 'DELETE' }),

  processLecture: (lectureId: number) => request<ProcessingJob>(`/lectures/${lectureId}/process`, { method: 'POST' }),
  processing: (lectureId: number) => request<ProcessingJob | null>(`/lectures/${lectureId}/processing`),
  transcript: (lectureId: number) => request<TranscriptSegment[]>(`/lectures/${lectureId}/transcript`),
  noteLevels: (lectureId: number) => request<NoteLevel[]>(`/lectures/${lectureId}/notes/levels`),
  notes: (lectureId: number, level: NoteLevel) => request<LectureNote>(`/lectures/${lectureId}/notes?level=${level}`),
  generateNotes: (lectureId: number, level: NoteLevel) =>
    request<ProcessingJob>(`/lectures/${lectureId}/notes`, { method: 'POST', body: { level } }),

  ask: (subjectId: number, data: { question: string; lecture_id?: number | null; history: { role: 'user' | 'assistant'; content: string }[] }) =>
    request<AskResponse>(`/subjects/${subjectId}/ask`, { method: 'POST', body: data }),
  explain: (lectureId: number, excerpt: string, mode: ExplainMode) =>
    request<Explanation>(`/lectures/${lectureId}/explain`, { method: 'POST', body: { excerpt, mode } }),
  explanations: (lectureId: number) => request<Explanation[]>(`/lectures/${lectureId}/explanations`),
  deleteExplanation: (id: number) => request<void>(`/explanations/${id}`, { method: 'DELETE' }),

  today: () => request<Today>('/today'),
  tasks: (filters: { status?: 'todo' | 'done'; subject_id?: number; lecture_id?: number } = {}) => {
    const params = new URLSearchParams(Object.entries(filters).filter(([, v]) => v !== undefined).map(([k, v]) => [k, String(v)]))
    return request<Task[]>(`/tasks${params.size ? `?${params}` : ''}`)
  },
  createTask: (data: TaskInput) => request<Task>('/tasks', { method: 'POST', body: data }),
  updateTask: (id: number, data: Partial<TaskInput> & { status?: 'todo' | 'done' }) =>
    request<Task>(`/tasks/${id}`, { method: 'PATCH', body: data }),
  deleteTask: (id: number) => request<void>(`/tasks/${id}`, { method: 'DELETE' }),
  suggestions: (lectureId?: number) => request<Task[]>(`/tasks/suggestions${lectureId ? `?lecture_id=${lectureId}` : ''}`),
  acceptSuggestion: (id: number, edits?: Partial<TaskInput>) => request<Task>(`/tasks/${id}/accept`, { method: 'POST', body: edits ?? {} }),
  rejectSuggestion: (id: number) => request<Task>(`/tasks/${id}/reject`, { method: 'POST' }),

  timetable: () => request<Slot[]>('/timetable'),
  createSlot: (data: Omit<Slot, 'id'>) => request<Slot>('/timetable', { method: 'POST', body: data }),
  deleteSlot: (id: number) => request<void>(`/timetable/${id}`, { method: 'DELETE' }),
  extractTimetable: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<SlotProposal[]>('/timetable/extract', { method: 'POST', form })
  },

  glossary: (subjectId: number) => request<GlossaryTerm[]>(`/subjects/${subjectId}/glossary`),
  addTerm: (subjectId: number, term: string, definition: string) =>
    request<GlossaryTerm>(`/subjects/${subjectId}/glossary`, { method: 'POST', body: { term, definition } }),
  updateTerm: (id: number, data: { term?: string; definition?: string }) =>
    request<GlossaryTerm>(`/glossary/${id}`, { method: 'PATCH', body: data }),
  deleteTerm: (id: number) => request<void>(`/glossary/${id}`, { method: 'DELETE' }),
  extractPlan: (subjectId: number, source: { file?: File; text?: string }) => {
    const form = new FormData()
    if (source.file) form.append('file', source.file)
    if (source.text) form.append('text', source.text)
    return request<{ chapters: string[] }>(`/subjects/${subjectId}/chapters/extract`, { method: 'POST', form })
  },

  dueCards: (subjectId?: number) => request<Flashcard[]>(`/flashcards/due${subjectId ? `?subject_id=${subjectId}` : ''}`),
  cards: (subjectId: number) => request<Flashcard[]>(`/subjects/${subjectId}/flashcards`),
  createCard: (subjectId: number, front: string, back: string) =>
    request<Flashcard>(`/subjects/${subjectId}/flashcards`, { method: 'POST', body: { front, back } }),
  deleteCard: (id: number) => request<void>(`/flashcards/${id}`, { method: 'DELETE' }),
  reviewCard: (id: number, grade: Grade) => request<Flashcard>(`/flashcards/${id}/review`, { method: 'POST', body: { grade } }),
  generateCards: (lectureId: number) => request<{ created: number }>(`/lectures/${lectureId}/flashcards/generate`, { method: 'POST' }),
  quiz: (subjectId: number, data: { lecture_ids?: number[]; count?: number; focus_weak?: boolean }) =>
    request<{ questions: QuizQuestion[] }>(`/subjects/${subjectId}/quiz`, { method: 'POST', body: data }),
  saveAttempt: (subjectId: number, questions: (QuizQuestion & { chosen_index: number | null })[]) =>
    request<{ id: number; score: number; total: number }>(`/subjects/${subjectId}/quiz/attempts`, { method: 'POST', body: { questions } }),
  progress: (subjectId: number) => request<Progress>(`/subjects/${subjectId}/progress`),
  sheet: (subjectId: number) => request<RevisionSheet>(`/subjects/${subjectId}/sheet`),
  generateSheet: (subjectId: number) => request<RevisionSheet>(`/subjects/${subjectId}/sheet`, { method: 'POST' }),
  revisionPlan: (subjectId: number, exam_date: string, exam_title: string) =>
    request<Task[]>(`/subjects/${subjectId}/revision-plan`, { method: 'POST', body: { exam_date, exam_title } }),
}
