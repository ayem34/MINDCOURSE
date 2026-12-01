from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.notes import JobStatus, NoteLevel


class TranscriptSegmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start_ms: int
    end_ms: int
    text: str


class NoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    level: NoteLevel
    content: str
    created_at: datetime


class NotesRequest(BaseModel):
    level: NoteLevel


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    status: JobStatus
    step: str
    progress: int
    error: str | None
    created_at: datetime
    finished_at: datetime | None
