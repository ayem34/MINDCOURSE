"""Transcription des tranches audio et lecture des images (photos, documents image)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import prompts
from app.ai.factory import get_llm, get_transcriber
from app.core import storage
from app.models.capture import AudioChunk, LecturePhoto
from app.models.document import Document, DocumentPage, DocumentStatus
from app.models.lecture import Lecture
from app.models.notes import TranscriptSegment
from app.models.subject import Subject
from app.services import glossary_hooks, indexing_service

AUDIO_FILE_EXTENSIONS = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/mpeg": "mp3", "audio/wav": "wav"}


def _whisper_context(db: Session, lecture: Lecture) -> str:
    """Contexte donné à Whisper : il orthographie mieux les termes techniques qu'il « attend »."""
    subject = db.get(Subject, lecture.subject_id)
    parts = [f"Cours de {subject.name}." if subject else ""]
    if subject and subject.chapters:
        parts.append("Chapitres : " + ", ".join(c.title for c in subject.chapters) + ".")
    terms = glossary_hooks.terms_for_subject(db, lecture.subject_id)
    if terms:
        parts.append("Termes : " + ", ".join(terms) + ".")
    return " ".join(p for p in parts if p)


def transcribe_lecture(db: Session, lecture: Lecture, on_progress=lambda done, total: None) -> int:
    """Transcrit les tranches qui ne l'ont pas encore été. Renvoie le nombre de tranches traitées.

    Reprend là où elle s'est arrêtée : relancer après une erreur ne refait pas le travail déjà fait.
    """
    chunks = list(
        db.scalars(select(AudioChunk).where(AudioChunk.lecture_id == lecture.id).order_by(AudioChunk.sequence))
    )
    done_ids = set(db.scalars(select(TranscriptSegment.chunk_id).where(TranscriptSegment.lecture_id == lecture.id)))
    todo = [c for c in chunks if c.id not in done_ids]
    context = _whisper_context(db, lecture)
    transcriber = get_transcriber()
    previous_text = ""
    for index, chunk in enumerate(todo, start=1):
        filename = f"tranche-{chunk.sequence}.{AUDIO_FILE_EXTENSIONS.get(chunk.mime_type, 'webm')}"
        pieces = transcriber.transcribe(
            storage.read(chunk.storage_key), filename, chunk.mime_type, prompt=f"{context} {previous_text}".strip()
        )
        for piece in pieces:
            db.add(
                TranscriptSegment(
                    lecture_id=lecture.id,
                    chunk_id=chunk.id,
                    start_ms=chunk.started_at_ms + piece.start_ms,
                    end_ms=chunk.started_at_ms + min(piece.end_ms or chunk.duration_ms, chunk.duration_ms),
                    text=piece.text,
                )
            )
        # La fin de la tranche précédente aide à enchaîner les phrases coupées à la minute.
        previous_text = " ".join(p.text for p in pieces)[-300:]
        db.commit()
        on_progress(index, len(todo))
    return len(todo)


def read_images(db: Session, lecture: Lecture) -> None:
    """Lit le texte des photos du tableau et des documents image de la séance."""
    llm = get_llm()
    photos = db.scalars(
        select(LecturePhoto).where(LecturePhoto.lecture_id == lecture.id, LecturePhoto.extracted_text.is_(None))
    )
    for photo in photos:
        photo.extracted_text = llm.read_image(storage.read(photo.storage_key), photo.mime_type, prompts.PHOTO_INSTRUCTION)
        db.commit()
    images = db.scalars(
        select(Document).where(
            Document.subject_id == lecture.subject_id,
            Document.kind == "image",
            Document.status == DocumentStatus.PENDING,
        )
    )
    for document in images:
        read_document_image(db, document)


def read_document_image(db: Session, document: Document) -> None:
    text = get_llm().read_image(storage.read(document.storage_key), document.mime_type, prompts.DOCUMENT_IMAGE_INSTRUCTION)
    document.pages = [DocumentPage(number=1, text=text)]
    document.status = DocumentStatus.READY
    db.commit()
    indexing_service.try_index_document(db, document)
