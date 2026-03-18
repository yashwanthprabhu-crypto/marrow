from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from ..utils.csv_parser import parse_date, parse_int_list, parse_list, to_float, to_int, to_str
from pymongo import UpdateOne


ASSIGNMENT_COLUMNS = {
    "budget",
    "homepage",
    "original_language",
    "original_title",
    "overview",
    "release_date",
    "revenue",
    "runtime",
    "status",
    "title",
    "vote_average",
    "vote_count",
    "production_company_id",
    "genre_id",
    "languages",
}


def parse_movie_row(row: dict) -> dict | None:
    title = to_str(row.get("title") or row.get("name") or row.get("original_title") or "", "")
    if not title:
        return None

    now = datetime.now(UTC)
    release_date, release_year = parse_date(row.get("release_date"))
    has_assignment = any(k in row for k in ASSIGNMENT_COLUMNS)

    if has_assignment:
        vote_average = to_float(row.get("vote_average"), 0.0)
        genres = parse_int_list(row.get("genre_id") or row.get("genres"))
        prod_ids = parse_int_list(row.get("production_company_id"))
        languages = parse_list(row.get("languages"))

        original_language = to_str(row.get("original_language"), "Unknown")
        original_title = to_str(row.get("original_title"), title)
        homepage = to_str(row.get("homepage"), "")
        overview = to_str(row.get("overview"), "")
        status = to_str(row.get("status"), "")
        ingest_key = _make_ingest_key(
            title=title,
            release_year=release_year,
            original_language=original_language,
            original_title=original_title,
        )

        return {
            "ingest_key": ingest_key,
            "title": title,
            "original_title": original_title,
            "overview": overview,
            "homepage": homepage,
            "release_date": release_date,
            "release_year": release_year,
            "original_language": original_language,
            "languages": languages,
            "rating": vote_average,
            "vote_average": vote_average,
            "vote_count": to_int(row.get("vote_count"), 0),
            "budget": to_int(row.get("budget"), 0),
            "revenue": to_int(row.get("revenue"), 0),
            "runtime": to_int(row.get("runtime"), 0),
            "status": status,
            "genres": genres,
            "genre_id": genres,
            "production_company_id": prod_ids,
            "created_at": now,
            "updated_at": now,
        }

    # legacy fallback
    ingest_key = _make_ingest_key(
        title=title,
        release_year=release_year,
        original_language=to_str(row.get("language"), "Unknown"),
        original_title=title,
    )
    return {
        "ingest_key": ingest_key,
        "title": title,
        "year": to_int(row.get("year"), 0) if row.get("year") else None,
        "language": to_str(row.get("language"), "Unknown"),
        "genre": parse_list(row.get("genre")),
        "homepage": to_str(row.get("homepage"), ""),
        "release_date": release_date,
        "rating": to_float(row.get("rating"), 0.0) if row.get("rating") is not None else None,
        "duration_min": to_int(row.get("duration_min"), 0) if row.get("duration_min") is not None else None,
        "director": to_str(row.get("director"), ""),
        "actors": parse_list(row.get("actors")),
        "created_at": now,
    }


def _make_ingest_key(*, title: str, release_year: int | None, original_language: str, original_title: str) -> str:
    # Deterministic key to support idempotent imports (upsert + unique index).
    raw = f"{title.strip().lower()}|{(release_year or '')}|{original_language.strip().lower()}|{original_title.strip().lower()}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def upsert_movies_from_reader(movies_collection, reader, *, batch_size: int = 1000):
    """
    Layered architecture helper:
    Route -> Service -> CSV Parser -> DB Upsert
    """
    ops = []
    upserts = 0
    skipped = 0

    for row in reader:
        try:
            doc = parse_movie_row(row)
        except Exception:  # noqa: BLE001
            doc = None
        if doc is None:
            skipped += 1
            continue

        ingest_key = doc.get("ingest_key")
        if not ingest_key:
            skipped += 1
            continue

        now = datetime.now(UTC)
        created_at = doc.get("created_at") or now
        doc = {**doc, "updated_at": now}
        doc.pop("created_at", None)

        ops.append(
            UpdateOne(
                {"ingest_key": ingest_key},
                {"$set": doc, "$setOnInsert": {"created_at": created_at, "ingest_key": ingest_key}},
                upsert=True,
            )
        )
        if len(ops) >= batch_size:
            movies_collection.bulk_write(ops, ordered=False)
            upserts += len(ops)
            ops.clear()

    if ops:
        movies_collection.bulk_write(ops, ordered=False)
        upserts += len(ops)

    return {"upserted": upserts, "skipped": skipped}

