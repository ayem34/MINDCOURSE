"""Importer tous les modèles ici : Alembic les découvre via Base.metadata."""

from app.models.capture import AudioChunk, LecturePhoto, Marker, MarkerKind
from app.models.document import Document, DocumentPage, DocumentStatus
from app.models.lecture import Lecture, LectureStatus
from app.models.subject import Chapter, Subject
from app.models.user import RefreshToken, User

__all__ = [
    "AudioChunk",
    "Chapter",
    "Document",
    "DocumentPage",
    "DocumentStatus",
    "Lecture",
    "LecturePhoto",
    "LectureStatus",
    "Marker",
    "MarkerKind",
    "RefreshToken",
    "Subject",
    "User",
]
