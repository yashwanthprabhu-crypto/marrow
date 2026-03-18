# Content Upload and Review System (IMDb-like) 🎬

This project is a backend inspired by IMDb: it lets a content team upload **movie/show metadata from a CSV**, stores it in **MongoDB**, and provides APIs to **browse** the dataset with pagination, filtering, and sorting.

The core idea is practical: make imports fast and safe (even for large files), and make reads predictable and efficient.

---

## 1) Project Overview


- Upload a CSV containing movie/show metadata.
- The backend parses each row and stores a normalized document in MongoDB.
- You can query the stored catalog through REST APIs:
  - fetch a page of results
  - filter by metadata (ex: year, language)
  - sort by key fields (ex: release date, rating)

This is useful in real workflows where content updates arrive as bulk CSV exports.

---

## 2) Features

- **Upload CSV** (`POST /api/upload-csv`)
  - Streams and parses CSV rows (no full in-memory load) 
  - Supports large uploads (up to ~1GB, depending on environment/proxy limits) 
  - Validates/cleans rows and handles nulls safely 
  - Uses batched MongoDB writes for throughput 
  - Idempotent imports via deterministic `ingest_key` + **upsert**
  - Optional background ingestion: `?background=true` 

- **Browse movies** (`GET /api/movies`)
  - Pagination (`page`, `limit`) 
  - Filtering (year, language, arrays, ranges, and “contains” filters) 
  - Sorting (`release_date`, `rating`, `vote_count`, `release_year`, etc.) 

- **Health & API docs**
  - `GET /api/health`
  - `GET /api/openapi.json`

---

## 3) Tech Stack

- **Python + Flask**: lightweight REST API framework with clean structure.
- **MongoDB**: flexible document storage + index-driven querying.


---

## 4) System Design (Simple Explanation)


1. **CSV → parse & normalize**
   - Each CSV row is converted into a MongoDB-ready document.
   - `release_date` is stored as a real Mongo date type.
   - Numeric fields become `int`/`float`.
   - List fields become arrays.

2. **MongoDB upsert (fast + safe)**
   - Each row gets a deterministic `ingest_key`.
   - Writes happen in batches using bulk upsert operations.

3. **API query**
   - `GET /api/movies` builds a Mongo aggregation pipeline with filters + sorting.
   - Responses normalize output (`_id` → `id`, ISO dates).

---

## 5) Database Design

### Document shape (aligned with CSV columns)

Each stored document includes the normalized fields used by the APIs:

- `title`, `original_title`, `overview`, `homepage`
- `release_date` (Date), `release_year` (int)
- `original_language`, `languages` (array)
- `rating`/`vote_average` (float), `vote_count` (int)
- `budget`, `revenue`, `runtime` (numeric)
- `status`
- `genres`/`genre_id` (int array), `production_company_id` (int array)
- `created_at`, `updated_at`
- `ingest_key` (string deterministic)

### Indexing (bonus marks)

Indexes are created on startup (and can also be created via `scripts/create_indexes.py`):

- **Unique**: `ingest_key` (prevents duplicates across re-uploads)
- Filter/sort: `release_year`, `original_language`, `release_date`, `rating`, `vote_count`
- Range/auxiliary: `budget`, `revenue`, `runtime`, `status`, `homepage`
- Optional **text** index on `title` + `overview` (for scalable search)

Indexes keep query time stable as the dataset grows.

---

## 6) API Endpoints

### Health
`GET /api/health`

Example:
```json
{ "status": "ok", "db": "imdbdb" }
```

### Upload CSV
`POST /api/upload-csv`

Request:
- `multipart/form-data` with a `file` field
- optional query: `background=true`

Synchronous:
```bash
curl -X POST -F "file=@sample_movies.csv" http://127.0.0.1:8000/api/upload-csv
```

Background:
```bash
curl -X POST -F "file=@sample_movies.csv" "http://127.0.0.1:8000/api/upload-csv?background=true"
```

### Get Movies
`GET /api/movies`

Common query params:
- `page`, `limit`
- `year` → `release_year`
- `language` → `original_language`
- `sort_by` + `order`
- advanced filters (ex: `homepage`, `rating_min`, `languages`, `genre_id`, etc.)

Example:
```bash
curl "http://127.0.0.1:8000/api/movies?page=1&limit=10&year=2022&language=en&sort_by=rating&order=desc"
```

### Background task status
`GET /api/task-status/<task_id>`

---

## 7) Setup Instructions (Step-by-step)

### 1. Clone repo + create venv
```bash
git clone <your-repo-url>
cd marrow

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Setup MongoDB

Local (macOS):
```bash
brew tap mongodb/brew
brew install mongodb-community@7.0
brew services start mongodb-community@7.0
```

MongoDB Compass:
- `mongodb://localhost:27017`
- DB: `imdbdb`
- Collection: `movies`

Optional: Atlas → set `MONGODB_URI` in `.env`.

### 3. Configure `.env`
At minimum:
```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=imdbdb
PORT=8000
BATCH_SIZE=1000
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### 4. Run the server
```bash
python run.py
```

UI:
- `http://127.0.0.1:8000/`

Health:
- `http://127.0.0.1:8000/api/health`

---

## 8) How to Test

### API testing with curl
Upload:
```bash
curl -X POST -F "file=@sample_movies.csv" http://127.0.0.1:8000/api/upload-csv
```

Query:
```bash
curl "http://127.0.0.1:8000/api/movies?page=1&limit=10&sort_by=release_date&order=desc"
```

### Run integration tests

Tests use an in-memory Mongo replacement, so they don’t require a running MongoDB instance.

```bash
source .venv/bin/activate
python -m unittest discover -s tests -p "test_*.py" -q
```

---

## 9) Performance Considerations

- **Large CSV support**
  - Streaming row parsing + batched bulk upserts.
  - Background ingestion option prevents HTTP timeouts for very large files.

- **Bulk operations**
  - Upserts are executed with bulk write operations for better throughput.

- **Indexing**
  - Query fields used in filtering/sorting are indexed to keep latency predictable.

---

## 10) Challenges & Decisions

- **Why no full CRUD?**
  The project focuses on import + browsing because that matches the content-team workflow (bulk updates and read-heavy browsing).

- **Why idempotent ingestion?**
  Re-uploading should not create duplicates. `ingest_key` + upsert makes behavior stable and predictable.


## 11) Future Improvements 

- Import job tracking endpoints (progress, counts, error rows).
- Authentication/authorization for uploads.
- Use text search more directly for `title/overview` queries.
- UI enhancements (rendering optimizations for large result sets).
- Improve background job resiliency (retries, dead-letter handling).

## 1) Project Overview

Think of this system as an “admin backend” for catalog data:

- A user uploads a CSV containing movie/show details.
- The backend parses each row and stores a normalized document in MongoDB.
- You can query the stored catalog through REST APIs like:
  - fetch a page of results
  - filter by metadata (ex: year, language)
  - sort by key fields (ex: release date, rating)

Real-world relevance: content operations are often CSV-driven (bulk updates, catalog imports, periodic refreshes). The system is designed for that reality.

---

## 2) Features

- **CSV Upload API** (`POST /api/upload-csv`)
  - Supports large uploads (streaming parse + batched writes) 
  - Validation + null-safe parsing 
  - Deduplication via deterministic key + upsert (re-upload won’t create duplicates) 
  - Optional **background ingestion** (`?background=true`) 

- **Movies API** (`GET /api/movies`)
  - Pagination (`page`, `limit`) 
  - Filtering by dataset fields (year, language, arrays, ranges, text-like fields) 
  - Sorting by key fields (`release_date`, `rating`, `vote_count`, etc.) 

- **Health + API docs stub**
  - `GET /api/health`
  - `GET /api/openapi.json`

---

## 3) Tech Stack

- **Python + Flask**: a lightweight REST API framework with a clean structure for small-to-medium services.
- **MongoDB**: flexible document storage for varying movie metadata and efficient querying with indexes.

Why this combination? Flask gives quick, maintainable endpoint implementation, while MongoDB matches the “catalog document” model well and scales reads through indexing.

---

## 4) System Design (Simple Explanation)

High-level flow:

1. **CSV → parse & normalize**
   - Each CSV row is converted into a MongoDB-ready document.
   - `release_date` is stored as a real date type.
   - Numeric fields become `int`/`float` types.
   - List fields become arrays.

2. **Store in MongoDB (fast + safe)**
   - Ingestion happens in batches.
   - A deterministic `ingest_key` enables idempotent imports via upsert.

3. **Query via API**
   - `GET /api/movies` builds a Mongo query pipeline using filters + sorting.
   - Returns paginated results with normalized output (`_id` → `id`).

---

## 5) Database Design

Every stored document follows the same core structure and includes the normalized fields used by the APIs:

- `title`
- `original_title`
- `overview`
- `homepage`
- `release_date` (Date)
- `release_year` (Integer)
- `original_language`
- `languages` (Array)
- `rating` (Float) and `vote_average` (Float)
- `vote_count` (Integer)
- `budget`, `revenue`, `runtime` (numeric)
- `status`
- `genres` + `genre_id` (int array)
- `production_company_id` (int array)
- `created_at`, `updated_at`
- `ingest_key` (string, deterministic)

### Why `ingest_key`?

Imports are often repeated. To prevent duplicates, each row gets a stable key derived from:
`title + release_year + original_language + original_title`.


Mongo indexes are created on startup (and also via `scripts/create_indexes.py`):

- **Unique index**: `ingest_key` (prevents duplicates)
- Filter/sort indexes: `release_year`, `original_language`, `release_date`, `rating`, `vote_count`
- Range/auxiliary indexes: `budget`, `revenue`, `runtime`, `status`, `homepage`
- Optional **text index**: `title` + `overview`

Indexes matter because your API queries should not degrade into full collection scans as the dataset grows.

---

## 6) API Endpoints

### Health
`GET /api/health`

Example response:
```json
{ "status": "ok", "db": "imdbdb" }
```

### Upload CSV
`POST /api/upload-csv`

Request:
- `multipart/form-data` with a `file` field
- optional query: `background=true`

Synchronous example:
```bash
curl -X POST -F "file=@sample_movies.csv" http://127.0.0.1:8000/api/upload-csv
```

Background example:
```bash
curl -X POST -F "file=@sample_movies.csv" "http://127.0.0.1:8000/api/upload-csv?background=true"
```

### Get Movies
`GET /api/movies`

Common query parameters:
- `page`, `limit`
- `year` (maps to `release_year`)
- `language` (maps to `original_language`)
- `sort_by` + `order`
- advanced filters (ex: `homepage`, `rating_min`, `languages`, `genre_id`, etc.)

Example:
```bash
curl "http://127.0.0.1:8000/api/movies?page=1&limit=10&year=2022&language=en&sort_by=rating&order=desc"
```

### Background task status
`GET /api/task-status/<task_id>`

---

## 7) Setup Instructions (Step-by-step)

### 1. Clone and create venv
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Setup MongoDB

Local (macOS):
```bash
brew tap mongodb/brew
brew install mongodb-community@7.0
brew services start mongodb-community@7.0
```

MongoDB Compass:
- Connect to `mongodb://localhost:27017`
- Use database `imdbdb`
- Collection `movies`

Optional: MongoDB Atlas
- Create a cluster
- Set `MONGODB_URI` in `.env`

### 3. Configure `.env`
Use `.env` with (at minimum):
```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=imdbdb
PORT=8000
BATCH_SIZE=1000
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### 4. Run the server
```bash
python run.py
```

Browser UI:
- `http://127.0.0.1:8000/`

---

## 8) How to Test

### API testing with curl

Upload:
```bash
curl -X POST -F "file=@sample_movies.csv" http://127.0.0.1:8000/api/upload-csv
```

Query:
```bash
curl "http://127.0.0.1:8000/api/movies?page=1&limit=10&sort_by=release_date&order=desc"
```

### Run integration tests

The test suite uses an in-memory Mongo replacement, so it doesn’t require a running MongoDB instance.

```bash
source .venv/bin/activate
python -m unittest discover -s tests -p "test_*.py" -q
```

---

## 9) Performance Considerations

- **Large CSV support (up to 1GB)**
  - Upload parsing is streamed (row-by-row).
  - Writes happen in batches.
  - Background ingestion avoids HTTP timeouts using temp-file + Celery.

- **Bulk operations**
  - Upserts are executed with bulk write operations for throughput.

- **Indexing**
  - Filters and sorting fields have indexes to keep query time stable.

---

## 10) Challenges & Decisions

- **Why not full CRUD?**
  This system focuses on import + query because the project’s goal is optimized for content team workflows (bulk updates and browsing).

- **Why idempotent ingestion?**
  Catalog uploads are often repeated. Upsert based on `ingest_key` makes re-import safe and predictable.





## Project Structure 

```
marrow/
├── run.py
├── app/
│   ├── __init__.py              # App factory
│   ├── config.py                # Env-based settings
│   ├── extensions/
│   │   ├── db.py                # Mongo wiring + indexes
│   │   └── celery.py            # Celery factory (optional)
│   ├── models/
│   │   └── movie_model.py       # Movie schema (shape)
│   ├── services/
│   │   ├── csv_service.py       # CSV → dict (Mongo doc)
│   │   └── movie_service.py     # Filtering/sorting logic
│   ├── routes/
│   │   ├── upload_routes.py     # /api/upload-csv + task-status
│   │   └── movie_routes.py      # /api/movies
│   ├── tasks/
│   │   └── csv_tasks.py         # Celery task for background ingestion
│   ├── utils/
│   │   ├── csv_parser.py
│   │   ├── validators.py
│   │   ├── response.py
│   │   └── openapi.py
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── app.css
│       └── app.js
├── requirements.txt
├── .env
├── README.md
└── tests/
```

## Part 1: MongoDB Setup (macOS)

### 1) Install MongoDB locally with Homebrew

```bash
brew tap mongodb/brew
brew install mongodb-community@7.0
```

### 2) Start MongoDB service

```bash
brew services start mongodb-community@7.0
```

### 3) Verify installation

```bash
mongo --version
mongosh
```

### 4) Install MongoDB Compass

1. Download from https://www.mongodb.com/try/download/compass.
2. Open and connect to `mongodb://localhost:27017`.
3. Select database `imdbdb` and collection `movies`.

### 5) Python integration

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Then run:

```bash
python run.py
```

Test connection:

```bash
curl http://127.0.0.1:8000/api/health
```

Open the browser UI:

```bash
open http://127.0.0.1:8000/
```

### Production-ish run (recommended)

- **WSGI entrypoint**: `app:app`
- Example:

```bash
source .venv/bin/activate
FLASK_DEBUG=false LOG_LEVEL=INFO python app.py
```

## Optional: MongoDB Atlas

1. Create account at https://www.mongodb.com/cloud/atlas.
2. Create free cluster, database user, and network whitelist (`0.0.0.0/0` for dev).
3. Copy connection string and update `.env`:

```
MONGODB_URI="mongodb+srv://<user>:<pass>@<cluster>.mongodb.net/?retryWrites=true&w=majority"
MONGODB_DB=imdbdb
```

## Part 2: System Design 

- Client uploads CSV via `/api/upload-csv`.
- Flask reads line-by-line to avoid memory blow-up, builds batches.
- Batches inserted into MongoDB with indexes for common filters.
- Retrieval via `/api/movies` supports pagination, filters, and sorting.

### OpenAPI

- Spec is available at `GET /api/openapi.json`

## Part 3: MongoDB Schema

Movies documents include:

- title (string)
- year (int)
- language (string)
- genre (array)
- release_date (date)
- rating (double)
- duration_min (int)
- director (string)
- actors (array)
- created_at (date)

Indexes created for:
- year (filter)
- language (filter)
- release_date (sort)
- rating (sort)

## Part 4: Implementation APIs

### CSV Upload API

`POST /api/upload-csv`
- Accepts `multipart/form-data` with `file`.
- Streams CSV with `csv.DictReader`.
- Validates and cleans rows.
- Batch insert (1000 docs/batch).

### Data Retrieval API

`GET /api/movies?page=1&limit=20&year=2020&language=English&sort_by=rating&order=desc`
- Supports pagination and filters.
- Sort by allowed fields.

## Part 5: How to Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Part 6: Sample Testing (Postman / curl)

### Upload sample CSV (synchronous)

```bash
curl -X POST -F "file=@sample_movies.csv" http://127.0.0.1:8000/api/upload-csv
```

### Upload sample CSV (background worker using Celery)

```bash
curl -X POST -F "file=@sample_movies.csv" "http://127.0.0.1:8000/api/upload-csv?background=true"
```

### Query movies

```bash
curl "http://127.0.0.1:8000/api/movies?page=1&limit=10&year=2022&language=English&sort_by=rating&order=desc"
```

### Check Celery task status

```bash

curl "http://127.0.0.1:8000/api/task-status/<task_id>"
```

## Tests

Run integration tests (no external MongoDB required for tests):

```bash
source .venv/bin/activate
python -m unittest discover -s tests -p "test_*.py" -q
```

## Part 7: Performance & Scalability

- Use streaming CSV processing to handle large uploads (>1GB).
- Use `insert_many` in batches (1000 docs) to reduce network and server overhead.
- Use indexes on filter/sort fields.
- For very large imports, use a background worker (Celery/RQ) to avoid HTTP timeouts.
- For production, run Flask with Gunicorn and multiple workers.

