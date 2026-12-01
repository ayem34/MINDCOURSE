from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.capture import MarkerKind


class AudioChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sequence: int
    started_at_ms: int
    duration_ms: int
    size_bytes: int


class RecordingSummary(BaseModel):
    chunk_count: int
    total_duration_ms: int
    next_sequence: int
    chunks: list[AudioChunkResponse]


class MarkerCreate(BaseModel):
    kind: MarkerKind
    offset_ms: int = Field(ge=0)
    note: str = Field(default="", max_length=1000)


class MarkerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: MarkerKind
    offset_ms: int
    note: str
    created_at: datetime


class PhotoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    offset_ms: int | None
    extracted_text: str | None
    created_at: datetime
