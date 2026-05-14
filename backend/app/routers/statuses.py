from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Movie, User, UserMovieStatus, UserMovieStatusType
from ..schemas import UserMovieStatusCreate, UserMovieStatusRead

router = APIRouter(prefix="/statuses", tags=["user movie status"])


@router.post("/", response_model=UserMovieStatusRead, status_code=status.HTTP_201_CREATED)
def create_status(
    payload: UserMovieStatusCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserMovieStatus:
    if db.get(Movie, payload.movie_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    key = (current_user.id, payload.movie_id, payload.status)
    if db.get(UserMovieStatus, key) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Status already exists")
    item = UserMovieStatus(user_id=current_user.id, movie_id=payload.movie_id, status=payload.status)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/", response_model=list[UserMovieStatusRead])
def list_statuses(
    user_id: int | None = None,
    movie_id: int | None = None,
    status_value: UserMovieStatusType | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[UserMovieStatus]:
    query = db.query(UserMovieStatus)
    if current_user.is_admin and user_id is not None:
        query = query.filter(UserMovieStatus.user_id == user_id)
    elif not current_user.is_admin:
        query = query.filter(UserMovieStatus.user_id == current_user.id)
    if movie_id is not None:
        query = query.filter(UserMovieStatus.movie_id == movie_id)
    if status_value is not None:
        query = query.filter(UserMovieStatus.status == status_value)
    return query.offset(skip).limit(limit).all()


@router.delete("/{movie_id}/{status_value}", status_code=status.HTTP_204_NO_CONTENT)
def delete_status(
    movie_id: int,
    status_value: UserMovieStatusType,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    item = db.get(UserMovieStatus, (current_user.id, movie_id, status_value))
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Status not found")
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
