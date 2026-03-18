from __future__ import annotations

from flask import Blueprint, current_app, request

from ..extensions.db import get_movies_collection
from ..services.movie_service import build_query, normalize_doc
from ..utils.response import err, ok


movies_bp = Blueprint("movies", __name__)


@movies_bp.get("/movies")
def get_movies():
    try:
        page = int(request.args.get("page", 1))
        limit = min(int(request.args.get("limit", 20)), 200)
    except ValueError:
        return err("page and limit must be integers", 400)

    try:
        filters, sort_by, sort_dir = build_query(request.args)
    except ValueError as exc:
        return err(str(exc), 400)

    movies = get_movies_collection(current_app)
    pipeline = [
        {"$match": filters},
        {"$sort": {sort_by: sort_dir}},
        {"$skip": (page - 1) * limit},
        {"$limit": limit},
    ]
    docs = list(movies.aggregate(pipeline))
    docs = [normalize_doc(d) for d in docs]
    total = movies.count_documents(filters)
    return ok({"page": page, "limit": limit, "total": total, "items": docs}, 200)

