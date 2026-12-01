"""Indexation des cours pour l'assistant (RAG) et recherche par le sens."""

import logging
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.factory import get_embedder
from app.models.capture import LecturePhoto
from app.models.document import Document, DocumentStatus
from app.models.knowledge import KnowledgeChunk, SourceType
from app.models.lecture import Lecture
from app.services.notes_service import transcript_lines

logger = logging.getLogger(__name__)

TRANSCRIPT_WINDOW_CHARS = 900  # ~1 minute de parole par passage
DOCUMENT_PIECE_CHARS = 1500
EMBED_BATCH = 64


@dataclass
class Piece:
    source_type: SourceType
    text: str
    start_ms: int | None = None
    end_ms: int | None = None
    page: int | None = None
    photo_id: int | None = None


def _embed_and_store(db: Session, pieces: list[Piece], *, subject_id: int, lecture_id: int | None, document_id: int | None) -> None:
    embedder = get_embedder()
    for start in range(0, len(pieces), EMBED_BATCH):
        batch = pieces[start : start + EMBED_BATCH]
        vectors = embedder.embed([p.text for p in batch])
        for piece, vector in zip(batch, vectors, strict=True):
            db.add(
                KnowledgeChunk(
                    subject_id=subject_id,
                    lecture_id=lecture_id,
                    document_id=document_id,
                    photo_id=piece.photo_id,
                    source_type=piece.source_type,
                    start_ms=piece.start_ms,
                    end_ms=piece.end_ms,
                    page=piece.page,
                    text=piece.text,
                    embedding=vector,
                )
            )


def index_lecture(db: Session, lecture: Lecture) -> int:
    """(Ré)indexe la transcription et les photos d'une séance. Renvoie le nombre de passages."""
    pieces: list[Piece] = []
    window: list = []
    for line in transcript_lines(db, lecture.id):
        window.append(line)
        if sum(len(item.text) for item in window) >= TRANSCRIPT_WINDOW_CHARS:
            pieces.append(Piece(SourceType.TRANSCRIPT, " ".join(i.text for i in window), window[0].start_ms, window[-1].end_ms))
            window = window[-1:]  # léger chevauchement : une idée coupée reste trouvable
    if window and (not pieces or pieces[-1].end_ms != window[-1].end_ms):
        pieces.append(Piece(SourceType.TRANSCRIPT, " ".join(i.text for i in window), window[0].start_ms, window[-1].end_ms))

    photos = db.scalars(select(LecturePhoto).where(LecturePhoto.lecture_id == lecture.id).order_by(LecturePhoto.id))
    for photo in photos:
        if photo.extracted_text:
            pieces.append(Piece(SourceType.PHOTO, photo.extracted_text, photo.offset_ms, photo.offset_ms, photo_id=photo.id))

    db.execute(
        delete(KnowledgeChunk).where(
            KnowledgeChunk.lecture_id == lecture.id, KnowledgeChunk.document_id.is_(None)
        )
    )
    _embed_and_store(db, pieces, subject_id=lecture.subject_id, lecture_id=lecture.id, document_id=None)
    db.commit()
    return len(pieces)


def index_document(db: Session, document: Document) -> int:
    pieces: list[Piece] = []
    for page in document.pages:
        text = page.text.strip()
        for start in range(0, len(text), DOCUMENT_PIECE_CHARS):
            excerpt = text[start : start + DOCUMENT_PIECE_CHARS]
            if excerpt.strip():
                pieces.append(Piece(SourceType.DOCUMENT, f"{document.filename} — page {page.number}\n{excerpt}", page=page.number))
    db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id))
    _embed_and_store(db, pieces, subject_id=document.subject_id, lecture_id=document.lecture_id, document_id=document.id)
    db.commit()
    return len(pieces)


def index_subject_documents(db: Session, subject_id: int) -> None:
    """Indexe les documents prêts qui ne l'ont jamais été (ex. après un échec réseau)."""
    indexed = set(db.scalars(select(KnowledgeChunk.document_id).where(KnowledgeChunk.subject_id == subject_id, KnowledgeChunk.document_id.is_not(None))))
    documents = db.scalars(
        select(Document).where(Document.subject_id == subject_id, Document.status == DocumentStatus.READY)
    )
    for document in documents:
        if document.id not in indexed and any(p.text.strip() for p in document.pages):
            index_document(db, document)


def try_index_document(db: Session, document: Document) -> None:
    """Indexation au chargement : un échec n'empêche pas d'enregistrer le document
    (il sera rattrapé au prochain traitement de séance)."""
    try:
        index_document(db, document)
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.warning("Indexation du document %s reportée", document.id, exc_info=True)


def search(db: Session, subject_id: int, query: str, *, limit: int = 10, lecture_id: int | None = None) -> list[KnowledgeChunk]:
    """Les passages les plus proches de la question, par le sens (distance cosinus)."""
    [vector] = get_embedder().embed([query])
    statement = select(KnowledgeChunk).where(KnowledgeChunk.subject_id == subject_id)
    if lecture_id is not None:
        statement = statement.where(KnowledgeChunk.lecture_id == lecture_id)
    statement = statement.order_by(KnowledgeChunk.embedding.cosine_distance(vector)).limit(limit)
    return list(db.scalars(statement))
