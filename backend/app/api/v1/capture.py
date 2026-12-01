"""Routes de capture : tranches audio, import audio, marqueurs, photos."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbSession
from app.core import storage
from app.core.config import get_settings
from app.core.uploads import extension_of, read_limited, require_mime_prefix
from app.schemas.capture import (
    AudioChunkResponse,
    MarkerCreate,
    MarkerResponse,
    PhotoResponse,
    RecordingSummary,
)
from app.schemas.lecture import LectureResponse
from app.api.v1.processing import start as start_processing
from app.services import capture_service

router = APIRouter(tags=["capture"])


@router.get("/lectures/{lecture_id}/recording", response_model=RecordingSummary)
def recording_summary(lecture_id: int, db: DbSession, user: CurrentUser):
    return capture_service.summary(db, lecture_id, user.id)


@router.post("/lectures/{lecture_id}/chunks", response_model=AudioChunkResponse)
def upload_chunk(
    lecture_id: int,
    db: DbSession,
    user: CurrentUser,
    response: Response,
    sequence: Annotated[int, Form()],
    started_at_ms: Annotated[int, Form()],
    duration_ms: Annotated[int, Form()],
    file: Annotated[UploadFile, File()],
):
    mime = require_mime_prefix(file, "audio/", "un fichier audio")
    data = read_limited(file, get_settings().max_chunk_mb)
    chunk, created = capture_service.add_chunk(
        db,
        lecture_id,
        user.id,
        sequence=sequence,
        started_at_ms=started_at_ms,
        duration_ms=duration_ms,
        mime_type=mime,
        data=data,
    )
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return chunk


@router.post("/lectures/{lecture_id}/audio-import", response_model=RecordingSummary)
def import_audio(
    lecture_id: int,
    db: DbSession,
    user: CurrentUser,
    background: BackgroundTasks,
    file: Annotated[UploadFile, File()],
):
    """Importe un audio puis lance la transcription et la rédaction des notes."""
    data = read_limited(file, get_settings().max_audio_import_mb)
    summary = capture_service.import_audio(db, lecture_id, user.id, data, extension_of(file.filename))
    start_processing(db, lecture_id, user.id, background)
    return summary


@router.get("/chunks/{chunk_id}/audio")
def chunk_audio(chunk_id: int, db: DbSession, user: CurrentUser):
    chunk = capture_service.get_chunk_file(db, chunk_id, user.id)
    return FileResponse(storage.path(chunk.storage_key), media_type=chunk.mime_type)


@router.post("/lectures/{lecture_id}/finish", response_model=LectureResponse)
def finish_recording(lecture_id: int, db: DbSession, user: CurrentUser, background: BackgroundTasks):
    """Fin du cours : lance automatiquement la transcription et la rédaction des notes."""
    capture_service.finish_recording(db, lecture_id, user.id)
    start_processing(db, lecture_id, user.id, background)
    return capture_service.get_lecture(db, lecture_id, user.id)


@router.get("/lectures/{lecture_id}/markers", response_model=list[MarkerResponse])
def list_markers(lecture_id: int, db: DbSession, user: CurrentUser):
    return capture_service.list_markers(db, lecture_id, user.id)


@router.post(
    "/lectures/{lecture_id}/markers", response_model=MarkerResponse, status_code=status.HTTP_201_CREATED
)
def add_marker(lecture_id: int, data: MarkerCreate, db: DbSession, user: CurrentUser):
    return capture_service.add_marker(db, lecture_id, user.id, data)


@router.delete("/markers/{marker_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_marker(marker_id: int, db: DbSession, user: CurrentUser) -> None:
    capture_service.delete_marker(db, marker_id, user.id)


@router.get("/lectures/{lecture_id}/photos", response_model=list[PhotoResponse])
def list_photos(lecture_id: int, db: DbSession, user: CurrentUser):
    return capture_service.list_photos(db, lecture_id, user.id)


@router.post(
    "/lectures/{lecture_id}/photos", response_model=PhotoResponse, status_code=status.HTTP_201_CREATED
)
def add_photo(
    lecture_id: int,
    db: DbSession,
    user: CurrentUser,
    file: Annotated[UploadFile, File()],
    offset_ms: Annotated[int | None, Form()] = None,
):
    mime = require_mime_prefix(file, "image/", "une image")
    data = read_limited(file, get_settings().max_photo_mb)
    return capture_service.add_photo(db, lecture_id, user.id, offset_ms=offset_ms, mime_type=mime, data=data)


@router.get("/photos/{photo_id}/file")
def photo_file(photo_id: int, db: DbSession, user: CurrentUser):
    photo = capture_service.get_photo(db, photo_id, user.id)
    return FileResponse(storage.path(photo.storage_key), media_type=photo.mime_type)


@router.delete("/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_photo(photo_id: int, db: DbSession, user: CurrentUser) -> None:
    capture_service.delete_photo(db, photo_id, user.id)
