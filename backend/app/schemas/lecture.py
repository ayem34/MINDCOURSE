from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.lecture import LectureStatus


class LectureCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)  # défaut : « Séance N »
    held_on: date | None = None  # défaut : aujourd'hui
    chapter_id: int | None = None


class LectureUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    held_on: date | None = None
    chapter_id: int | None = None
    personal_notes: str | None = None


class LectureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    chapter_id: int | None
    number: int
    title: str
    held_on: date
    status: LectureStatus
    personal_notes: str
    created_at: datetime
