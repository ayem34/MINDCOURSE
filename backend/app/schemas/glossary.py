from datetime import time

from pydantic import BaseModel, ConfigDict, Field


class TermCreate(BaseModel):
    term: str = Field(min_length=1, max_length=120)
    definition: str = Field(default="", max_length=1000)


class TermUpdate(BaseModel):
    term: str | None = Field(default=None, min_length=1, max_length=120)
    definition: str | None = Field(default=None, max_length=1000)


class TermResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    term: str
    definition: str
    added_by_ai: bool


class PlanProposal(BaseModel):
    chapters: list[str]


class SlotProposal(BaseModel):
    subject_name: str
    subject_id: int | None  # None : matière pas encore créée
    weekday: int
    start_time: time
    end_time: time
    room: str
