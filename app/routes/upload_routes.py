from __future__ import annotations

import csv
import io
import tempfile
import logging

from flask import Blueprint, current_app, request

from ..extensions.db import get_movies_collection
from ..tasks.csv_tasks import celery_app, ingest_csv_task
from ..utils.response import err, ok
from ..services.csv_service import upsert_movies_from_reader


upload_bp = Blueprint("upload", __name__)
log = logging.getLogger(__name__)


@upload_bp.post("/upload-csv")
def upload_csv():
    if "file" not in request.files:
        return err("No file part; send file field as multipart/form-data", 400)
    file = request.files["file"]
    if file.filename == "":
        return err("Empty filename", 400)

    filename = (file.filename or "").lower()
    if not filename.endswith(".csv"):
        return err("Only .csv files are supported", 400)

    use_background = request.args.get("background", "false").lower() == "true"
    if use_background:
        tmp = tempfile.NamedTemporaryFile(prefix="csv_upload_", suffix=".csv", delete=False)
        file.save(tmp.name)
        tmp.close()
        log.info("CSV upload queued", extra={"csv_filename": file.filename})
        task = ingest_csv_task.delay(tmp.name)
        return ok({"status": "queued", "task_id": task.id}, 202)

    try:
        stream = io.TextIOWrapper(file.stream, encoding="utf-8", errors="replace")
        reader = csv.DictReader(stream)
    except Exception as exc: 
        return err("Unable to parse CSV", 400, detail=str(exc))

    movies = get_movies_collection(current_app)
    settings = current_app.config["SETTINGS"]
    log.info("CSV upload started", extra={"csv_filename": file.filename, "batch_size": settings.batch_size})
    result = upsert_movies_from_reader(movies, reader, batch_size=settings.batch_size)
    log.info("CSV upload completed", extra={"csv_filename": file.filename, **result})
    return ok({"status": "completed", "inserted": result["upserted"], "skipped": result["skipped"]}, 200)


@upload_bp.get("/task-status/<task_id>")
def task_status(task_id: str):
    res = celery_app.AsyncResult(task_id)
    data = {"task_id": task_id, "status": res.status, "result": res.result if res.successful() else None}
    return ok(data, 200)

