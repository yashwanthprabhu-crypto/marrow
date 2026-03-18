from __future__ import annotations

from celery import Celery


def make_celery(broker_url: str, result_backend: str) -> Celery:
    c = Celery("imdb_tasks", broker=broker_url, backend=result_backend)
    c.conf.task_serializer = "json"
    c.conf.accept_content = ["json"]
    c.conf.result_serializer = "json"
    return c

