from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.capture import AudioChunk, LecturePhoto, Marker
from app.models.lecture import Lecture
from app.models.subject import Subject


def chunks_for_lecture(db: Session, lecture_id: int) -> list[AudioChunk]:
    return list(
        db.scalars(
            select(AudioChunk).where(AudioChunk.lecture_id == lecture_id).order_by(AudioChunk.sequence)
        )
    )


def get_chunk(db: Session, lecture_id: int, sequence: int) -> AudioChunk | None:
    return db.scalar(
        select(AudioChunk).where(AudioChunk.lecture_id == lecture_id, AudioChunk.sequence == sequence)
    )


def get_owned_chunk(db: Session, chunk_id: int, user_id: int) -> AudioChunk | None:
    return db.scalar(
        select(AudioChunk)
        .join(Lecture, Lecture.id == AudioChunk.lecture_id)
        .join(Subject, Subject.id == Lecture.subject_id)
        .where(AudioChunk.id == chunk_id, Subject.user_id == user_id)
    )


def markers_for_lecture(db: Session, lecture_id: int) -> list[Marker]:
    return list(
        db.scalars(select(Marker).where(Marker.lecture_id == lecture_id).order_by(Marker.offset_ms))
    )


def get_owned_marker(db: Session, marker_id: int, user_id: int) -> Marker | None:
    return db.scalar(
        select(Marker)
        .join(Lecture, Lecture.id == Marker.lecture_id)
        .join(Subject, Subject.id == Lecture.subject_id)
        .where(Marker.id == marker_id, Subject.user_id == user_id)
    )


def photos_for_lecture(db: Session, lecture_id: int) -> list[LecturePhoto]:
    return list(
        db.scalars(
            select(LecturePhoto)
            .where(LecturePhoto.lecture_id == lecture_id)
            .order_by(LecturePhoto.offset_ms.nulls_last(), LecturePhoto.id)
        )
    )


def get_owned_photo(db: Session, photo_id: int, user_id: int) -> LecturePhoto | None:
    return db.scalar(
        select(LecturePhoto)
        .join(Lecture, Lecture.id == LecturePhoto.lecture_id)
        .join(Subject, Subject.id == Lecture.subject_id)
        .where(LecturePhoto.id == photo_id, Subject.user_id == user_id)
    )
