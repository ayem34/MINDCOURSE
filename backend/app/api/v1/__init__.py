from fastapi import APIRouter

from app.api.v1 import auth, capture, documents, health, lectures, subjects

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(subjects.router)
api_router.include_router(lectures.router)
api_router.include_router(capture.router)
api_router.include_router(documents.router)
