"""Glossaire, et import du plan du cours et de l'emploi du temps (photo ou fichier)."""

from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.uploads import extension_of, read_limited
from app.schemas.glossary import PlanProposal, SlotProposal, TermCreate, TermResponse, TermUpdate
from app.services import glossary_service, import_service

router = APIRouter(tags=["glossaire et imports"])


@router.get("/subjects/{subject_id}/glossary", response_model=list[TermResponse])
def list_terms(subject_id: int, db: DbSession, user: CurrentUser):
    return glossary_service.list_terms(db, subject_id, user.id)


@router.post("/subjects/{subject_id}/glossary", response_model=TermResponse, status_code=status.HTTP_201_CREATED)
def add_term(subject_id: int, data: TermCreate, db: DbSession, user: CurrentUser):
    return glossary_service.add_term(db, subject_id, user.id, data.term, data.definition)


@router.patch("/glossary/{term_id}", response_model=TermResponse)
def update_term(term_id: int, data: TermUpdate, db: DbSession, user: CurrentUser):
    return glossary_service.update_term(db, term_id, user.id, data.term, data.definition)


@router.delete("/glossary/{term_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_term(term_id: int, db: DbSession, user: CurrentUser) -> None:
    glossary_service.delete_term(db, term_id, user.id)


@router.post("/subjects/{subject_id}/chapters/extract", response_model=PlanProposal)
def extract_plan(
    subject_id: int,
    db: DbSession,
    user: CurrentUser,
    file: Annotated[UploadFile | None, File()] = None,
    text: Annotated[str | None, Form()] = None,
):
    """Propose un plan à partir d'une photo, d'un fichier ou d'un texte collé (rien n'est enregistré)."""
    data = read_limited(file, get_settings().max_document_mb) if file else None
    chapters = import_service.extract_plan(
        db,
        subject_id,
        user.id,
        text=text,
        data=data,
        extension=extension_of(file.filename) if file else "",
        mime_type=(file.content_type or "") if file else "",
    )
    return PlanProposal(chapters=chapters)


@router.post("/timetable/extract", response_model=list[SlotProposal])
def extract_timetable(db: DbSession, user: CurrentUser, file: Annotated[UploadFile, File()]):
    """Propose les créneaux lus sur une photo ou un fichier d'emploi du temps (rien n'est enregistré)."""
    data = read_limited(file, get_settings().max_document_mb)
    return import_service.extract_timetable(
        db, user.id, data=data, extension=extension_of(file.filename), mime_type=file.content_type or ""
    )
