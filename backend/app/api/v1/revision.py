"""Révision : flashcards, quiz, progression, fiche de synthèse, plan avant examen."""

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.planning import TaskResponse
from app.schemas.revision import (
    AttemptCreate,
    AttemptResponse,
    FlashcardInput,
    FlashcardResponse,
    ProgressResponse,
    QuizRequest,
    QuizResponse,
    ReviewRequest,
    RevisionPlanRequest,
    SheetResponse,
)
from app.services import revision_service

router = APIRouter(tags=["révision"])


@router.get("/flashcards/due", response_model=list[FlashcardResponse])
def due_cards(db: DbSession, user: CurrentUser, subject_id: int | None = None):
    return revision_service.due_cards(db, user.id, subject_id)


@router.get("/subjects/{subject_id}/flashcards", response_model=list[FlashcardResponse])
def list_cards(subject_id: int, db: DbSession, user: CurrentUser):
    return revision_service.list_cards(db, subject_id, user.id)


@router.post("/subjects/{subject_id}/flashcards", response_model=FlashcardResponse, status_code=status.HTTP_201_CREATED)
def create_card(subject_id: int, data: FlashcardInput, db: DbSession, user: CurrentUser):
    return revision_service.create_card(db, subject_id, user.id, data)


@router.post("/lectures/{lecture_id}/flashcards/generate")
def generate_cards(lecture_id: int, db: DbSession, user: CurrentUser) -> dict[str, int]:
    return {"created": revision_service.generate_cards(db, lecture_id, user.id)}


@router.put("/flashcards/{card_id}", response_model=FlashcardResponse)
def update_card(card_id: int, data: FlashcardInput, db: DbSession, user: CurrentUser):
    return revision_service.update_card(db, card_id, user.id, data)


@router.delete("/flashcards/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_card(card_id: int, db: DbSession, user: CurrentUser) -> None:
    revision_service.delete_card(db, card_id, user.id)


@router.post("/flashcards/{card_id}/review", response_model=FlashcardResponse)
def review_card(card_id: int, data: ReviewRequest, db: DbSession, user: CurrentUser):
    return revision_service.review_card(db, card_id, user.id, data.grade)


@router.post("/subjects/{subject_id}/quiz", response_model=QuizResponse)
def generate_quiz(subject_id: int, data: QuizRequest, db: DbSession, user: CurrentUser):
    return QuizResponse(
        questions=revision_service.generate_quiz(db, subject_id, user.id, data.lecture_ids, data.count, data.focus_weak)
    )


@router.post("/subjects/{subject_id}/quiz/attempts", response_model=AttemptResponse, status_code=status.HTTP_201_CREATED)
def save_attempt(subject_id: int, data: AttemptCreate, db: DbSession, user: CurrentUser):
    return revision_service.save_attempt(db, subject_id, user.id, data)


@router.get("/subjects/{subject_id}/progress", response_model=ProgressResponse)
def progress(subject_id: int, db: DbSession, user: CurrentUser):
    return revision_service.progress(db, subject_id, user.id)


@router.get("/subjects/{subject_id}/sheet", response_model=SheetResponse)
def get_sheet(subject_id: int, db: DbSession, user: CurrentUser):
    return revision_service.get_sheet(db, subject_id, user.id)


@router.post("/subjects/{subject_id}/sheet", response_model=SheetResponse)
def generate_sheet(subject_id: int, db: DbSession, user: CurrentUser):
    return revision_service.generate_sheet(db, subject_id, user.id)


@router.post("/subjects/{subject_id}/revision-plan", response_model=list[TaskResponse], status_code=status.HTTP_201_CREATED)
def revision_plan(subject_id: int, data: RevisionPlanRequest, db: DbSession, user: CurrentUser):
    return revision_service.revision_plan(db, subject_id, user.id, data)
