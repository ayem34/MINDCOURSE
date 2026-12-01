"""Point d'entrée de l'API MindCourse.

Lancer en local : uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.services import pipeline, processing_service  # noqa: F401  (pipeline enregistre ses étapes)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Un traitement interrompu par un redémarrage est marqué en échec (il pourra être relancé).
    processing_service.fail_interrupted_jobs()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=f"{settings.app_name} API", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
