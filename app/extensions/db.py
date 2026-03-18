from __future__ import annotations

from typing import Any

from flask import Flask
from pymongo import ASCENDING, DESCENDING, MongoClient

from ..config import Settings


def init_db(app: Flask, settings: Settings) -> None:
    client = MongoClient(settings.mongodb_uri)
    db = client[settings.mongodb_db]
    movies = db["movies"]

    app.extensions["mongo_client"] = client
    app.extensions["mongo_db"] = db
    app.extensions["movies_collection"] = movies

    ensure_indexes(movies)


def get_movies_collection(app: Flask):
    return app.extensions["movies_collection"]


def ensure_indexes(movies: Any) -> None:
    # Idempotent imports: prevent duplicates across re-uploads.
    movies.create_index([("ingest_key", ASCENDING)], name="uq_ingest_key", unique=True)

    movies.create_index([("title", ASCENDING)], name="idx_title")
    movies.create_index([("release_date", DESCENDING)], name="idx_release_date")
    movies.create_index([("release_year", ASCENDING)], name="idx_release_year")
    movies.create_index([("original_language", ASCENDING)], name="idx_original_language")
    movies.create_index([("rating", DESCENDING)], name="idx_rating")
    movies.create_index([("vote_count", DESCENDING)], name="idx_vote_count")

    # Optional: free-text search (use /api/movies?title=... or overview=... for regex, but this is more scalable).
    movies.create_index([("title", "text"), ("overview", "text")], name="idx_text_search")

    movies.create_index([("homepage", ASCENDING)], name="idx_homepage")
    movies.create_index([("budget", DESCENDING)], name="idx_budget")
    movies.create_index([("revenue", DESCENDING)], name="idx_revenue")
    movies.create_index([("runtime", DESCENDING)], name="idx_runtime")
    movies.create_index([("status", ASCENDING)], name="idx_status")

    # Backwards-compat indexes
    movies.create_index([("year", ASCENDING)], name="idx_year")
    movies.create_index([("language", ASCENDING)], name="idx_language")

