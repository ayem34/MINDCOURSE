from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.lecture import LectureResponse, LectureUpdate
from app.services import lecture_service

router = APIRouter(prefix="/lectures", tags=["séances"])


@router.get("/{lecture_id}", response_model=LectureResponse)
def get_lecture(lecture_id: int, db: DbSession, user: CurrentUser):
    return lecture_service.get_owned_or_404(db, lecture_id, user.id)


@router.patch("/{lecture_id}", response_model=LectureResponse)
def update_lecture(lecture_id: int, data: LectureUpdate, db: DbSession, user: CurrentUser):
    return lecture_service.update_lecture(db, lecture_id, user.id, data)


@router.delete("/{lecture_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lecture(lecture_id: int, db: DbSession, user: CurrentUser) -> None:
    lecture_service.delete_lecture(db, lecture_id, user.id)
