from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Grade = Literal["again", "hard", "good", "easy"]


class FlashcardInput(BaseModel):
    front: str = Field(min_length=1, max_length=2000)
    back: str = Field(min_length=1, max_length=4000)
    lecture_id: int | None = None


class FlashcardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    lecture_id: int | None
    front: str
    back: str
    interval_days: int
    repetitions: int
    due_on: date


class ReviewRequest(BaseModel):
    grade: Grade


class QuizRequest(BaseModel):
    lecture_ids: list[int] = Field(default_factory=list)  # vide : toute la matière
    count: int = Field(default=8, ge=3, le=20)
    focus_weak: bool = False  # insister sur les notions ratées aux quiz précédents


class QuizQuestion(BaseModel):
    question: str
    choices: list[str]
    answer_index: int
    explanation: str
    notion: str


class QuizResponse(BaseModel):
    questions: list[QuizQuestion]


class QuizResult(QuizQuestion):
    chosen_index: int | None


class AttemptCreate(BaseModel):
    questions: list[QuizResult] = Field(min_length=1, max_length=30)


class AttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    score: int
    total: int
    created_at: datetime


class WeakNotion(BaseModel):
    notion: str
    misses: int


class ProgressResponse(BaseModel):
    quiz_count: int
    average_percent: int | None
    recent_scores: list[int]  # pourcentages, du plus ancien au plus récent
    weak_notions: list[WeakNotion]
    cards_total: int
    cards_due: int
    cards_mastered: int  # intervalle ≥ 21 jours


class SheetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    content: str
    lecture_count: int
    created_at: datetime


class RevisionPlanRequest(BaseModel):
    exam_date: date
    exam_title: str = Field(default="Examen", max_length=200)
