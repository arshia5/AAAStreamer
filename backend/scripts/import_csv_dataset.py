import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.database import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    Actor,
    Country,
    Director,
    Genre,
    Interaction,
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
from app.security import hash_password  # noqa: E402
from app.sentiment import calculate_preference_score  # noqa: E402

DEFAULT_CSV_DIR = ROOT_DIR / "csv-dataset"
DEFAULT_PASSWORD = "1234"
NA_VALUES = {"", "N/A", "n/a", "NA", "None", "none", "null", "NULL"}

LOOKUPS = {
    "Genre": (Genre, MovieGenre, "genre_id"),
    "Director": (Director, MovieDirector, "director_id"),
    "Writer": (Writer, MovieWriter, "writer_id"),
    "Actors": (Actor, MovieActor, "actor_id"),
    "Language": (Language, MovieLanguage, "language_id"),
    "Country": (Country, MovieCountry, "country_id"),
}


def clean(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return None if text in NA_VALUES else text


def split_comma_values(value: Any) -> list[str]:
    text = clean(value)
    if text is None:
        return []
    return [part.strip() for part in text.split(",") if clean(part) is not None]


def parse_int(value: Any) -> int | None:
    text = clean(value)
    if text is None:
        return None
    text = re.sub(r"[^0-9-]", "", text)
    if text in {"", "-"}:
        return None
    return int(text)


def parse_float(value: Any) -> float | None:
    text = clean(value)
    if text is None:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_released(value: Any):
    text = clean(value)
    if text is None:
        return None
    for fmt in ("%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


def parse_duration(value: Any) -> int | None:
    return parse_int(value)


def parse_box_office(value: Any) -> int | None:
    return parse_int(value)


def parse_rating_from_ratings(ratings: str | None, source: str, pattern: str) -> int | float | None:
    if ratings is None:
        return None
    match = re.search(pattern, ratings)
    if not match:
        return None
    value = match.group(1)
    return parse_float(value) if source == "imdb" else parse_int(value)


def movie_key(title: str | None, year: Any) -> tuple[str, str] | None:
    cleaned_title = clean(title)
    cleaned_year = clean(year)
    if cleaned_title is None or cleaned_year is None:
        return None
    return cleaned_title.casefold(), cleaned_year


def chunked(values: list[dict[str, Any]], size: int):
    for start in range(0, len(values), size):
        yield values[start : start + size]


def execute_insert_do_nothing(session, model, values: list[dict[str, Any]], batch_size: int) -> int:
    inserted = 0
    for batch in chunked(values, batch_size):
        statement = insert(model).values(batch).on_conflict_do_nothing()
        result = session.execute(statement)
        inserted += result.rowcount or 0
        session.commit()
    return inserted


def load_movie_rows(path: Path) -> tuple[list[dict[str, Any]], dict[str, set[str]], dict[tuple[str, str], str]]:
    movies: list[dict[str, Any]] = []
    lookup_values: dict[str, set[str]] = {key: set() for key in LOOKUPS}
    title_year_to_imdb: dict[tuple[str, str], str] = {}

    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            imdb_id = clean(row.get("imdbID"))
            title = clean(row.get("movie_title"))
            if imdb_id is None or title is None:
                continue

            ratings = clean(row.get("Ratings"))
            imdb_score = parse_float(row.get("imdbRating"))
            rotten_tomatoes = parse_rating_from_ratings(ratings, "rotten", r"Rotten Tomatoes:\s*([0-9]+)%")
            metacritic = parse_int(row.get("Metascore"))
            if imdb_score is None:
                imdb_score = parse_rating_from_ratings(ratings, "imdb", r"Internet Movie Database:\s*([0-9.]+)/10")
            if metacritic is None:
                metacritic = parse_rating_from_ratings(ratings, "metacritic", r"Metacritic:\s*([0-9]+)/100")

            movies.append(
                {
                    "imdb_id": imdb_id,
                    "movie_title": title,
                    "year": parse_int(row.get("Year")),
                    "rated": clean(row.get("Rated")),
                    "released": parse_released(row.get("Released")),
                    "duration": parse_duration(row.get("Duration(minute)")),
                    "plot": clean(row.get("Plot")),
                    "poster_url": clean(row.get("Poster")),
                    "box_office": parse_box_office(row.get("BoxOffice")),
                    "imdb_score": imdb_score,
                    "rotten_tomatoes": rotten_tomatoes,
                    "metacritic": metacritic,
                }
            )

            key = movie_key(title, row.get("Year"))
            if key is not None:
                title_year_to_imdb[key] = imdb_id

            for csv_column in LOOKUPS:
                lookup_values[csv_column].update(split_comma_values(row.get(csv_column)))

    return movies, lookup_values, title_year_to_imdb


def import_movies(session, movies: list[dict[str, Any]], batch_size: int, dry_run: bool) -> dict[str, int]:
    print(f"[movies] parsed {len(movies):,} rows", flush=True)
    if dry_run:
        return {movie["imdb_id"]: index + 1 for index, movie in enumerate(movies)}

    updated_or_inserted = 0
    for batch in chunked(movies, batch_size):
        statement = insert(Movie).values(batch)
        excluded = statement.excluded
        statement = statement.on_conflict_do_update(
            index_elements=[Movie.imdb_id],
            set_={
                "movie_title": excluded.movie_title,
                "year": excluded.year,
                "rated": excluded.rated,
                "released": excluded.released,
                "duration": excluded.duration,
                "plot": excluded.plot,
                "poster_url": excluded.poster_url,
                "box_office": excluded.box_office,
                "imdb_score": excluded.imdb_score,
                "rotten_tomatoes": excluded.rotten_tomatoes,
                "metacritic": excluded.metacritic,
            },
        )
        result = session.execute(statement)
        updated_or_inserted += result.rowcount or 0
        session.commit()
    print(f"[movies] upserted {updated_or_inserted:,} rows", flush=True)

    rows = session.execute(select(Movie.id, Movie.imdb_id)).all()
    return {imdb_id: movie_id for movie_id, imdb_id in rows}


def import_lookup_tables(session, lookup_values: dict[str, set[str]], batch_size: int, dry_run: bool):
    lookup_maps = {}
    for csv_column, (model, _, _) in LOOKUPS.items():
        names = sorted(lookup_values[csv_column])
        print(f"[{model.__tablename__}] parsed {len(names):,} unique values", flush=True)
        if dry_run:
            lookup_maps[csv_column] = {name: index + 1 for index, name in enumerate(names)}
            continue

        values = [{"name": name} for name in names]
        inserted = execute_insert_do_nothing(session, model, values, batch_size) if values else 0
        print(f"[{model.__tablename__}] inserted {inserted:,} new values", flush=True)

        rows = session.execute(select(model.id, model.name)).all()
        lookup_maps[csv_column] = {name: item_id for item_id, name in rows}
    return lookup_maps


def import_movie_links(
    session,
    movies_path: Path,
    movie_id_by_imdb: dict[str, int],
    lookup_maps,
    batch_size: int,
    dry_run: bool,
) -> None:
    if dry_run:
        print("[movie links] dry run skipped database writes", flush=True)
        return

    link_values: dict[str, list[dict[str, int]]] = {key: [] for key in LOOKUPS}
    with movies_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            imdb_id = clean(row.get("imdbID"))
            movie_id = movie_id_by_imdb.get(imdb_id or "")
            if movie_id is None:
                continue
            for csv_column, (_, _, fk_field) in LOOKUPS.items():
                for name in split_comma_values(row.get(csv_column)):
                    target_id = lookup_maps[csv_column].get(name)
                    if target_id is not None:
                        link_values[csv_column].append({"movie_id": movie_id, fk_field: target_id})

    for csv_column, (_, link_model, _) in LOOKUPS.items():
        inserted = execute_insert_do_nothing(session, link_model, link_values[csv_column], batch_size)
        print(f"[{link_model.__tablename__}] inserted {inserted:,} new links", flush=True)


def collect_users(reviews_path: Path, progress_every: int, limit_reviews: int | None) -> set[str]:
    users: set[str] = set()
    scanned = 0
    with reviews_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            scanned += 1
            username = clean(row.get("username"))
            if username is not None:
                users.add(username)
            if scanned % progress_every == 0:
                print(f"[users] scanned {scanned:,} reviews, found {len(users):,} users", flush=True)
            if limit_reviews is not None and scanned >= limit_reviews:
                break
    print(f"[users] scanned {scanned:,} reviews, found {len(users):,} users", flush=True)
    return users


def import_users(session, users: set[str], batch_size: int, dry_run: bool) -> dict[str, int]:
    print(f"[users] parsed {len(users):,} unique usernames", flush=True)
    sorted_users = sorted(users)
    if dry_run:
        return {username: index + 1 for index, username in enumerate(sorted_users)}

    shared_password_hash = hash_password(DEFAULT_PASSWORD)
    user_values = [
        {
            "username": username,
            "email": f"{username}@test.com",
            "password_hash": shared_password_hash,
            "is_active": True,
            "is_admin": False,
        }
        for username in sorted_users
    ]

    changed = 0
    for batch in chunked(user_values, batch_size):
        statement = insert(User).values(batch)
        statement = statement.on_conflict_do_update(
            index_elements=[User.username],
            set_={
                "email": statement.excluded.email,
                "password_hash": statement.excluded.password_hash,
                "is_active": True,
            },
        )
        result = session.execute(statement)
        changed += result.rowcount or 0
        session.commit()
        print(f"[users] upserted {min(changed, len(user_values)):,}/{len(user_values):,}", flush=True)

    user_id_by_username = {}
    for batch_usernames in chunked(sorted_users, batch_size):
        rows = session.execute(select(User.id, User.username).where(User.username.in_(batch_usernames))).all()
        user_id_by_username.update({username: user_id for user_id, username in rows})
    return user_id_by_username


def build_movie_title_map(session) -> dict[tuple[str, str], int]:
    rows = session.execute(select(Movie.id, Movie.movie_title, Movie.year)).all()
    mapping = {}
    for movie_id, title, year in rows:
        key = movie_key(title, year)
        if key is not None:
            mapping[key] = movie_id
    return mapping


def flush_interactions(session, values: list[dict[str, Any]], dry_run: bool) -> int:
    if dry_run or not values:
        return 0
    statement = insert(Interaction).values(values).on_conflict_do_nothing(
        index_elements=[Interaction.user_id, Interaction.movie_id]
    )
    result = session.execute(statement)
    session.commit()
    return result.rowcount or 0


def import_interactions(
    session,
    reviews_path: Path,
    user_id_by_username: dict[str, int],
    movie_id_by_title_year: dict[tuple[str, str], int],
    batch_size: int,
    progress_every: int,
    dry_run: bool,
    limit_reviews: int | None,
) -> None:
    scanned = 0
    submitted = 0
    inserted = 0
    skipped_missing_user = 0
    skipped_missing_movie = 0
    skipped_invalid = 0
    skipped_duplicate_batch = 0
    batch: list[dict[str, Any]] = []
    batch_keys: set[tuple[int, int]] = set()

    with reviews_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            scanned += 1

            username = clean(row.get("username"))
            user_id = user_id_by_username.get(username or "")
            if user_id is None:
                skipped_missing_user += 1
                continue

            key = movie_key(row.get("movie_title"), row.get("year"))
            movie_id = movie_id_by_title_year.get(key) if key is not None else None
            if movie_id is None:
                skipped_missing_movie += 1
                continue

            rating = parse_float(row.get("rating"))
            sentiment = parse_float(row.get("review_sentiment"))
            if rating is None or sentiment is None:
                skipped_invalid += 1
                continue

            interaction_key = (user_id, movie_id)
            if interaction_key in batch_keys:
                skipped_duplicate_batch += 1
                continue
            batch_keys.add(interaction_key)

            batch.append(
                {
                    "user_id": user_id,
                    "movie_id": movie_id,
                    "rating": rating,
                    "review_title": clean(row.get("title")) or "",
                    "review_body": clean(row.get("review")) or "",
                    "sentiment": round(sentiment, 2),
                    "preference_score": calculate_preference_score(rating, sentiment),
                }
            )

            if len(batch) >= batch_size:
                submitted += len(batch)
                inserted += flush_interactions(session, batch, dry_run)
                batch.clear()
                batch_keys.clear()

            if scanned % progress_every == 0:
                print(
                    "[interactions] "
                    f"scanned={scanned:,} submitted={submitted + len(batch):,} "
                    f"inserted={inserted:,} skipped_missing_movie={skipped_missing_movie:,} "
                    f"skipped_invalid={skipped_invalid:,}",
                    flush=True,
                )

            if limit_reviews is not None and scanned >= limit_reviews:
                break

    if batch:
        submitted += len(batch)
        inserted += flush_interactions(session, batch, dry_run)

    conflict_or_existing = submitted - inserted if not dry_run else 0
    print(
        "[interactions] done "
        f"scanned={scanned:,} submitted={submitted:,} inserted={inserted:,} "
        f"existing_or_duplicate={conflict_or_existing:,} "
        f"skipped_missing_user={skipped_missing_user:,} "
        f"skipped_missing_movie={skipped_missing_movie:,} "
        f"skipped_invalid={skipped_invalid:,} "
        f"skipped_duplicate_batch={skipped_duplicate_batch:,}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import movie and review CSV data into the API database.")
    parser.add_argument("--csv-dir", type=Path, default=DEFAULT_CSV_DIR)
    parser.add_argument("--batch-size", type=int, default=5_000)
    parser.add_argument("--progress-every", type=int, default=25_000)
    parser.add_argument("--limit-reviews", type=int, default=None, help="Only process this many reviews; useful for tests.")
    parser.add_argument("--dry-run", action="store_true", help="Parse files and print progress without writing to the DB.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    movies_path = args.csv_dir / "movies.csv"
    reviews_path = args.csv_dir / "reviews_fixed.csv"
    if not movies_path.exists():
        raise SystemExit(f"Missing movies CSV: {movies_path}")
    if not reviews_path.exists():
        raise SystemExit(f"Missing reviews CSV: {reviews_path}")

    print(f"[start] csv_dir={args.csv_dir}", flush=True)
    print(f"[start] dry_run={args.dry_run} batch_size={args.batch_size}", flush=True)

    movies, lookup_values, title_year_to_imdb = load_movie_rows(movies_path)
    print(f"[movies] title/year keys available: {len(title_year_to_imdb):,}", flush=True)

    with SessionLocal() as session:
        movie_id_by_imdb = import_movies(session, movies, args.batch_size, args.dry_run)
        lookup_maps = import_lookup_tables(session, lookup_values, args.batch_size, args.dry_run)
        import_movie_links(session, movies_path, movie_id_by_imdb, lookup_maps, args.batch_size, args.dry_run)

        users = collect_users(reviews_path, args.progress_every, args.limit_reviews)
        user_id_by_username = import_users(session, users, args.batch_size, args.dry_run)
        movie_id_by_title_year = (
            {
                key: movie_id_by_imdb[imdb_id]
                for key, imdb_id in title_year_to_imdb.items()
                if imdb_id in movie_id_by_imdb
            }
            if args.dry_run
            else build_movie_title_map(session)
        )

        import_interactions(
            session=session,
            reviews_path=reviews_path,
            user_id_by_username=user_id_by_username,
            movie_id_by_title_year=movie_id_by_title_year,
            batch_size=args.batch_size,
            progress_every=args.progress_every,
            dry_run=args.dry_run,
            limit_reviews=args.limit_reviews,
        )

    print("[done] import finished", flush=True)


if __name__ == "__main__":
    main()
