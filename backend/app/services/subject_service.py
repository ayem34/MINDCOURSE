from sqlalchemy.orm import Session

from app.core import storage
from app.core.errors import NotFoundError, ValidationFailed
from app.models.subject import Chapter, Subject
from app.repositories import lecture_repository, subject_repository
from app.schemas.subject import (
    ChapterInput,
    ChapterResponse,
    SubjectCreate,
    SubjectResponse,
    SubjectUpdate,
)

SUBJECT_NOT_FOUND = "Matière introuvable."


def _to_response(subject: Subject, lecture_count: int) -> SubjectResponse:
    return SubjectResponse(
        id=subject.id,
        name=subject.name,
        teacher=subject.teacher,
        color=subject.color,
        created_at=subject.created_at,
        lecture_count=lecture_count,
        chapters=[ChapterResponse.model_validate(c) for c in subject.chapters],
    )


def get_owned_or_404(db: Session, subject_id: int, user_id: int) -> Subject:
    subject = subject_repository.get_owned(db, subject_id, user_id)
    if subject is None:
        raise NotFoundError(SUBJECT_NOT_FOUND)
    return subject


def list_subjects(db: Session, user_id: int) -> list[SubjectResponse]:
    return [_to_response(s, n) for s, n in subject_repository.list_for_user(db, user_id)]


def get_subject(db: Session, subject_id: int, user_id: int) -> SubjectResponse:
    subject = get_owned_or_404(db, subject_id, user_id)
    return _to_response(subject, subject_repository.count_lectures(db, subject.id))


def create_subject(db: Session, user_id: int, data: SubjectCreate) -> SubjectResponse:
    subject = Subject(user_id=user_id, **data.model_dump())
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return _to_response(subject, 0)


def update_subject(
    db: Session, subject_id: int, user_id: int, data: SubjectUpdate
) -> SubjectResponse:
    subject = get_owned_or_404(db, subject_id, user_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(subject, field, value)
    db.commit()
    return get_subject(db, subject_id, user_id)


def delete_subject(db: Session, subject_id: int, user_id: int) -> None:
    subject = get_owned_or_404(db, subject_id, user_id)
    lecture_ids = [lecture.id for lecture in lecture_repository.list_for_subject(db, subject_id)]
    db.delete(subject)
    db.commit()
    # Les fichiers sont supprimés après la base : en cas d'erreur, rien n'est perdu à moitié.
    storage.delete_folder(storage.subject_folder(subject_id))
    for lecture_id in lecture_ids:
        storage.delete_folder(storage.lecture_folder(lecture_id))


def replace_plan(
    db: Session, subject_id: int, user_id: int, chapters: list[ChapterInput]
) -> list[ChapterResponse]:
    """Remplace le plan du cours par la liste reçue, dans cet ordre.

    Un chapitre avec un id est conservé (les séances qui y sont rattachées
    gardent leur lien) ; sans id, il est créé ; absent de la liste, il est supprimé.
    """
    subject = get_owned_or_404(db, subject_id, user_id)
    existing = {c.id: c for c in subject.chapters}

    unknown = [c.id for c in chapters if c.id is not None and c.id not in existing]
    if unknown:
        raise ValidationFailed("Chapitre inconnu dans cette matière.")

    kept_ids = {c.id for c in chapters if c.id is not None}
    for chapter in list(subject.chapters):
        if chapter.id not in kept_ids:
            subject.chapters.remove(chapter)
    # Positions temporaires négatives : évite un conflit d'unicité pendant le réordonnancement.
    for chapter in subject.chapters:
        chapter.position = -chapter.id
    db.flush()

    for position, item in enumerate(chapters, start=1):
        if item.id is not None:
            chapter = existing[item.id]
            chapter.position = position
            chapter.title = item.title.strip()
        else:
            subject.chapters.append(Chapter(position=position, title=item.title.strip()))
    db.commit()
    db.refresh(subject)
    return [ChapterResponse.model_validate(c) for c in subject.chapters]
