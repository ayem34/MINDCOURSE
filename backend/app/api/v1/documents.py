"""Routes des documents du cours (PDF, Word, PowerPoint, texte, image)."""

from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbSession
from app.core import storage
from app.core.config import get_settings
from app.core.uploads import extension_of, read_limited
from app.schemas.document import DocumentPageResponse, DocumentResponse
from app.services import document_service

router = APIRouter(tags=["documents"])


@router.post(
    "/subjects/{subject_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    subject_id: int,
    db: DbSession,
    user: CurrentUser,
    file: Annotated[UploadFile, File()],
    lecture_id: Annotated[int | None, Form()] = None,
):
    data = read_limited(file, get_settings().max_document_mb)
    document = document_service.upload(
        db,
        subject_id,
        user.id,
        filename=file.filename or "document",
        extension=extension_of(file.filename),
        mime_type=(file.content_type or "").split(";")[0],
        data=data,
        lecture_id=lecture_id,
    )
    return document_service.to_response(document)


@router.get("/subjects/{subject_id}/documents", response_model=list[DocumentResponse])
def list_subject_documents(subject_id: int, db: DbSession, user: CurrentUser):
    return [document_service.to_response(d) for d in document_service.list_for_subject(db, subject_id, user.id)]


@router.get("/lectures/{lecture_id}/documents", response_model=list[DocumentResponse])
def list_lecture_documents(lecture_id: int, db: DbSession, user: CurrentUser):
    return [document_service.to_response(d) for d in document_service.list_for_lecture(db, lecture_id, user.id)]


@router.get("/documents/{document_id}/pages", response_model=list[DocumentPageResponse])
def document_pages(document_id: int, db: DbSession, user: CurrentUser):
    return document_service.get_owned(db, document_id, user.id).pages


@router.get("/documents/{document_id}/file")
def document_file(document_id: int, db: DbSession, user: CurrentUser):
    document = document_service.get_owned(db, document_id, user.id)
    return FileResponse(
        storage.path(document.storage_key), media_type=document.mime_type, filename=document.filename
    )


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, db: DbSession, user: CurrentUser) -> None:
    document_service.delete(db, document_id, user.id)
