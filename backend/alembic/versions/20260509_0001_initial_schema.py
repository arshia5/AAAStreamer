"""initial schema

Revision ID: 20260509_0001
Revises:
Create Date: 2026-05-09 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.types import UserDefinedType

revision: str = "20260509_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


class Vector(UserDefinedType):
    cache_ok = True

    def __init__(self, dimensions: int):
        self.dimensions = dimensions

    def get_col_spec(self, **kw: object) -> str:
        return f"vector({self.dimensions})"


user_movie_status_type = postgresql.ENUM(
    "watched",
    "watchlist",
    "favorite",
    "disliked",
    name="user_movie_status_type",
    create_type=False,
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    user_movie_status_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("is_admin", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("username"),
    )

    op.create_table(
        "movies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("imdb_id", sa.String(), nullable=False),
        sa.Column("movie_title", sa.String(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("rated", sa.String(), nullable=True),
        sa.Column("released", sa.Date(), nullable=True),
        sa.Column("duration", sa.Integer(), nullable=True),
        sa.Column("plot", sa.Text(), nullable=True),
        sa.Column("poster_url", sa.String(), nullable=True),
        sa.Column("box_office", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("imdb_id"),
    )

    op.create_table(
        "genres",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "directors",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "writers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "actors",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "languages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "countries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=False)

    op.create_table(
        "movie_genres",
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("genre_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["genre_id"], ["genres.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("movie_id", "genre_id"),
    )
    op.create_index("ix_movie_genres_movie_id", "movie_genres", ["movie_id"], unique=False)
    op.create_index("ix_movie_genres_genre_id", "movie_genres", ["genre_id"], unique=False)

    op.create_table(
        "movie_directors",
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("director_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["director_id"], ["directors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("movie_id", "director_id"),
    )
    op.create_index("ix_movie_directors_movie_id", "movie_directors", ["movie_id"], unique=False)
    op.create_index("ix_movie_directors_director_id", "movie_directors", ["director_id"], unique=False)

    op.create_table(
        "movie_writers",
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("writer_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["writer_id"], ["writers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("movie_id", "writer_id"),
    )
    op.create_index("ix_movie_writers_movie_id", "movie_writers", ["movie_id"], unique=False)
    op.create_index("ix_movie_writers_writer_id", "movie_writers", ["writer_id"], unique=False)

    op.create_table(
        "movie_actors",
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["actors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("movie_id", "actor_id"),
    )
    op.create_index("ix_movie_actors_movie_id", "movie_actors", ["movie_id"], unique=False)
    op.create_index("ix_movie_actors_actor_id", "movie_actors", ["actor_id"], unique=False)

    op.create_table(
        "movie_languages",
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("language_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["language_id"], ["languages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("movie_id", "language_id"),
    )
    op.create_index("ix_movie_languages_movie_id", "movie_languages", ["movie_id"], unique=False)
    op.create_index("ix_movie_languages_language_id", "movie_languages", ["language_id"], unique=False)

    op.create_table(
        "movie_countries",
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("country_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["country_id"], ["countries.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("movie_id", "country_id"),
    )
    op.create_index("ix_movie_countries_movie_id", "movie_countries", ["movie_id"], unique=False)
    op.create_index("ix_movie_countries_country_id", "movie_countries", ["country_id"], unique=False)

    op.create_table(
        "interactions",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("rating", sa.Float(), nullable=False),
        sa.Column("review_title", sa.Text(), nullable=False),
        sa.Column("review_body", sa.Text(), nullable=False),
        sa.Column("sentiment", sa.Float(), nullable=False),
        sa.Column("preference_score", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "movie_id"),
    )
    op.create_index("ix_interactions_user_id", "interactions", ["user_id"], unique=False)
    op.create_index("ix_interactions_movie_id", "interactions", ["movie_id"], unique=False)

    op.create_table(
        "user_movie_status",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("status", user_movie_status_type, nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "movie_id", "status"),
    )
    op.create_index("ix_user_movie_status_user_id", "user_movie_status", ["user_id"], unique=False)
    op.create_index("ix_user_movie_status_movie_id", "user_movie_status", ["movie_id"], unique=False)
    op.create_index("ix_user_movie_status_status", "user_movie_status", ["status"], unique=False)

    op.create_table(
        "user_vectors",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("latent_features", Vector(100), nullable=True),
        sa.Column("bias", sa.Float(), server_default="0", nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "movie_vectors",
        sa.Column("movie_id", sa.Integer(), nullable=False),
        sa.Column("latent_features", Vector(100), nullable=True),
        sa.Column("bias", sa.Float(), server_default="0", nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["movie_id"], ["movies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("movie_id"),
    )


def downgrade() -> None:
    op.drop_table("movie_vectors")
    op.drop_table("user_vectors")
    op.drop_index("ix_user_movie_status_status", table_name="user_movie_status")
    op.drop_index("ix_user_movie_status_movie_id", table_name="user_movie_status")
    op.drop_index("ix_user_movie_status_user_id", table_name="user_movie_status")
    op.drop_table("user_movie_status")
    op.drop_index("ix_interactions_movie_id", table_name="interactions")
    op.drop_index("ix_interactions_user_id", table_name="interactions")
    op.drop_table("interactions")
    op.drop_index("ix_movie_countries_country_id", table_name="movie_countries")
    op.drop_index("ix_movie_countries_movie_id", table_name="movie_countries")
    op.drop_table("movie_countries")
    op.drop_index("ix_movie_languages_language_id", table_name="movie_languages")
    op.drop_index("ix_movie_languages_movie_id", table_name="movie_languages")
    op.drop_table("movie_languages")
    op.drop_index("ix_movie_actors_actor_id", table_name="movie_actors")
    op.drop_index("ix_movie_actors_movie_id", table_name="movie_actors")
    op.drop_table("movie_actors")
    op.drop_index("ix_movie_writers_writer_id", table_name="movie_writers")
    op.drop_index("ix_movie_writers_movie_id", table_name="movie_writers")
    op.drop_table("movie_writers")
    op.drop_index("ix_movie_directors_director_id", table_name="movie_directors")
    op.drop_index("ix_movie_directors_movie_id", table_name="movie_directors")
    op.drop_table("movie_directors")
    op.drop_index("ix_movie_genres_genre_id", table_name="movie_genres")
    op.drop_index("ix_movie_genres_movie_id", table_name="movie_genres")
    op.drop_table("movie_genres")
    op.drop_index("ix_refresh_tokens_token_hash", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_table("countries")
    op.drop_table("languages")
    op.drop_table("actors")
    op.drop_table("writers")
    op.drop_table("directors")
    op.drop_table("genres")
    op.drop_table("movies")
    op.drop_table("users")
    user_movie_status_type.drop(op.get_bind(), checkfirst=True)
