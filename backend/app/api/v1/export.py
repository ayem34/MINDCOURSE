"""Export Word des notes (le PDF se fait depuis le navigateur, formules comprises)."""

from urllib.parse import quote

from fastapi import APIRouter, Response

from app.api.deps import CurrentUser, DbSession
from app.models.notes import NoteLevel
from app.services import export_service

router = APIRouter(tags=["export"])

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _download(data: bytes, filename: str) -> Response:
    return Response(
        content=data,
        media_type=DOCX,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@router.get("/lectures/{lecture_id}/export.docx")
def export_lecture(lecture_id: int, db: DbSession, user: CurrentUser, level: NoteLevel = NoteLevel.HANDOUT):
    return _download(*export_service.lecture_docx(db, lecture_id, user.id, level))


@router.get("/subjects/{subject_id}/export.docx")
def export_subject(subject_id: int, db: DbSession, user: CurrentUser, level: NoteLevel = NoteLevel.HANDOUT):
    return _download(*export_service.subject_docx(db, subject_id, user.id, level))
