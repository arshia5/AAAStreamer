from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin_user
from ..models import (
    Actor,
    Country,
    Director,
    Genre,
    Interaction,
    Language,
    Movie,
    MovieVector,
    User,
    UserMovieStatus,
    UserVector,
    Writer,
)
from ..schemas import StatsCountsRead

router = APIRouter(prefix="/stats", tags=["stats"])


def _count(db: Session, model) -> int:
    return int(db.query(func.count()).select_from(model).scalar() or 0)


@router.get("/counts", response_model=StatsCountsRead)
def read_counts(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
) -> StatsCountsRead:
    return StatsCountsRead(
        users=_count(db, User),
        active_users=int(db.query(func.count()).select_from(User).filter(User.is_active.is_(True)).scalar() or 0),
        admins=int(db.query(func.count()).select_from(User).filter(User.is_admin.is_(True)).scalar() or 0),
        movies=_count(db, Movie),
        interactions=_count(db, Interaction),
        user_movie_statuses=_count(db, UserMovieStatus),
        genres=_count(db, Genre),
        directors=_count(db, Director),
        writers=_count(db, Writer),
        actors=_count(db, Actor),
        languages=_count(db, Language),
        countries=_count(db, Country),
        user_vectors=_count(db, UserVector),
        movie_vectors=_count(db, MovieVector),
    )
