import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class LectureStatus(str, enum.Enum):
    DRAFT = "draft"  # créée, rien d'enregistré
    RECORDING = "recording"  # des tranches audio arrivent
    PROCESSING = "processing"  # transcription / rédaction en cours
    READY = "ready"  # notes disponibles
    FAILED = "failed"  # le traitement a échoué (relançable)


class Lecture(TimestampMixin, Base):
    """Une séance de cours dans une matière."""

    __tablename__ = "lectures"
    __table_args__ = (UniqueConstraint("subject_id", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), index=True
    )
    chapter_id: Mapped[int | None] = mapped_column(
        ForeignKey("chapters.id", ondelete="SET NULL")
    )
    number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(255))
    held_on: Mapped[date] = mapped_column(Date)
    status: Mapped[LectureStatus] = mapped_column(
        Enum(LectureStatus, name="lecture_status", values_callable=lambda e: [m.value for m in e]),
        default=LectureStatus.DRAFT,
    )
    personal_notes: Mapped[str] = mapped_column(Text, default="")
    recording_finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
