"""Révision : flashcards à répétition espacée, quiz, fiche de synthèse."""

from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Flashcard(TimestampMixin, Base):
    """Carte question / réponse, revue selon l'algorithme SM-2 (comme Anki)."""

    __tablename__ = "flashcards"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    lecture_id: Mapped[int | None] = mapped_column(ForeignKey("lectures.id", ondelete="SET NULL"), index=True)
    front: Mapped[str] = mapped_column(Text)
    back: Mapped[str] = mapped_column(Text)
    ease: Mapped[float] = mapped_column(Float, default=2.5)  # facilité : plus elle est haute, plus les révisions s'espacent
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)  # réussites d'affilée
    lapses: Mapped[int] = mapped_column(Integer, default=0)  # oublis
    due_on: Mapped[date] = mapped_column(Date, index=True)


class QuizAttempt(TimestampMixin, Base):
    """Un quiz passé : questions, réponses données et score. Sert à repérer les notions difficiles."""

    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    score: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)
    # [{"question", "choices", "answer_index", "chosen_index", "notion", "explanation"}]
    questions: Mapped[list[dict]] = mapped_column(JSONB)


class RevisionSheet(TimestampMixin, Base):
    """Fiche de synthèse d'une matière (toutes les séances), régénérable."""

    __tablename__ = "revision_sheets"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), unique=True)
    content: Mapped[str] = mapped_column(Text)
    lecture_count: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(255), default="")
