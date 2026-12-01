from fastapi import APIRouter

from app.api.v1 import assistant, auth, capture, documents, export, health, imports, lectures, planning, processing, revision, subjects

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(subjects.router)
api_router.include_router(lectures.router)
api_router.include_router(capture.router)
api_router.include_router(documents.router)
api_router.include_router(processing.router)
api_router.include_router(assistant.router)
api_router.include_router(planning.router)
api_router.include_router(export.router)
api_router.include_router(imports.router)
api_router.include_router(revision.router)
