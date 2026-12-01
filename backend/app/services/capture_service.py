"""Capture d'un cours : tranches audio, import audio, marqueurs, photos."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core import storage
from app.core.errors import NotFoundError, ValidationFailed
from app.models.capture import AudioChunk, LecturePhoto, Marker
from app.models.lecture import Lecture, LectureStatus
from app.repositories import capture_repository
from app.schemas.capture import AudioChunkResponse, MarkerCreate, RecordingSummary
from app.services import audio_tools
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404

AUDIO_EXTENSIONS = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav", "audio/aac": "aac"}
IMAGE_EXTENSIONS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/heic": "heic"}


def _mark_recording(lecture: Lecture) -> None:
    if lecture.status == LectureStatus.DRAFT:
        lecture.status = LectureStatus.RECORDING


def summary(db: Session, lecture_id: int, user_id: int) -> RecordingSummary:
    get_lecture_or_404(db, lecture_id, user_id)
    chunks = capture_repository.chunks_for_lecture(db, lecture_id)
    return RecordingSummary(
        chunk_count=len(chunks),
        total_duration_ms=sum(c.duration_ms for c in chunks),
        next_sequence=(chunks[-1].sequence + 1) if chunks else 0,
        chunks=[AudioChunkResponse.model_validate(c) for c in chunks],
    )


def add_chunk(
    db: Session,
    lecture_id: int,
    user_id: int,
    *,
    sequence: int,
    started_at_ms: int,
    duration_ms: int,
    mime_type: str,
    data: bytes,
) -> tuple[AudioChunk, bool]:
    """Enregistre une tranche. Renvoie (tranche, créée ?).

    Si la tranche existe déjà (renvoi après une coupure réseau), elle est
    renvoyée telle quelle : l'envoi est idempotent.
    """
    lecture = get_lecture_or_404(db, lecture_id, user_id)
    if sequence < 0 or started_at_ms < 0 or duration_ms <= 0:
        raise ValidationFailed("Informations de tranche invalides.")
    existing = capture_repository.get_chunk(db, lecture_id, sequence)
    if existing is not None:
        return existing, False

    key = storage.new_key(f"{storage.lecture_folder(lecture_id)}/audio", AUDIO_EXTENSIONS.get(mime_type, "webm"))
    storage.save(key, data)
    chunk = AudioChunk(
        lecture_id=lecture_id,
        sequence=sequence,
        started_at_ms=started_at_ms,
        duration_ms=duration_ms,
        storage_key=key,
        mime_type=mime_type,
        size_bytes=len(data),
    )
    db.add(chunk)
    _mark_recording(lecture)
    db.commit()
    db.refresh(chunk)
    return chunk, True


def import_audio(db: Session, lecture_id: int, user_id: int, data: bytes, extension: str) -> RecordingSummary:
    """Découpe un fichier audio importé en tranches d'1 minute, placées après l'existant."""
    lecture = get_lecture_or_404(db, lecture_id, user_id)
    current = summary(db, lecture_id, user_id)
    pieces = audio_tools.split_audio(data, extension)
    offset = current.total_duration_ms
    for index, piece in enumerate(pieces):
        key = storage.new_key(f"{storage.lecture_folder(lecture_id)}/audio", "ogg")
        storage.save(key, piece.data)
        db.add(
            AudioChunk(
                lecture_id=lecture_id,
                sequence=current.next_sequence + index,
                started_at_ms=offset,
                duration_ms=piece.duration_ms,
                storage_key=key,
                mime_type="audio/ogg",
                size_bytes=len(piece.data),
            )
        )
        offset += piece.duration_ms
    _mark_recording(lecture)
    lecture.recording_finished_at = datetime.now(timezone.utc)
    db.commit()
    return summary(db, lecture_id, user_id)


def get_chunk_file(db: Session, chunk_id: int, user_id: int) -> AudioChunk:
    chunk = capture_repository.get_owned_chunk(db, chunk_id, user_id)
    if chunk is None:
        raise NotFoundError("Tranche audio introuvable.")
    return chunk


def get_lecture(db: Session, lecture_id: int, user_id: int) -> Lecture:
    lecture = get_lecture_or_404(db, lecture_id, user_id)
    db.refresh(lecture)
    return lecture


def finish_recording(db: Session, lecture_id: int, user_id: int) -> Lecture:
    lecture = get_lecture_or_404(db, lecture_id, user_id)
    if not capture_repository.chunks_for_lecture(db, lecture_id):
        raise ValidationFailed("Aucun audio enregistré pour cette séance.")
    lecture.recording_finished_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(lecture)
    return lecture


# --- Marqueurs ---

def list_markers(db: Session, lecture_id: int, user_id: int) -> list[Marker]:
    get_lecture_or_404(db, lecture_id, user_id)
    return capture_repository.markers_for_lecture(db, lecture_id)


def add_marker(db: Session, lecture_id: int, user_id: int, data: MarkerCreate) -> Marker:
    get_lecture_or_404(db, lecture_id, user_id)
    marker = Marker(lecture_id=lecture_id, **data.model_dump())
    db.add(marker)
    db.commit()
    db.refresh(marker)
    return marker


def delete_marker(db: Session, marker_id: int, user_id: int) -> None:
    marker = capture_repository.get_owned_marker(db, marker_id, user_id)
    if marker is None:
        raise NotFoundError("Marqueur introuvable.")
    db.delete(marker)
    db.commit()


# --- Photos ---

def list_photos(db: Session, lecture_id: int, user_id: int) -> list[LecturePhoto]:
    get_lecture_or_404(db, lecture_id, user_id)
    return capture_repository.photos_for_lecture(db, lecture_id)


def add_photo(
    db: Session, lecture_id: int, user_id: int, *, offset_ms: int | None, mime_type: str, data: bytes
) -> LecturePhoto:
    get_lecture_or_404(db, lecture_id, user_id)
    if mime_type not in IMAGE_EXTENSIONS:
        raise ValidationFailed("Format d'image non pris en charge (JPEG, PNG, WebP ou HEIC).")
    key = storage.new_key(f"{storage.lecture_folder(lecture_id)}/photos", IMAGE_EXTENSIONS[mime_type])
    storage.save(key, data)
    photo = LecturePhoto(lecture_id=lecture_id, offset_ms=offset_ms, storage_key=key, mime_type=mime_type)
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return photo


def get_photo(db: Session, photo_id: int, user_id: int) -> LecturePhoto:
    photo = capture_repository.get_owned_photo(db, photo_id, user_id)
    if photo is None:
        raise NotFoundError("Photo introuvable.")
    return photo


def delete_photo(db: Session, photo_id: int, user_id: int) -> None:
    photo = get_photo(db, photo_id, user_id)
    storage.delete(photo.storage_key)
    db.delete(photo)
    db.commit()
