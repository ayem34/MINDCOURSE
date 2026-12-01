"""Erreurs métier, traduites en réponses HTTP en un seul endroit.

Les services lèvent ces erreurs ; ils ne connaissent pas HTTP.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.ai.base import AIError


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class AuthenticationError(AppError):
    status_code = 401


class ValidationFailed(AppError):
    status_code = 422


class PayloadTooLarge(AppError):
    status_code = 413


class ServiceUnavailable(AppError):
    status_code = 503


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(AIError)
    async def handle_ai_error(_: Request, exc: AIError) -> JSONResponse:
        # Le service d'IA (Groq, OpenAI…) a échoué : erreur côté fournisseur, pas côté application.
        return JSONResponse(status_code=502, content={"detail": f"Le service d'IA n'a pas pu répondre. {exc}"})
