from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.lecture import Lecture
from app.models.subject import Chapter, Subject


def list_for_user(db: Session, user_id: int) -> list[tuple[Subject, int]]:
    """Matières de l'utilisateur, avec leur nombre de séances."""
    lecture_count = (
        select(func.count(Lecture.id)).where(Lecture.subject_id == Subject.id).scalar_subquery()
    )
    rows = db.execute(
        select(Subject, lecture_count)
        .where(Subject.user_id == user_id)
        .options(selectinload(Subject.chapters))
        .order_by(Subject.name)
    ).all()
    return [(subject, count) for subject, count in rows]


def get_owned(db: Session, subject_id: int, user_id: int) -> Subject | None:
    return db.scalar(
        select(Subject)
        .where(Subject.id == subject_id, Subject.user_id == user_id)
        .options(selectinload(Subject.chapters))
    )


def count_lectures(db: Session, subject_id: int) -> int:
    return db.scalar(select(func.count(Lecture.id)).where(Lecture.subject_id == subject_id)) or 0


def get_chapter(db: Session, chapter_id: int, subject_id: int) -> Chapter | None:
    return db.scalar(
        select(Chapter).where(Chapter.id == chapter_id, Chapter.subject_id == subject_id)
    )
