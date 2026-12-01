"""Documents du cours : chargement, extraction du texte page par page."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core import storage
from app.core.errors import NotFoundError, ValidationFailed
from app.models.document import Document, DocumentPage, DocumentStatus
from app.models.subject import Subject
from app.schemas.document import DocumentResponse
from app.services import document_text, indexing_service
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404
from app.services.subject_service import get_owned_or_404 as get_subject_or_404


def to_response(document: Document) -> DocumentResponse:
    response = DocumentResponse.model_validate(document)
    response.page_count = len(document.pages)
    return response


def upload(
    db: Session,
    subject_id: int,
    user_id: int,
    *,
    filename: str,
    extension: str,
    mime_type: str,
    data: bytes,
    lecture_id: int | None,
) -> Document:
    get_subject_or_404(db, subject_id, user_id)
    if lecture_id is not None and get_lecture_or_404(db, lecture_id, user_id).subject_id != subject_id:
        raise ValidationFailed("Cette séance n'appartient pas à la matière.")
    kind = document_text.detect_kind(extension)
    if kind is None:
        raise ValidationFailed("Format non pris en charge : PDF, Word (.docx), PowerPoint (.pptx), texte ou image.")

    key = storage.new_key(f"{storage.subject_folder(subject_id)}/documents", extension)
    storage.save(key, data)
    document = Document(
        subject_id=subject_id,
        lecture_id=lecture_id,
        filename=filename[:255],
        kind=kind,
        mime_type=mime_type or "application/octet-stream",
        size_bytes=len(data),
        storage_key=key,
    )
    try:
        pages = document_text.extract_pages(kind, data)
        document.pages = [DocumentPage(number=i, text=t) for i, t in enumerate(pages, start=1)]
        # Une image attend la lecture par l'IA (vision) : elle reste « pending ».
        document.status = DocumentStatus.PENDING if kind == "image" else DocumentStatus.READY
        if kind != "image" and not any(t.strip() for t in pages):
            document.error = "Aucun texte trouvé (document scanné ?)."
    except Exception:
        document.status = DocumentStatus.FAILED
        document.error = "Le fichier n'a pas pu être lu."
    db.add(document)
    db.commit()
    db.refresh(document)
    if document.status == DocumentStatus.READY:
        indexing_service.try_index_document(db, document)
    return document


def list_for_subject(db: Session, subject_id: int, user_id: int) -> list[Document]:
    get_subject_or_404(db, subject_id, user_id)
    return list(
        db.scalars(
            select(Document)
            .where(Document.subject_id == subject_id)
            .options(selectinload(Document.pages))
            .order_by(Document.created_at.desc())
        )
    )


def list_for_lecture(db: Session, lecture_id: int, user_id: int) -> list[Document]:
    get_lecture_or_404(db, lecture_id, user_id)
    return list(
        db.scalars(
            select(Document)
            .where(Document.lecture_id == lecture_id)
            .options(selectinload(Document.pages))
            .order_by(Document.created_at)
        )
    )


def get_owned(db: Session, document_id: int, user_id: int) -> Document:
    document = db.scalar(
        select(Document)
        .join(Subject, Subject.id == Document.subject_id)
        .where(Document.id == document_id, Subject.user_id == user_id)
        .options(selectinload(Document.pages))
    )
    if document is None:
        raise NotFoundError("Document introuvable.")
    return document


def delete(db: Session, document_id: int, user_id: int) -> None:
    document = get_owned(db, document_id, user_id)
    storage.delete(document.storage_key)
    db.delete(document)
    db.commit()
