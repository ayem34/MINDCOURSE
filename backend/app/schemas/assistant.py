from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AnswerCase = Literal["covered", "partial", "planned", "not_in_course"]
ExplainMode = Literal["simpler", "example", "step_by_step"]


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=6000)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    lecture_id: int | None = None  # limite la recherche à une séance
    history: list[HistoryMessage] = Field(default_factory=list, max_length=10)


class Citation(BaseModel):
    ref: str  # "S3"
    source_type: Literal["transcript", "photo", "document"]
    lecture_id: int | None
    lecture_number: int | None
    lecture_title: str | None
    start_ms: int | None
    document_id: int | None
    document_name: str | None
    page: int | None
    photo_id: int | None
    excerpt: str


class AskResponse(BaseModel):
    case: AnswerCase
    answer: str
    complement: str
    planned_chapter: str | None
    citations: list[Citation]


class ExplainRequest(BaseModel):
    excerpt: str = Field(min_length=3, max_length=8000)
    mode: ExplainMode = "simpler"


class ExplanationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    marker_id: int | None
    mode: str
    excerpt: str
    content: str
    created_at: datetime
    citations: list[Citation] = []
