from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Subject(TimestampMixin, Base):
    """Une matière (ex. « Séries temporelles »)."""

    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    teacher: Mapped[str | None] = mapped_column(String(120))
    color: Mapped[str] = mapped_column(String(7), default="#2563eb")

    chapters: Mapped[list["Chapter"]] = relationship(
        order_by="Chapter.position", cascade="all, delete-orphan", passive_deletes=True
    )


class Chapter(TimestampMixin, Base):
    """Une ligne du plan du cours. Sert à dire « pas encore vu, prévu au chapitre X »."""

    __tablename__ = "chapters"
    __table_args__ = (UniqueConstraint("subject_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(255))


class GlossaryTerm(TimestampMixin, Base):
    """Terme technique d'une matière, bien orthographié.

    Sert à l'étudiante (définitions) et à l'IA : il est donné à la transcription
    pour qu'elle écrive « Dickey-Fuller » et non « dikifoulère ».
    """

    __tablename__ = "glossary_terms"
    __table_args__ = (UniqueConstraint("subject_id", "term"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    term: Mapped[str] = mapped_column(String(120))
    definition: Mapped[str] = mapped_column(String(1000), default="")
    added_by_ai: Mapped[bool] = mapped_column(default=False)
