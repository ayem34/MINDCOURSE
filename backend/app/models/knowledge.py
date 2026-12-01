"""Mémoire du cours pour l'assistant : passages indexés et explications produites."""

import enum

from pgvector.sqlalchemy import Vector
from sqlalchemy import Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.ai.base import EMBEDDING_DIM
from app.db.base import Base, TimestampMixin


class SourceType(str, enum.Enum):
    TRANSCRIPT = "transcript"  # ce que le professeur a dit
    PHOTO = "photo"  # ce qui était écrit au tableau
    DOCUMENT = "document"  # polycopié, diapos, exercices


class KnowledgeChunk(TimestampMixin, Base):
    """Un passage de cours, avec son vecteur pour la recherche par le sens (RAG).

    On indexe uniquement les sources primaires (oral, tableau, documents),
    jamais les notes générées : l'assistant cite toujours la vraie source.
    """

    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        Index(
            "ix_knowledge_chunks_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    lecture_id: Mapped[int | None] = mapped_column(ForeignKey("lectures.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    photo_id: Mapped[int | None] = mapped_column(ForeignKey("lecture_photos.id", ondelete="CASCADE"))
    source_type: Mapped[SourceType] = mapped_column(
        Enum(SourceType, name="source_type", values_callable=lambda e: [m.value for m in e])
    )
    start_ms: Mapped[int | None] = mapped_column(Integer)
    end_ms: Mapped[int | None] = mapped_column(Integer)
    page: Mapped[int | None] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))


class Explanation(TimestampMixin, Base):
    """Explication produite par l'IA : passage « Pas compris » ou demande « Explique-moi »."""

    __tablename__ = "explanations"

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(ForeignKey("lectures.id", ondelete="CASCADE"), index=True)
    marker_id: Mapped[int | None] = mapped_column(
        ForeignKey("markers.id", ondelete="CASCADE"), unique=True
    )
    mode: Mapped[str] = mapped_column(String(20))  # simpler | example | step_by_step | confused
    excerpt: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list[dict]] = mapped_column(JSONB, default=list)  # sources [[S1]]… citées
