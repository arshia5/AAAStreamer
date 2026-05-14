from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
from threading import Lock
from typing import Any

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from .database import SessionLocal
from .models import Interaction, MovieVector, UserVector

VECTOR_DIMENSIONS = 100
TRAINING_BATCH_SIZE = 1_000
SVD_EPOCHS = 20
MIN_PERSONALIZED_INTERACTIONS = 5
POPULARITY_PRIOR_WEIGHT = 50
BASE_DIR = Path(__file__).resolve().parents[1]
SURPRISE_DATA_FOLDER = BASE_DIR / "ml" / "surprise_data"


@dataclass
class TrainingJobStatus:
    status: str = "idle"
    stage: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    message: str | None = None
    progress_current: int = 0
    progress_total: int = 100
    progress_percent: float = 0.0
    user_vector_count: int = 0
    movie_vector_count: int = 0
    interaction_count: int = 0


executor = ThreadPoolExecutor(max_workers=1)
job_lock = Lock()
job_status = TrainingJobStatus()
current_future: Future | None = None


def _utcnow() -> datetime:
    return datetime.utcnow()


def get_training_status() -> TrainingJobStatus:
    with job_lock:
        return _snapshot_status_locked()


def start_training_job() -> TrainingJobStatus | None:
    global current_future
    with job_lock:
        if job_status.status == "running":
            return None
        job_status.status = "running"
        job_status.stage = "queued"
        job_status.started_at = _utcnow()
        job_status.finished_at = None
        job_status.message = "Training started"
        job_status.progress_current = 0
        job_status.progress_total = 100
        job_status.progress_percent = 0.0
        job_status.user_vector_count = 0
        job_status.movie_vector_count = 0
        job_status.interaction_count = 0
        current_future = executor.submit(_train_and_store_vectors)
        return _snapshot_status_locked()


def _snapshot_status_locked() -> TrainingJobStatus:
    return TrainingJobStatus(
        status=job_status.status,
        stage=job_status.stage,
        started_at=job_status.started_at,
        finished_at=job_status.finished_at,
        message=job_status.message,
        progress_current=job_status.progress_current,
        progress_total=job_status.progress_total,
        progress_percent=job_status.progress_percent,
        user_vector_count=job_status.user_vector_count,
        movie_vector_count=job_status.movie_vector_count,
        interaction_count=job_status.interaction_count,
    )


def _set_job_done(
    status: str,
    message: str,
    interaction_count: int = 0,
    user_vector_count: int = 0,
    movie_vector_count: int = 0,
) -> None:
    with job_lock:
        job_status.status = status
        job_status.stage = "completed" if status == "succeeded" else "failed"
        job_status.finished_at = _utcnow()
        job_status.message = message
        if status == "succeeded":
            job_status.progress_current = job_status.progress_total
            job_status.progress_percent = 100.0
        job_status.interaction_count = interaction_count
        job_status.user_vector_count = user_vector_count
        job_status.movie_vector_count = movie_vector_count


def _set_job_progress(
    stage: str,
    message: str,
    progress_current: int,
    progress_total: int = 100,
    interaction_count: int | None = None,
    user_vector_count: int | None = None,
    movie_vector_count: int | None = None,
) -> None:
    progress_total = max(progress_total, 1)
    progress_current = min(max(progress_current, 0), progress_total)
    with job_lock:
        job_status.stage = stage
        job_status.message = message
        job_status.progress_current = progress_current
        job_status.progress_total = progress_total
        job_status.progress_percent = round((progress_current / progress_total) * 100, 2)
        if interaction_count is not None:
            job_status.interaction_count = interaction_count
        if user_vector_count is not None:
            job_status.user_vector_count = user_vector_count
        if movie_vector_count is not None:
            job_status.movie_vector_count = movie_vector_count


def _train_and_store_vectors() -> None:
    try:
        os.environ.setdefault("SURPRISE_DATA_FOLDER", str(SURPRISE_DATA_FOLDER))
        import pandas as pd
        from surprise import Dataset, Reader, SVD

        with SessionLocal() as db:
            _set_job_progress("loading_interactions", "Loading interactions from database", 5)
            rows = db.execute(
                text(
                    """
                    SELECT user_id, movie_id, preference_score
                    FROM interactions
                    WHERE preference_score IS NOT NULL
                    """
                )
            ).all()

            if not rows:
                _set_job_done("failed", "No interactions found for training")
                return
            interaction_count = len(rows)
            _set_job_progress(
                "loading_interactions",
                f"Loaded {interaction_count:,} interactions",
                15,
                interaction_count=interaction_count,
            )

            frame = pd.DataFrame(
                [
                    (
                        int(row._mapping["user_id"]),
                        int(row._mapping["movie_id"]),
                        float(row._mapping["preference_score"]),
                    )
                    for row in rows
                ],
                columns=["user_id", "movie_id", "preference_score"],
            )
            _set_job_progress(
                "building_trainset",
                "Building Surprise trainset",
                25,
                interaction_count=interaction_count,
            )
            reader = Reader(rating_scale=(1, 10))
            dataset = Dataset.load_from_df(frame[["user_id", "movie_id", "preference_score"]], reader)
            trainset = dataset.build_full_trainset()

            _set_job_progress(
                "matrix_factorization",
                f"Training SVD for {SVD_EPOCHS} epochs; epoch progress is printed in the server logs",
                30,
                interaction_count=interaction_count,
            )
            algorithm = SVD(
                n_factors=VECTOR_DIMENSIONS,
                n_epochs=SVD_EPOCHS,
                random_state=42,
                verbose=True,
            )
            algorithm.fit(trainset)
            _set_job_progress(
                "extracting_vectors",
                "Extracting latent vectors from trained model",
                70,
                interaction_count=interaction_count,
            )

            user_values = []
            for inner_user_id in trainset.all_users():
                user_id = int(trainset.to_raw_uid(inner_user_id))
                user_values.append(
                    {
                        "user_id": user_id,
                        "latent_features": [float(value) for value in algorithm.pu[inner_user_id]],
                        "bias": float(algorithm.bu[inner_user_id]),
                    }
                )

            movie_values = []
            for inner_movie_id in trainset.all_items():
                movie_id = int(trainset.to_raw_iid(inner_movie_id))
                movie_values.append(
                    {
                        "movie_id": movie_id,
                        "latent_features": [float(value) for value in algorithm.qi[inner_movie_id]],
                        "bias": float(algorithm.bi[inner_movie_id]),
                    }
                )

            _set_job_progress(
                "saving_user_vectors",
                f"Saving {len(user_values):,} user vectors",
                70,
                interaction_count=interaction_count,
                user_vector_count=0,
                movie_vector_count=0,
            )
            _upsert_user_vectors(db, user_values)
            _set_job_progress(
                "saving_movie_vectors",
                f"Saving {len(movie_values):,} movie vectors",
                90,
                interaction_count=interaction_count,
                user_vector_count=len(user_values),
                movie_vector_count=0,
            )
            _upsert_movie_vectors(db, movie_values)
            _set_job_done(
                "succeeded",
                "Training completed",
                interaction_count=interaction_count,
                user_vector_count=len(user_values),
                movie_vector_count=len(movie_values),
            )
    except Exception as exc:
        _set_job_done("failed", f"{type(exc).__name__}: {exc}")


def _chunk(values: list[dict[str, Any]], size: int):
    for start in range(0, len(values), size):
        yield values[start : start + size]


def _upsert_user_vectors(db, values: list[dict[str, Any]]) -> None:
    total = len(values)
    saved = 0
    for batch in _chunk(values, TRAINING_BATCH_SIZE):
        statement = insert(UserVector).values(batch)
        statement = statement.on_conflict_do_update(
            index_elements=[UserVector.user_id],
            set_={
                "latent_features": statement.excluded.latent_features,
                "bias": statement.excluded.bias,
                "updated_at": text("now()"),
            },
        )
        db.execute(statement)
        db.commit()
        saved += len(batch)
        progress = 70 + round((saved / total) * 20) if total else 90
        _set_job_progress(
            "saving_user_vectors",
            f"Saved {saved:,}/{total:,} user vectors",
            progress,
            user_vector_count=saved,
        )


def _upsert_movie_vectors(db, values: list[dict[str, Any]]) -> None:
    total = len(values)
    saved = 0
    for batch in _chunk(values, TRAINING_BATCH_SIZE):
        statement = insert(MovieVector).values(batch)
        statement = statement.on_conflict_do_update(
            index_elements=[MovieVector.movie_id],
            set_={
                "latent_features": statement.excluded.latent_features,
                "bias": statement.excluded.bias,
                "updated_at": text("now()"),
            },
        )
        db.execute(statement)
        db.commit()
        saved += len(batch)
        progress = 90 + round((saved / total) * 10) if total else 100
        _set_job_progress(
            "saving_movie_vectors",
            f"Saved {saved:,}/{total:,} movie vectors",
            progress,
            movie_vector_count=saved,
        )


def get_user_recommendations(user_id: int, limit: int) -> list[dict[str, Any]]:
    with SessionLocal() as db:
        interaction_count = db.execute(
            text(
                """
                SELECT count(*)
                FROM interactions
                WHERE user_id = :user_id
                """
            ),
            {"user_id": user_id},
        ).scalar_one()
        if interaction_count < MIN_PERSONALIZED_INTERACTIONS:
            return _get_popular_recommendations(db, user_id, limit)

        has_vector = db.execute(
            text(
                """
                SELECT 1
                FROM user_vectors
                WHERE user_id = :user_id AND latent_features IS NOT NULL
                """
            ),
            {"user_id": user_id},
        ).first()
        if has_vector is None:
            return _get_popular_recommendations(db, user_id, limit)

        rows = db.execute(
            text(
                """
                WITH global_score AS (
                    SELECT avg(preference_score) AS mean_score
                    FROM interactions
                )
                SELECT
                    m.id, m.imdb_id, m.movie_title, m.year, m.rated, m.released,
                    m.duration, m.plot, m.poster_url, m.box_office, m.imdb_score,
                    m.rotten_tomatoes, m.metacritic, m.created_at, m.updated_at,
                    LEAST(
                        10,
                        GREATEST(
                            1,
                            global_score.mean_score
                            + uv.bias
                            + mv.bias
                            - (mv.latent_features <#> uv.latent_features)
                        )
                    ) AS score
                FROM user_vectors uv
                JOIN movie_vectors mv ON mv.latent_features IS NOT NULL
                JOIN movies m ON m.id = mv.movie_id
                CROSS JOIN global_score
                WHERE uv.user_id = :user_id
                  AND uv.latent_features IS NOT NULL
                  AND NOT EXISTS (
                      SELECT 1 FROM interactions i
                      WHERE i.user_id = :user_id AND i.movie_id = mv.movie_id
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM user_movie_status ums
                      WHERE ums.user_id = :user_id AND ums.movie_id = mv.movie_id
                  )
                ORDER BY score DESC, m.id
                LIMIT :limit
                """
            ),
            {"user_id": user_id, "limit": limit},
        ).mappings().all()

    return [_row_to_scored_recommendation(row) for row in rows]


def _get_popular_recommendations(db, user_id: int, limit: int) -> list[dict[str, Any]]:
    rows = db.execute(
        text(
            """
            WITH global_score AS (
                SELECT avg(preference_score) AS mean_score
                FROM interactions
            ),
            movie_scores AS (
                SELECT
                    movie_id,
                    count(*) AS rating_count,
                    avg(preference_score) AS avg_score
                FROM interactions
                GROUP BY movie_id
            )
            SELECT
                m.id, m.imdb_id, m.movie_title, m.year, m.rated, m.released,
                m.duration, m.plot, m.poster_url, m.box_office, m.imdb_score,
                m.rotten_tomatoes, m.metacritic, m.created_at, m.updated_at,
                LEAST(
                    10,
                    GREATEST(
                        1,
                        (
                            movie_scores.avg_score * movie_scores.rating_count
                            + global_score.mean_score * :prior_weight
                        ) / (movie_scores.rating_count + :prior_weight)
                    )
                ) AS score
            FROM movie_scores
            JOIN movies m ON m.id = movie_scores.movie_id
            CROSS JOIN global_score
            WHERE NOT EXISTS (
                SELECT 1 FROM interactions i
                WHERE i.user_id = :user_id AND i.movie_id = movie_scores.movie_id
            )
              AND NOT EXISTS (
                SELECT 1 FROM user_movie_status ums
                WHERE ums.user_id = :user_id AND ums.movie_id = movie_scores.movie_id
            )
            ORDER BY score DESC, movie_scores.rating_count DESC, m.id
            LIMIT :limit
            """
        ),
        {"user_id": user_id, "limit": limit, "prior_weight": POPULARITY_PRIOR_WEIGHT},
    ).mappings().all()
    return [_row_to_scored_recommendation(row) for row in rows]


def get_similar_movies(movie_id: int, limit: int) -> list[dict[str, Any]] | None:
    with SessionLocal() as db:
        has_movie = db.execute(
            text(
                """
                SELECT 1
                FROM movies
                WHERE id = :movie_id
                """
            ),
            {"movie_id": movie_id},
        ).first()
        if has_movie is None:
            return None

        rows = db.execute(
            text(
                """
                WITH source_movie AS (
                    SELECT id, year
                    FROM movies
                    WHERE id = :movie_id
                ),
                source_counts AS (
                    SELECT
                        (SELECT count(*) FROM movie_genres WHERE movie_id = :movie_id) AS genre_count,
                        (SELECT count(*) FROM movie_actors WHERE movie_id = :movie_id) AS actor_count,
                        (SELECT count(*) FROM movie_writers WHERE movie_id = :movie_id) AS writer_count,
                        (SELECT count(*) FROM movie_directors WHERE movie_id = :movie_id) AS director_count,
                        (SELECT count(*) FROM movie_languages WHERE movie_id = :movie_id) AS language_count,
                        (SELECT count(*) FROM movie_countries WHERE movie_id = :movie_id) AS country_count
                )
                SELECT
                    m.id, m.imdb_id, m.movie_title, m.year, m.rated, m.released,
                    m.duration, m.plot, m.poster_url, m.box_office, m.imdb_score,
                    m.rotten_tomatoes, m.metacritic, m.created_at, m.updated_at,
                    (
                        0.30 * COALESCE((
                            SELECT count(*)::float / NULLIF(source_counts.genre_count, 0)
                            FROM movie_genres source_genre
                            JOIN movie_genres candidate_genre
                              ON candidate_genre.genre_id = source_genre.genre_id
                            WHERE source_genre.movie_id = :movie_id
                              AND candidate_genre.movie_id = m.id
                        ), 0)
                        + 0.20 * COALESCE((
                            SELECT count(*)::float / NULLIF(source_counts.director_count, 0)
                            FROM movie_directors source_director
                            JOIN movie_directors candidate_director
                              ON candidate_director.director_id = source_director.director_id
                            WHERE source_director.movie_id = :movie_id
                              AND candidate_director.movie_id = m.id
                        ), 0)
                        + 0.20 * LEAST(
                            COALESCE((
                                SELECT count(*)::float
                                FROM movie_actors source_actor
                                JOIN movie_actors candidate_actor
                                  ON candidate_actor.actor_id = source_actor.actor_id
                                WHERE source_actor.movie_id = :movie_id
                                  AND candidate_actor.movie_id = m.id
                            ), 0) / 3.0,
                            1.0
                        )
                        + 0.10 * LEAST(
                            COALESCE((
                                SELECT count(*)::float
                                FROM movie_writers source_writer
                                JOIN movie_writers candidate_writer
                                  ON candidate_writer.writer_id = source_writer.writer_id
                                WHERE source_writer.movie_id = :movie_id
                                  AND candidate_writer.movie_id = m.id
                            ), 0) / 2.0,
                            1.0
                        )
                        + 0.05 * COALESCE((
                            SELECT count(*)::float / NULLIF(source_counts.language_count, 0)
                            FROM movie_languages source_language
                            JOIN movie_languages candidate_language
                              ON candidate_language.language_id = source_language.language_id
                            WHERE source_language.movie_id = :movie_id
                              AND candidate_language.movie_id = m.id
                        ), 0)
                        + 0.05 * COALESCE((
                            SELECT count(*)::float / NULLIF(source_counts.country_count, 0)
                            FROM movie_countries source_country
                            JOIN movie_countries candidate_country
                              ON candidate_country.country_id = source_country.country_id
                            WHERE source_country.movie_id = :movie_id
                              AND candidate_country.movie_id = m.id
                        ), 0)
                        + 0.10 * CASE
                            WHEN source_movie.year IS NULL OR m.year IS NULL THEN 0
                            ELSE GREATEST(0, 1 - (ABS(m.year - source_movie.year)::float / 30.0))
                        END
                    ) AS similarity
                FROM movies m
                CROSS JOIN source_movie
                CROSS JOIN source_counts
                WHERE m.id != :movie_id
                ORDER BY similarity DESC, m.imdb_score DESC NULLS LAST, m.id
                LIMIT :limit
                """
            ),
            {"movie_id": movie_id, "limit": limit},
        ).mappings().all()

    return [_row_to_similarity_recommendation(row) for row in rows]


def _row_to_recommendation(row) -> dict[str, Any]:
    distance = float(row["distance"])
    movie = {key: row[key] for key in row.keys() if key != "distance"}
    return {"movie": movie, "similarity": round(1.0 - distance, 6)}


def _row_to_similarity_recommendation(row) -> dict[str, Any]:
    similarity = float(row["similarity"])
    movie = {key: row[key] for key in row.keys() if key != "similarity"}
    return {"movie": movie, "similarity": round(similarity, 6)}


def _row_to_scored_recommendation(row) -> dict[str, Any]:
    score = float(row["score"])
    movie = {key: row[key] for key in row.keys() if key != "score"}
    return {"movie": movie, "similarity": round(score / 10, 6), "score": round(score, 6)}
