from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.planning import SuggestionStatus, TaskKind, TaskPriority, TaskStatus


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    notes: str = Field(default="", max_length=4000)
    kind: TaskKind = TaskKind.HOMEWORK
    priority: TaskPriority = TaskPriority.NORMAL
    due_date: date | None = None
    subject_id: int | None = None
    lecture_id: int | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    notes: str | None = Field(default=None, max_length=4000)
    kind: TaskKind | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None
    subject_id: int | None = None


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    notes: str
    kind: TaskKind
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None
    completed_at: datetime | None
    subject_id: int | None
    lecture_id: int | None
    suggestion_status: SuggestionStatus | None
    evidence_quote: str | None
    evidence_ms: int | None
    created_at: datetime


class SlotInput(BaseModel):
    subject_id: int
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    room: str = Field(default="", max_length=80)

    @model_validator(mode="after")
    def check_order(self) -> "SlotInput":
        if self.end_time <= self.start_time:
            raise ValueError("L'heure de fin doit être après l'heure de début.")
        return self


class SlotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    weekday: int
    start_time: time
    end_time: time
    room: str


class TodaySlot(BaseModel):
    slot: SlotResponse
    subject_name: str
    subject_color: str
    lecture_id: int | None  # séance du jour déjà créée pour cette matière


class TodayResponse(BaseModel):
    date: date
    slots: list[TodaySlot]
    overdue: list[TaskResponse]
    due_today: list[TaskResponse]
    upcoming: list[TaskResponse]  # 7 prochains jours
    upcoming_exams: list[TaskResponse]
    pending_suggestions: list[TaskResponse]
