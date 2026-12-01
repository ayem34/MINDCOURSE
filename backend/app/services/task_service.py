"""Tâches (manuelles ou proposées par l'IA), emploi du temps et écran « Aujourd'hui »."""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationFailed
from app.models.lecture import Lecture
from app.models.planning import SuggestionStatus, Task, TaskKind, TaskStatus, TimetableSlot
from app.models.subject import Subject
from app.schemas.planning import SlotInput, TaskCreate, TaskResponse, TaskUpdate, TodayResponse, TodaySlot, SlotResponse
from app.services.lecture_service import get_owned_or_404 as get_lecture_or_404
from app.services.subject_service import get_owned_or_404 as get_subject_or_404

TASK_NOT_FOUND = "Tâche introuvable."


def _visible(statement):
    """Une suggestion de l'IA n'est une vraie tâche qu'une fois acceptée."""
    return statement.where(
        (Task.suggestion_status.is_(None)) | (Task.suggestion_status == SuggestionStatus.ACCEPTED)
    )


def get_owned_or_404(db: Session, task_id: int, user_id: int) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user_id))
    if task is None:
        raise NotFoundError(TASK_NOT_FOUND)
    return task


def list_tasks(
    db: Session, user_id: int, *, status: TaskStatus | None = None, subject_id: int | None = None, lecture_id: int | None = None
) -> list[Task]:
    statement = _visible(select(Task).where(Task.user_id == user_id))
    if status is not None:
        statement = statement.where(Task.status == status)
    if subject_id is not None:
        statement = statement.where(Task.subject_id == subject_id)
    if lecture_id is not None:
        statement = statement.where(Task.lecture_id == lecture_id)
    return list(db.scalars(statement.order_by(Task.status, Task.due_date.nulls_last(), Task.id)))


def create_task(db: Session, user_id: int, data: TaskCreate) -> Task:
    if data.subject_id is not None:
        get_subject_or_404(db, data.subject_id, user_id)
    if data.lecture_id is not None:
        lecture = get_lecture_or_404(db, data.lecture_id, user_id)
        data.subject_id = data.subject_id or lecture.subject_id
    task = Task(user_id=user_id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task(db: Session, task_id: int, user_id: int, data: TaskUpdate) -> Task:
    task = get_owned_or_404(db, task_id, user_id)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("subject_id") is not None:
        get_subject_or_404(db, changes["subject_id"], user_id)
    if "title" in changes and changes["title"] is None:
        changes.pop("title")
    if "status" in changes:
        task.completed_at = datetime.now(timezone.utc) if changes["status"] == TaskStatus.DONE else None
    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int, user_id: int) -> None:
    db.delete(get_owned_or_404(db, task_id, user_id))
    db.commit()


# --- Suggestions de l'IA ---

def list_suggestions(db: Session, user_id: int, lecture_id: int | None = None) -> list[Task]:
    statement = select(Task).where(Task.user_id == user_id, Task.suggestion_status == SuggestionStatus.PENDING)
    if lecture_id is not None:
        statement = statement.where(Task.lecture_id == lecture_id)
    return list(db.scalars(statement.order_by(Task.lecture_id, Task.evidence_ms)))


def review_suggestion(db: Session, task_id: int, user_id: int, accept: bool, edits: TaskUpdate | None = None) -> Task:
    task = get_owned_or_404(db, task_id, user_id)
    if task.suggestion_status != SuggestionStatus.PENDING:
        raise ValidationFailed("Cette suggestion a déjà été traitée.")
    if accept and edits is not None:
        update_task(db, task_id, user_id, edits)
    task.suggestion_status = SuggestionStatus.ACCEPTED if accept else SuggestionStatus.REJECTED
    db.commit()
    db.refresh(task)
    return task


# --- Emploi du temps ---

def _check_slot_subject(db: Session, user_id: int, subject_id: int) -> None:
    get_subject_or_404(db, subject_id, user_id)


def list_slots(db: Session, user_id: int) -> list[TimetableSlot]:
    return list(
        db.scalars(
            select(TimetableSlot).where(TimetableSlot.user_id == user_id).order_by(TimetableSlot.weekday, TimetableSlot.start_time)
        )
    )


def create_slot(db: Session, user_id: int, data: SlotInput) -> TimetableSlot:
    _check_slot_subject(db, user_id, data.subject_id)
    slot = TimetableSlot(user_id=user_id, **data.model_dump())
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


def _get_slot(db: Session, slot_id: int, user_id: int) -> TimetableSlot:
    slot = db.scalar(select(TimetableSlot).where(TimetableSlot.id == slot_id, TimetableSlot.user_id == user_id))
    if slot is None:
        raise NotFoundError("Créneau introuvable.")
    return slot


def update_slot(db: Session, slot_id: int, user_id: int, data: SlotInput) -> TimetableSlot:
    slot = _get_slot(db, slot_id, user_id)
    _check_slot_subject(db, user_id, data.subject_id)
    for field, value in data.model_dump().items():
        setattr(slot, field, value)
    db.commit()
    db.refresh(slot)
    return slot


def delete_slot(db: Session, slot_id: int, user_id: int) -> None:
    db.delete(_get_slot(db, slot_id, user_id))
    db.commit()


# --- Aujourd'hui ---

def today(db: Session, user_id: int, on: date | None = None) -> TodayResponse:
    on = on or date.today()
    slots = [s for s in list_slots(db, user_id) if s.weekday == on.weekday()]
    subjects = {s.id: s for s in db.scalars(select(Subject).where(Subject.user_id == user_id))}
    lectures_today = {
        lecture.subject_id: lecture.id
        for lecture in db.scalars(
            select(Lecture).join(Subject, Subject.id == Lecture.subject_id).where(Subject.user_id == user_id, Lecture.held_on == on)
        )
    }
    todo = list_tasks(db, user_id, status=TaskStatus.TODO)
    to_response = TaskResponse.model_validate
    return TodayResponse(
        date=on,
        slots=[
            TodaySlot(
                slot=SlotResponse.model_validate(slot),
                subject_name=subjects[slot.subject_id].name,
                subject_color=subjects[slot.subject_id].color,
                lecture_id=lectures_today.get(slot.subject_id),
            )
            for slot in slots
            if slot.subject_id in subjects
        ],
        overdue=[to_response(t) for t in todo if t.due_date and t.due_date < on],
        due_today=[to_response(t) for t in todo if t.due_date == on],
        upcoming=[to_response(t) for t in todo if t.due_date and on < t.due_date <= on + timedelta(days=7)],
        upcoming_exams=[to_response(t) for t in todo if t.kind == TaskKind.EXAM and t.due_date and t.due_date >= on][:5],
        pending_suggestions=[to_response(t) for t in list_suggestions(db, user_id)],
    )
