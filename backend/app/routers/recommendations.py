from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..dependencies import get_current_admin_user, get_current_user
from ..models import User
from ..recommendations import get_training_status, get_user_recommendations, start_training_job
from ..schemas import RecommendationRead, TrainingJobRead

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.post("/train", response_model=TrainingJobRead, status_code=status.HTTP_202_ACCEPTED)
def train_recommendations(_: User = Depends(get_current_admin_user)) -> TrainingJobRead:
    job = start_training_job()
    if job is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Recommendation training is already running")
    return job


@router.get("/train/status", response_model=TrainingJobRead)
def read_training_status(_: User = Depends(get_current_admin_user)) -> TrainingJobRead:
    return get_training_status()


@router.get("/me", response_model=list[RecommendationRead])
def read_my_recommendations(
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
) -> list[RecommendationRead]:
    recommendations = get_user_recommendations(current_user.id, limit)
    if not recommendations:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No recommendations available. Train vectors first or add interactions for this user.",
        )
    return recommendations
