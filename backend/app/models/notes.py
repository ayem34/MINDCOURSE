"""Résultats du traitement IA d'une séance : transcription, notes, suivi des traitements."""

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class TranscriptSegment(Base):
    """Un passage de la transcription brute. Jamais modifié après sa création :
    c'est la trace de ce que le professeur a dit."""

    __tablename__ = "transcript_segments"

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(ForeignKey("lectures.id", ondelete="CASCADE"), index=True)
    chunk_id: Mapped[int] = mapped_column(ForeignKey("audio_chunks.id", ondelete="CASCADE"), index=True)
    start_ms: Mapped[int] = mapped_column(Integer)  # position dans le cours entier
    end_ms: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)


class NoteLevel(str, enum.Enum):
    FAITHFUL = "faithful"  # proche de l'oral, nettoyé
    HANDOUT = "handout"  # polycopié (par défaut)
    SIMPLE = "simple"  # simplifié


class LectureNote(TimestampMixin, Base):
    """Notes rédigées (Markdown + LaTeX), une version par niveau de rédaction."""

    __tablename__ = "lecture_notes"
    __table_args__ = (UniqueConstraint("lecture_id", "level"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(ForeignKey("lectures.id", ondelete="CASCADE"), index=True)
    level: Mapped[NoteLevel] = mapped_column(
        Enum(NoteLevel, name="note_level", values_callable=lambda e: [m.value for m in e])
    )
    content: Mapped[str] = mapped_column(Text)


class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class ProcessingJob(TimestampMixin, Base):
    """Suivi d'un traitement en arrière-plan (visible dans l'interface)."""

    __tablename__ = "processing_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(ForeignKey("lectures.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(30))  # "lecture" (traitement complet) ou "notes:<niveau>"
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status", values_callable=lambda e: [m.value for m in e]),
        default=JobStatus.QUEUED,
    )
    step: Mapped[str] = mapped_column(String(60), default="")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
