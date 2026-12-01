"""Traitement IA d'une séance : lancement, suivi, transcription et notes."""

from fastapi import APIRouter, BackgroundTasks, Response, status

from app.api.deps import CurrentUser, DbSession
from app.models.notes import NoteLevel
from app.schemas.notes import JobResponse, NoteResponse, NotesRequest, TranscriptSegmentResponse
from app.services import notes_service, processing_service

router = APIRouter(prefix="/lectures/{lecture_id}", tags=["traitement IA"])


def start(db, lecture_id: int, user_id: int, background: BackgroundTasks, kind: str = "lecture"):
    job, created = processing_service.create_job(db, lecture_id, user_id, kind)
    if created:
        background.add_task(processing_service.run_job, job.id)
    return job


@router.post("/process", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
def process_lecture(lecture_id: int, db: DbSession, user: CurrentUser, background: BackgroundTasks):
    """(Re)lance le traitement complet. Ce qui est déjà transcrit n'est pas refait."""
    return start(db, lecture_id, user.id, background)


@router.get("/processing", response_model=JobResponse | None)
def processing_status(lecture_id: int, db: DbSession, user: CurrentUser):
    return processing_service.latest_job(db, lecture_id, user.id)


@router.get("/transcript", response_model=list[TranscriptSegmentResponse])
def transcript(lecture_id: int, db: DbSession, user: CurrentUser):
    return notes_service.get_transcript(db, lecture_id, user.id)


@router.get("/notes/levels", response_model=list[NoteLevel])
def note_levels(lecture_id: int, db: DbSession, user: CurrentUser):
    return notes_service.available_levels(db, lecture_id, user.id)


@router.get("/notes", response_model=NoteResponse)
def notes(lecture_id: int, db: DbSession, user: CurrentUser, level: NoteLevel = NoteLevel.HANDOUT):
    return notes_service.get_notes(db, lecture_id, user.id, level)


@router.post("/notes", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
def generate_notes(
    lecture_id: int, data: NotesRequest, db: DbSession, user: CurrentUser, background: BackgroundTasks, response: Response
):
    """Rédige (ou réécrit) les notes à un autre niveau : Fidèle, Polycopié ou Simplifié."""
    return start(db, lecture_id, user.id, background, kind=f"notes:{data.level.value}")
