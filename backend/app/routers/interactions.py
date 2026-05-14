from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Interaction, Movie, User
from ..schemas import InteractionCreate, InteractionRead, InteractionUpdate
from ..sentiment import (
    SentimentModelError,
    calculate_preference_score,
    predict_sentiment_score,
    review_text,
)

router = APIRouter(prefix="/interactions", tags=["interactions"])


def _get_interaction(db: Session, user_id: int, movie_id: int) -> Interaction:
    interaction = db.get(Interaction, (user_id, movie_id))
    if interaction is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interaction not found")
    return interaction


@router.post("/", response_model=InteractionRead, status_code=status.HTTP_201_CREATED)
def create_interaction(
    payload: InteractionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Interaction:
    if db.get(Movie, payload.movie_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    if db.get(Interaction, (current_user.id, payload.movie_id)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Interaction already exists")

    try:
        sentiment = predict_sentiment_score(review_text(payload.review_title, payload.review_body))
    except SentimentModelError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    interaction = Interaction(
        user_id=current_user.id,
        **payload.model_dump(),
        sentiment=sentiment,
        preference_score=calculate_preference_score(payload.rating, sentiment),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("/", response_model=list[InteractionRead])
def list_interactions(
    user_id: int | None = None,
    movie_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Interaction]:
    query = db.query(Interaction)
    if current_user.is_admin and user_id is not None:
        query = query.filter(Interaction.user_id == user_id)
    elif not current_user.is_admin:
        query = query.filter(Interaction.user_id == current_user.id)
    if movie_id is not None:
        query = query.filter(Interaction.movie_id == movie_id)
    return query.offset(skip).limit(limit).all()


@router.get("/{movie_id}", response_model=InteractionRead)
def read_interaction(
    movie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Interaction:
    return _get_interaction(db, current_user.id, movie_id)


@router.patch("/{movie_id}", response_model=InteractionRead)
def update_interaction(
    movie_id: int,
    payload: InteractionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Interaction:
    interaction = _get_interaction(db, current_user.id, movie_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(interaction, field, value)

    if "review_title" in data or "review_body" in data:
        try:
            interaction.sentiment = predict_sentiment_score(
                review_text(interaction.review_title, interaction.review_body)
            )
        except SentimentModelError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if "rating" in data or "review_title" in data or "review_body" in data:
        interaction.preference_score = calculate_preference_score(interaction.rating, interaction.sentiment)

    db.commit()
    db.refresh(interaction)
    return interaction


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interaction(
    movie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    interaction = _get_interaction(db, current_user.id, movie_id)
    db.delete(interaction)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
