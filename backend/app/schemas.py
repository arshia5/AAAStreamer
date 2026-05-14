from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import UserMovieStatusType


class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    is_active: bool = True
    is_admin: bool = False


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str


class UserUpdate(BaseModel):
    username: str | None = None
    email: str | None = None
    password: str | None = None
    is_active: bool | None = None
    is_admin: bool | None = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    is_active: bool
    is_admin: bool
    created_at: datetime
    updated_at: datetime


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    access_token_expires_in: int
    refresh_token_expires_in: int


class MovieBase(BaseModel):
    imdb_id: str
    movie_title: str
    year: int | None = None
    rated: str | None = None
    released: date | None = None
    duration: int | None = None
    plot: str | None = None
    poster_url: str | None = None
    box_office: int | None = None
    imdb_score: float | None = Field(default=None, ge=0, le=10)
    rotten_tomatoes: int | None = Field(default=None, ge=0, le=100)
    metacritic: int | None = Field(default=None, ge=0, le=100)


class MovieCreate(MovieBase):
    pass


class MovieUpdate(BaseModel):
    imdb_id: str | None = None
    movie_title: str | None = None
    year: int | None = None
    rated: str | None = None
    released: date | None = None
    duration: int | None = None
    plot: str | None = None
    poster_url: str | None = None
    box_office: int | None = None
    imdb_score: float | None = Field(default=None, ge=0, le=10)
    rotten_tomatoes: int | None = Field(default=None, ge=0, le=100)
    metacritic: int | None = Field(default=None, ge=0, le=100)


class MovieRead(MovieBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class RecommendationRead(BaseModel):
    movie: MovieRead
    similarity: float
    score: float | None = None


class TrainingJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: str
    stage: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    message: str | None = None
    progress_current: int = 0
    progress_total: int = 100
    progress_percent: float = 0
    user_vector_count: int = 0
    movie_vector_count: int = 0
    interaction_count: int = 0


class StatsCountsRead(BaseModel):
    users: int
    active_users: int
    admins: int
    movies: int
    interactions: int
    user_movie_statuses: int
    genres: int
    directors: int
    writers: int
    actors: int
    languages: int
    countries: int
    user_vectors: int
    movie_vectors: int


class NameCreate(BaseModel):
    name: str


class NameUpdate(BaseModel):
    name: str | None = None


class NameRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class InteractionCreate(BaseModel):
    movie_id: int
    rating: float = Field(ge=1, le=10)
    review_title: str
    review_body: str


class InteractionUpdate(BaseModel):
    rating: float | None = Field(default=None, ge=1, le=10)
    review_title: str | None = None
    review_body: str | None = None


class InteractionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    movie_id: int
    rating: float
    review_title: str
    review_body: str
    sentiment: float
    preference_score: float
    created_at: datetime
    updated_at: datetime


class UserMovieStatusCreate(BaseModel):
    movie_id: int
    status: UserMovieStatusType


class UserMovieStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    movie_id: int
    status: UserMovieStatusType
    created_at: datetime


class VectorUpsert(BaseModel):
    latent_features: list[float] | None = None
    bias: float = 0

    @field_validator("latent_features")
    @classmethod
    def validate_vector_length(cls, value: list[float] | None) -> list[float] | None:
        if value is not None and len(value) != 100:
            raise ValueError("latent_features must contain exactly 100 values")
        return value


class UserVectorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    latent_features: list[float] | None
    bias: float
    updated_at: datetime


class MovieVectorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    movie_id: int
    latent_features: list[float] | None
    bias: float
    updated_at: datetime
