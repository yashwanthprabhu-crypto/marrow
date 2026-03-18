from __future__ import annotations

import os
import logging

from celery import Celery
from dotenv import load_dotenv
from pymongo import MongoClient

from ..services.csv_service import upsert_movies_from_reader

load_dotenv()
log = logging.getLogger(__name__)


def _make_celery() -> Celery:
    broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    result_backend = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
    c = Celery("imdb_tasks", broker=broker_url, backend=result_backend)
    c.conf.task_serializer = "json"
    c.conf.accept_content = ["json"]
    c.conf.result_serializer = "json"
    return c


celery_app = _make_celery()


@celery_app.task(name="imdb.ingest_csv")
def ingest_csv_task(csv_path: str, batch_size: int = 1000):
    mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    mongodb_db = os.getenv("MONGODB_DB", "imdbdb")
    client = MongoClient(mongodb_uri)
    db = client[mongodb_db]
    movies = db["movies"]

    inserted = 0
    skipped = 0
    try:
        import csv as _csv

        with open(csv_path, "r", encoding="utf-8", errors="replace") as f:
            reader = _csv.DictReader(f)
            log.info("Celery CSV ingest started", extra={"csv_path": csv_path, "batch_size": batch_size})
            result = upsert_movies_from_reader(movies, reader, batch_size=batch_size)
            inserted = result["upserted"]
            skipped = result["skipped"]
            log.info("Celery CSV ingest completed", extra={"csv_path": csv_path, **result})
    finally:
        try:
            client.close()
        except Exception:
            pass
        try:
            os.remove(csv_path)
        except Exception:
            pass

    return {"inserted": inserted, "skipped": skipped}

