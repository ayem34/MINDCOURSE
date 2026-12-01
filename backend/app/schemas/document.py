from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.document import DocumentStatus


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    lecture_id: int | None
    filename: str
    kind: str
    size_bytes: int
    status: DocumentStatus
    error: str | None
    page_count: int = 0
    created_at: datetime


class DocumentPageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int
    text: str
