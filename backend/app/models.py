import enum

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import UserDefinedType

from .database import Base


class Vector(UserDefinedType):
    cache_ok = True

    def __init__(self, dimensions: int):
        self.dimensions = dimensions

    def get_col_spec(self, **kw: object) -> str:
        return f"vector({self.dimensions})"

    def bind_processor(self, dialect: object):
        def process(value: list[float] | tuple[float, ...] | None) -> str | None:
            if value is None:
                return None
            if len(value) != self.dimensions:
                raise ValueError(f"expected vector with {self.dimensions} dimensions")
            return "[" + ",".join(str(float(item)) for item in value) + "]"

        return process

    def result_processor(self, dialect: object, coltype: object):
        def process(value: object) -> list[float] | None:
            if value is None:
                return None
            if isinstance(value, str):
                return [float(item) for item in value.strip("[]").split(",") if item]
            return value

        return process


class UserMovieStatusType(str, enum.Enum):
    watched = "watched"
    watchlist = "watchlist"
    favorite = "favorite"
    disliked = "disliked"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    created_at = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    __table_args__ = (
        Index("ix_refresh_tokens_user_id", "user_id"),
        Index("ix_refresh_tokens_token_hash", "token_hash"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    expires_at = mapped_column(DateTime, nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    created_at = mapped_column(DateTime, nullable=False, server_default=func.now())


class Movie(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    imdb_id: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    movie_title: Mapped[str] = mapped_column(String, nullable=False)
    year: Mapped[int | None] = mapped_column(Integer)
    rated: Mapped[str | None] = mapped_column(String)
    released = mapped_column(Date)
    duration: Mapped[int | None] = mapped_column(Integer)
    plot: Mapped[str | None] = mapped_column(Text)
    poster_url: Mapped[str | None] = mapped_column(String)
    box_office: Mapped[int | None] = mapped_column(BigInteger)
    imdb_score: Mapped[float | None] = mapped_column(Float)
    rotten_tomatoes: Mapped[int | None] = mapped_column(Integer)
    metacritic: Mapped[int | None] = mapped_column(Integer)
    created_at = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class Genre(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class Director(Base):
    __tablename__ = "directors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class Writer(Base):
    __tablename__ = "writers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class Actor(Base):
    __tablename__ = "actors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class Language(Base):
    __tablename__ = "languages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class Country(Base):
    __tablename__ = "countries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class MovieGenre(Base):
    __tablename__ = "movie_genres"
    __table_args__ = (
        Index("ix_movie_genres_movie_id", "movie_id"),
        Index("ix_movie_genres_genre_id", "genre_id"),
    )

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    genre_id: Mapped[int] = mapped_column(ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True)


class MovieDirector(Base):
    __tablename__ = "movie_directors"
    __table_args__ = (
        Index("ix_movie_directors_movie_id", "movie_id"),
        Index("ix_movie_directors_director_id", "director_id"),
    )

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    director_id: Mapped[int] = mapped_column(ForeignKey("directors.id", ondelete="CASCADE"), primary_key=True)


class MovieWriter(Base):
    __tablename__ = "movie_writers"
    __table_args__ = (
        Index("ix_movie_writers_movie_id", "movie_id"),
        Index("ix_movie_writers_writer_id", "writer_id"),
    )

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    writer_id: Mapped[int] = mapped_column(ForeignKey("writers.id", ondelete="CASCADE"), primary_key=True)


class MovieActor(Base):
    __tablename__ = "movie_actors"
    __table_args__ = (
        Index("ix_movie_actors_movie_id", "movie_id"),
        Index("ix_movie_actors_actor_id", "actor_id"),
    )

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("actors.id", ondelete="CASCADE"), primary_key=True)


class MovieLanguage(Base):
    __tablename__ = "movie_languages"
    __table_args__ = (
        Index("ix_movie_languages_movie_id", "movie_id"),
        Index("ix_movie_languages_language_id", "language_id"),
    )

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    language_id: Mapped[int] = mapped_column(ForeignKey("languages.id", ondelete="CASCADE"), primary_key=True)


class MovieCountry(Base):
    __tablename__ = "movie_countries"
    __table_args__ = (
        Index("ix_movie_countries_movie_id", "movie_id"),
        Index("ix_movie_countries_country_id", "country_id"),
    )

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id", ondelete="CASCADE"), primary_key=True)


class Interaction(Base):
    __tablename__ = "interactions"
    __table_args__ = (
        Index("ix_interactions_user_id", "user_id"),
        Index("ix_interactions_movie_id", "movie_id"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    rating: Mapped[float] = mapped_column(Float, nullable=False)
    review_title: Mapped[str] = mapped_column(Text, nullable=False)
    review_body: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment: Mapped[float] = mapped_column(Float, nullable=False)
    preference_score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class UserMovieStatus(Base):
    __tablename__ = "user_movie_status"
    __table_args__ = (
        Index("ix_user_movie_status_user_id", "user_id"),
        Index("ix_user_movie_status_movie_id", "movie_id"),
        Index("ix_user_movie_status_status", "status"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    status: Mapped[UserMovieStatusType] = mapped_column(
        SAEnum(UserMovieStatusType, name="user_movie_status_type"),
        primary_key=True,
    )
    created_at = mapped_column(DateTime, nullable=False, server_default=func.now())


class UserVector(Base):
    __tablename__ = "user_vectors"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    latent_features = mapped_column(Vector(100))
    bias: Mapped[float] = mapped_column(Float, nullable=False, server_default="0")
    updated_at = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class MovieVector(Base):
    __tablename__ = "movie_vectors"

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
    latent_features = mapped_column(Vector(100))
    bias: Mapped[float] = mapped_column(Float, nullable=False, server_default="0")
    updated_at = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
