"""add movie scores

Revision ID: 20260509_0002
Revises: 20260509_0001
Create Date: 2026-05-09 00:00:01.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260509_0002"
down_revision: Union[str, Sequence[str], None] = "20260509_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("movies", sa.Column("imdb_score", sa.Float(), nullable=True))
    op.add_column("movies", sa.Column("rotten_tomatoes", sa.Integer(), nullable=True))
    op.add_column("movies", sa.Column("metacritic", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("movies", "metacritic")
    op.drop_column("movies", "rotten_tomatoes")
    op.drop_column("movies", "imdb_score")
