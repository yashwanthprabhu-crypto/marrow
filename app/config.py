from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str
    mongodb_db: str
    port: int
    celery_broker_url: str
    celery_result_backend: str
    max_upload_mb: int
    batch_size: int

    @staticmethod
    def from_env() -> "Settings":
        return Settings(
            mongodb_uri=os.getenv("MONGODB_URI", "mongodb://localhost:27017"),
            mongodb_db=os.getenv("MONGODB_DB", "imdbdb"),
            port=int(os.getenv("PORT", "8000")),
            celery_broker_url=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
            celery_result_backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
            max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "2048")),
            batch_size=int(os.getenv("BATCH_SIZE", "1000")),
        )

