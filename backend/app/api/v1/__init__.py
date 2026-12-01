from fastapi import APIRouter

from app.api.v1 import auth, health, lectures, subjects

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(subjects.router)
api_router.include_router(lectures.router)
