from dataclasses import dataclass
from datetime import datetime


@dataclass
class Movie:
    title: str
    original_title: str | None = None
    overview: str | None = None
    homepage: str | None = None
    release_date: datetime | None = None
    release_year: int | None = None
    original_language: str | None = None
    languages: list[str] | None = None
    rating: float | None = None
    vote_average: float | None = None
    vote_count: int | None = None
    budget: int | None = None
    revenue: int | None = None
    runtime: int | None = None
    status: str | None = None
    genre_id: list[int] | None = None
    production_company_id: list[int] | None = None

