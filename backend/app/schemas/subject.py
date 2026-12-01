from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

HEX_COLOR = r"^#[0-9a-fA-F]{6}$"


class ChapterInput(BaseModel):
    id: int | None = None  # absent = nouveau chapitre
    title: str = Field(min_length=1, max_length=255)


class ChapterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int
    title: str


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    teacher: str | None = Field(default=None, max_length=120)
    color: str = Field(default="#2563eb", pattern=HEX_COLOR)


class SubjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    teacher: str | None = Field(default=None, max_length=120)
    color: str | None = Field(default=None, pattern=HEX_COLOR)


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    teacher: str | None
    color: str
    created_at: datetime
    lecture_count: int = 0
    chapters: list[ChapterResponse] = []
