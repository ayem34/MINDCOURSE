"""Route de santé : permet de vérifier que l'API et la base fonctionnent."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings
from app.db.session import database_is_reachable

router = APIRouter(tags=["santé"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    app: str
    environment: str
    database: Literal["ok", "indisponible"]


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        environment=settings.app_env,
        database="ok" if database_is_reachable() else "indisponible",
    )
