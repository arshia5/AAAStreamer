from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin_user
from ..models import Movie, MovieVector, User, UserVector
from ..schemas import MovieVectorRead, UserVectorRead, VectorUpsert

router = APIRouter(prefix="/vectors", tags=["vectors"])


@router.put("/users/{user_id}", response_model=UserVectorRead)
def upsert_user_vector(
    user_id: int,
    payload: VectorUpsert,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> UserVector:
    if db.get(User, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    vector = db.get(UserVector, user_id)
    if vector is None:
        vector = UserVector(user_id=user_id)
        db.add(vector)
    vector.latent_features = payload.latent_features
    vector.bias = payload.bias
    db.commit()
    db.refresh(vector)
    return vector


@router.get("/users/{user_id}", response_model=UserVectorRead)
def read_user_vector(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> UserVector:
    vector = db.get(UserVector, user_id)
    if vector is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User vector not found")
    return vector


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_vector(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> Response:
    vector = db.get(UserVector, user_id)
    if vector is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User vector not found")
    db.delete(vector)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/movies/{movie_id}", response_model=MovieVectorRead)
def upsert_movie_vector(
    movie_id: int,
    payload: VectorUpsert,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> MovieVector:
    if db.get(Movie, movie_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    vector = db.get(MovieVector, movie_id)
    if vector is None:
        vector = MovieVector(movie_id=movie_id)
        db.add(vector)
    vector.latent_features = payload.latent_features
    vector.bias = payload.bias
    db.commit()
    db.refresh(vector)
    return vector


@router.get("/movies/{movie_id}", response_model=MovieVectorRead)
def read_movie_vector(
    movie_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> MovieVector:
    vector = db.get(MovieVector, movie_id)
    if vector is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie vector not found")
    return vector


@router.delete("/movies/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movie_vector(
    movie_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> Response:
    vector = db.get(MovieVector, movie_id)
    if vector is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie vector not found")
    db.delete(vector)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
