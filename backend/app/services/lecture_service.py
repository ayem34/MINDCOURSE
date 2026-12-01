from datetime import date

from sqlalchemy.orm import Session

from app.core import storage
from app.core.errors import NotFoundError, ValidationFailed
from app.models.lecture import Lecture
from app.repositories import lecture_repository, subject_repository
from app.schemas.lecture import LectureCreate, LectureUpdate
from app.services.subject_service import get_owned_or_404 as get_subject_or_404

LECTURE_NOT_FOUND = "Séance introuvable."


def get_owned_or_404(db: Session, lecture_id: int, user_id: int) -> Lecture:
    lecture = lecture_repository.get_owned(db, lecture_id, user_id)
    if lecture is None:
        raise NotFoundError(LECTURE_NOT_FOUND)
    return lecture


def _check_chapter(db: Session, chapter_id: int | None, subject_id: int) -> None:
    if chapter_id is not None and subject_repository.get_chapter(db, chapter_id, subject_id) is None:
        raise ValidationFailed("Ce chapitre n'appartient pas à la matière.")


def list_lectures(db: Session, subject_id: int, user_id: int) -> list[Lecture]:
    get_subject_or_404(db, subject_id, user_id)
    return lecture_repository.list_for_subject(db, subject_id)


def create_lecture(db: Session, subject_id: int, user_id: int, data: LectureCreate) -> Lecture:
    get_subject_or_404(db, subject_id, user_id)
    _check_chapter(db, data.chapter_id, subject_id)
    number = lecture_repository.next_number(db, subject_id)
    lecture = Lecture(
        subject_id=subject_id,
        chapter_id=data.chapter_id,
        number=number,
        title=(data.title or "").strip() or f"Séance {number}",
        held_on=data.held_on or date.today(),
        personal_notes="",
    )
    db.add(lecture)
    db.commit()
    db.refresh(lecture)
    return lecture


def update_lecture(db: Session, lecture_id: int, user_id: int, data: LectureUpdate) -> Lecture:
    lecture = get_owned_or_404(db, lecture_id, user_id)
    changes = data.model_dump(exclude_unset=True)
    if "chapter_id" in changes:
        _check_chapter(db, changes["chapter_id"], lecture.subject_id)
    for field, value in changes.items():
        if field == "title" and value is None:
            continue
        setattr(lecture, field, value)
    db.commit()
    db.refresh(lecture)
    return lecture


def delete_lecture(db: Session, lecture_id: int, user_id: int) -> None:
    db.delete(get_owned_or_404(db, lecture_id, user_id))
    db.commit()
    storage.delete_folder(storage.lecture_folder(lecture_id))
