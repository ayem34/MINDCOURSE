"""Assistant du cours (questions-réponses) et « Explique-moi »."""

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.assistant import AskRequest, AskResponse, ExplainRequest, ExplanationResponse
from app.services import assistant_service, indexing_service
from app.services.subject_service import get_owned_or_404 as get_subject_or_404

router = APIRouter(tags=["assistant"])


@router.post("/subjects/{subject_id}/ask", response_model=AskResponse)
def ask(subject_id: int, data: AskRequest, db: DbSession, user: CurrentUser):
    return assistant_service.ask(db, subject_id, user.id, data)


@router.post("/subjects/{subject_id}/reindex", status_code=status.HTTP_204_NO_CONTENT)
def reindex_documents(subject_id: int, db: DbSession, user: CurrentUser) -> None:
    """Rattrape l'indexation des documents (ex. après une panne du service d'embeddings)."""
    get_subject_or_404(db, subject_id, user.id)
    indexing_service.index_subject_documents(db, subject_id)


@router.post("/lectures/{lecture_id}/explain", response_model=ExplanationResponse, status_code=status.HTTP_201_CREATED)
def explain(lecture_id: int, data: ExplainRequest, db: DbSession, user: CurrentUser):
    return assistant_service.explain(db, lecture_id, user.id, data.excerpt, data.mode)


@router.get("/lectures/{lecture_id}/explanations", response_model=list[ExplanationResponse])
def list_explanations(lecture_id: int, db: DbSession, user: CurrentUser):
    return assistant_service.list_explanations(db, lecture_id, user.id)


@router.delete("/explanations/{explanation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_explanation(explanation_id: int, db: DbSession, user: CurrentUser) -> None:
    assistant_service.delete_explanation(db, explanation_id, user.id)
