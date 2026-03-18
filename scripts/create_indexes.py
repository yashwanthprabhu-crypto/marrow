import os

from dotenv import load_dotenv
from pymongo import MongoClient

from app.config import Settings
from app.extensions.db import ensure_indexes

load_dotenv()


def main() -> None:
    s = Settings.from_env()
    client = MongoClient(s.mongodb_uri)
    try:
        db = client[s.mongodb_db]
        movies = db["movies"]
        ensure_indexes(movies)
        print("Indexes ensured on", f"{s.mongodb_db}.movies")
    finally:
        try:
            client.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()

