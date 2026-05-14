from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin_user, get_current_user
from ..models import Movie, User
from ..recommendations import get_similar_movies
from ..schemas import MovieCreate, MovieRead, MovieUpdate, RecommendationRead

router = APIRouter(prefix="/movies", tags=["movies"])


def _ensure_unique_imdb_id(db: Session, imdb_id: str | None, movie_id: int | None = None) -> None:
    if imdb_id is None:
        return
    query = db.query(Movie).filter(Movie.imdb_id == imdb_id)
    if movie_id is not None:
        query = query.filter(Movie.id != movie_id)
    if query.first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="IMDb id already exists")


@router.post("/", response_model=MovieRead, status_code=status.HTTP_201_CREATED)
def create_movie(
    payload: MovieCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> Movie:
    _ensure_unique_imdb_id(db, payload.imdb_id)
    movie = Movie(**payload.model_dump())
    db.add(movie)
    db.commit()
    db.refresh(movie)
    return movie


@router.get("/", response_model=list[MovieRead])
def list_movies(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[Movie]:
    return db.query(Movie).offset(skip).limit(limit).all()


@router.get("/{movie_id}", response_model=MovieRead)
def read_movie(
    movie_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Movie:
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    return movie


@router.get("/{movie_id}/similar", response_model=list[RecommendationRead])
def read_similar_movies(
    movie_id: int,
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[RecommendationRead]:
    if db.get(Movie, movie_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    recommendations = get_similar_movies(movie_id, limit)
    if recommendations is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No movie vector available. Train vectors first.",
        )
    return recommendations


@router.patch("/{movie_id}", response_model=MovieRead)
def update_movie(
    movie_id: int,
    payload: MovieUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> Movie:
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    _ensure_unique_imdb_id(db, payload.imdb_id, movie_id=movie_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(movie, field, value)
    db.commit()
    db.refresh(movie)
    return movie


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movie(
    movie_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> Response:
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    db.delete(movie)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
