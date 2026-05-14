from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin_user, get_current_user
from ..models import (
    Actor,
    Country,
    Director,
    Genre,
    Language,
    Movie,
    MovieActor,
    MovieCountry,
    MovieDirector,
    MovieGenre,
    MovieLanguage,
    MovieWriter,
    User,
    Writer,
)

router = APIRouter(prefix="/movies/{movie_id}/links", tags=["movie links"])

LINKS = {
    "genres": (MovieGenre, Genre, "genre_id"),
    "directors": (MovieDirector, Director, "director_id"),
    "writers": (MovieWriter, Writer, "writer_id"),
    "actors": (MovieActor, Actor, "actor_id"),
    "languages": (MovieLanguage, Language, "language_id"),
    "countries": (MovieCountry, Country, "country_id"),
}


def _link_config(link_name: str):
    config = LINKS.get(link_name)
    if config is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link type not found")
    return config


def _ensure_movie(db: Session, movie_id: int) -> None:
    if db.get(Movie, movie_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")


@router.get("/{link_name}")
def list_links(
    movie_id: int,
    link_name: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[dict[str, int]]:
    link_model, _, id_field = _link_config(link_name)
    _ensure_movie(db, movie_id)
    return [
        {"movie_id": row.movie_id, id_field: getattr(row, id_field)}
        for row in db.query(link_model).filter(link_model.movie_id == movie_id).all()
    ]


@router.post("/{link_name}/{item_id}", status_code=status.HTTP_201_CREATED)
def create_link(
    movie_id: int,
    link_name: str,
    item_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> dict[str, int]:
    link_model, target_model, id_field = _link_config(link_name)
    _ensure_movie(db, movie_id)
    if db.get(target_model, item_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked item not found")
    if db.get(link_model, (movie_id, item_id)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Link already exists")
    link = link_model(movie_id=movie_id, **{id_field: item_id})
    db.add(link)
    db.commit()
    return {"movie_id": movie_id, id_field: item_id}


@router.delete("/{link_name}/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(
    movie_id: int,
    link_name: str,
    item_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> Response:
    link_model, _, _ = _link_config(link_name)
    link = db.get(link_model, (movie_id, item_id))
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")
    db.delete(link)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
