"""Tâches, suggestions de l'IA, emploi du temps et écran « Aujourd'hui »."""

from datetime import date

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.models.planning import TaskStatus
from app.schemas.planning import SlotInput, SlotResponse, TaskCreate, TaskResponse, TaskUpdate, TodayResponse
from app.services import task_service

router = APIRouter(tags=["tâches et agenda"])


@router.get("/today", response_model=TodayResponse)
def today(db: DbSession, user: CurrentUser, on: date | None = None):
    return task_service.today(db, user.id, on)


@router.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    db: DbSession,
    user: CurrentUser,
    status: TaskStatus | None = None,
    subject_id: int | None = None,
    lecture_id: int | None = None,
):
    return task_service.list_tasks(db, user.id, status=status, subject_id=subject_id, lecture_id=lecture_id)


@router.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate, db: DbSession, user: CurrentUser):
    return task_service.create_task(db, user.id, data)


@router.get("/tasks/suggestions", response_model=list[TaskResponse])
def list_suggestions(db: DbSession, user: CurrentUser, lecture_id: int | None = None):
    return task_service.list_suggestions(db, user.id, lecture_id)


@router.post("/tasks/{task_id}/accept", response_model=TaskResponse)
def accept_suggestion(task_id: int, db: DbSession, user: CurrentUser, edits: TaskUpdate | None = None):
    return task_service.review_suggestion(db, task_id, user.id, accept=True, edits=edits)


@router.post("/tasks/{task_id}/reject", response_model=TaskResponse)
def reject_suggestion(task_id: int, db: DbSession, user: CurrentUser):
    return task_service.review_suggestion(db, task_id, user.id, accept=False)


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, data: TaskUpdate, db: DbSession, user: CurrentUser):
    return task_service.update_task(db, task_id, user.id, data)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: DbSession, user: CurrentUser) -> None:
    task_service.delete_task(db, task_id, user.id)


@router.get("/timetable", response_model=list[SlotResponse])
def list_slots(db: DbSession, user: CurrentUser):
    return task_service.list_slots(db, user.id)


@router.post("/timetable", response_model=SlotResponse, status_code=status.HTTP_201_CREATED)
def create_slot(data: SlotInput, db: DbSession, user: CurrentUser):
    return task_service.create_slot(db, user.id, data)


@router.put("/timetable/{slot_id}", response_model=SlotResponse)
def update_slot(slot_id: int, data: SlotInput, db: DbSession, user: CurrentUser):
    return task_service.update_slot(db, slot_id, user.id, data)


@router.delete("/timetable/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_slot(slot_id: int, db: DbSession, user: CurrentUser) -> None:
    task_service.delete_slot(db, slot_id, user.id)
