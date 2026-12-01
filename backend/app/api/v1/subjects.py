from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.lecture import LectureCreate, LectureResponse
from app.schemas.subject import (
    ChapterInput,
    ChapterResponse,
    SubjectCreate,
    SubjectResponse,
    SubjectUpdate,
)
from app.services import lecture_service, subject_service

router = APIRouter(prefix="/subjects", tags=["matières"])


@router.get("", response_model=list[SubjectResponse])
def list_subjects(db: DbSession, user: CurrentUser):
    return subject_service.list_subjects(db, user.id)


@router.post("", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
def create_subject(data: SubjectCreate, db: DbSession, user: CurrentUser):
    return subject_service.create_subject(db, user.id, data)


@router.get("/{subject_id}", response_model=SubjectResponse)
def get_subject(subject_id: int, db: DbSession, user: CurrentUser):
    return subject_service.get_subject(db, subject_id, user.id)


@router.patch("/{subject_id}", response_model=SubjectResponse)
def update_subject(subject_id: int, data: SubjectUpdate, db: DbSession, user: CurrentUser):
    return subject_service.update_subject(db, subject_id, user.id, data)


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(subject_id: int, db: DbSession, user: CurrentUser) -> None:
    subject_service.delete_subject(db, subject_id, user.id)


@router.put("/{subject_id}/chapters", response_model=list[ChapterResponse])
def replace_plan(subject_id: int, chapters: list[ChapterInput], db: DbSession, user: CurrentUser):
    return subject_service.replace_plan(db, subject_id, user.id, chapters)


@router.get("/{subject_id}/lectures", response_model=list[LectureResponse])
def list_lectures(subject_id: int, db: DbSession, user: CurrentUser):
    return lecture_service.list_lectures(db, subject_id, user.id)


@router.post(
    "/{subject_id}/lectures", response_model=LectureResponse, status_code=status.HTTP_201_CREATED
)
def create_lecture(subject_id: int, data: LectureCreate, db: DbSession, user: CurrentUser):
    return lecture_service.create_lecture(db, subject_id, user.id, data)
