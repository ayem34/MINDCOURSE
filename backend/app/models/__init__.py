"""Importer tous les modèles ici : Alembic les découvre via Base.metadata."""

from app.models.capture import AudioChunk, LecturePhoto, Marker, MarkerKind
from app.models.document import Document, DocumentPage, DocumentStatus
from app.models.knowledge import Explanation, KnowledgeChunk, SourceType
from app.models.lecture import Lecture, LectureStatus
from app.models.notes import JobStatus, LectureNote, NoteLevel, ProcessingJob, TranscriptSegment
from app.models.planning import SuggestionStatus, Task, TaskKind, TaskPriority, TaskStatus, TimetableSlot
from app.models.revision import Flashcard, QuizAttempt, RevisionSheet
from app.models.subject import Chapter, GlossaryTerm, Subject
from app.models.user import RefreshToken, User

__all__ = [
    "AudioChunk",
    "Chapter",
    "Document",
    "DocumentPage",
    "DocumentStatus",
    "Explanation",
    "Flashcard",
    "GlossaryTerm",
    "JobStatus",
    "KnowledgeChunk",
    "Lecture",
    "LectureNote",
    "LecturePhoto",
    "LectureStatus",
    "Marker",
    "MarkerKind",
    "NoteLevel",
    "ProcessingJob",
    "QuizAttempt",
    "RefreshToken",
    "RevisionSheet",
    "SourceType",
    "Subject",
    "SuggestionStatus",
    "Task",
    "TaskKind",
    "TaskPriority",
    "TaskStatus",
    "TimetableSlot",
    "TranscriptSegment",
    "User",
]
