"""Tâches, examens et emploi du temps."""

import enum
from datetime import date, datetime, time

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, ForeignKey, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


def _enum(cls: type[enum.Enum], name: str) -> Enum:
    return Enum(cls, name=name, values_callable=lambda e: [m.value for m in e])


class TaskKind(str, enum.Enum):
    HOMEWORK = "homework"  # exercice, TD, devoir à rendre
    READING = "reading"  # lecture, révision d'un chapitre
    EXAM = "exam"  # examen, interrogation, partiel
    OTHER = "other"


class TaskPriority(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class TaskStatus(str, enum.Enum):
    TODO = "todo"
    DONE = "done"


class SuggestionStatus(str, enum.Enum):
    """Pour une tâche proposée par l'IA : elle n'apparaît dans la liste qu'une fois acceptée."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    lecture_id: Mapped[int | None] = mapped_column(ForeignKey("lectures.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    notes: Mapped[str] = mapped_column(Text, default="")
    kind: Mapped[TaskKind] = mapped_column(_enum(TaskKind, "task_kind"), default=TaskKind.HOMEWORK)
    priority: Mapped[TaskPriority] = mapped_column(_enum(TaskPriority, "task_priority"), default=TaskPriority.NORMAL)
    status: Mapped[TaskStatus] = mapped_column(_enum(TaskStatus, "task_status"), default=TaskStatus.TODO)
    due_date: Mapped[date | None] = mapped_column(Date, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Rempli seulement pour une tâche détectée dans le cours par l'IA.
    suggestion_status: Mapped[SuggestionStatus | None] = mapped_column(_enum(SuggestionStatus, "suggestion_status"))
    evidence_quote: Mapped[str | None] = mapped_column(Text)  # la phrase du professeur
    evidence_ms: Mapped[int | None] = mapped_column(Integer)  # le moment dans le cours


class TimetableSlot(TimestampMixin, Base):
    """Un créneau hebdomadaire de l'emploi du temps (ex. lundi 8 h – 10 h, amphi B)."""

    __tablename__ = "timetable_slots"
    __table_args__ = (
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday_range"),
        CheckConstraint("end_time > start_time", name="time_order"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    weekday: Mapped[int] = mapped_column(Integer)  # 0 = lundi … 6 = dimanche
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    room: Mapped[str] = mapped_column(String(80), default="")
