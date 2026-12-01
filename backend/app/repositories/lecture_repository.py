from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.lecture import Lecture
from app.models.subject import Subject


def get_owned(db: Session, lecture_id: int, user_id: int) -> Lecture | None:
    """Une séance, seulement si sa matière appartient à l'utilisateur."""
    return db.scalar(
        select(Lecture)
        .join(Subject, Subject.id == Lecture.subject_id)
        .where(Lecture.id == lecture_id, Subject.user_id == user_id)
    )


def list_for_subject(db: Session, subject_id: int) -> list[Lecture]:
    return list(
        db.scalars(
            select(Lecture).where(Lecture.subject_id == subject_id).order_by(Lecture.number.desc())
        )
    )


def next_number(db: Session, subject_id: int) -> int:
    current = db.scalar(select(func.max(Lecture.number)).where(Lecture.subject_id == subject_id))
    return (current or 0) + 1
