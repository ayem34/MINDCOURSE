"""Ce qui est capté pendant un cours : tranches audio, marqueurs, photos."""

import enum

from sqlalchemy import Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class AudioChunk(TimestampMixin, Base):
    """Une tranche d'environ 1 minute, fichier audio autonome.

    `sequence` est fixé par le navigateur : renvoyer deux fois la même tranche
    (connexion coupée pendant l'envoi) ne crée pas de doublon.
    """

    __tablename__ = "audio_chunks"
    __table_args__ = (UniqueConstraint("lecture_id", "sequence"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(
        ForeignKey("lectures.id", ondelete="CASCADE"), index=True
    )
    sequence: Mapped[int] = mapped_column(Integer)
    started_at_ms: Mapped[int] = mapped_column(Integer)  # position dans le cours
    duration_ms: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(Integer)


class MarkerKind(str, enum.Enum):
    IMPORTANT = "important"
    CONFUSED = "confused"  # « Je n'ai pas compris »


class Marker(TimestampMixin, Base):
    __tablename__ = "markers"

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(
        ForeignKey("lectures.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[MarkerKind] = mapped_column(
        Enum(MarkerKind, name="marker_kind", values_callable=lambda e: [m.value for m in e])
    )
    offset_ms: Mapped[int] = mapped_column(Integer)
    note: Mapped[str] = mapped_column(Text, default="")


class LecturePhoto(TimestampMixin, Base):
    """Photo du tableau ou d'une diapo, rattachée à un instant du cours."""

    __tablename__ = "lecture_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(
        ForeignKey("lectures.id", ondelete="CASCADE"), index=True
    )
    offset_ms: Mapped[int | None] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    extracted_text: Mapped[str | None] = mapped_column(Text)  # rempli par la lecture IA
