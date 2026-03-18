from __future__ import annotations

from datetime import datetime

from pymongo import ASCENDING, DESCENDING


def build_query(args):
    def _i(v):
        if v is None or str(v).strip() == "":
            return None
        return int(float(str(v).strip()))

    def _f(v):
        if v is None or str(v).strip() == "":
            return None
        return float(str(v).strip())

    and_parts = []

    def add(clause):
        if clause:
            and_parts.append(clause)

    if args.get("year"):
        year_i = _i(args.get("year"))
        if year_i is None:
            raise ValueError("year must be integer")
        add({"$or": [{"release_year": year_i}, {"year": year_i}]})

    if args.get("language"):
        lang = args.get("language").strip()
        add({"$or": [{"original_language": lang}, {"language": lang}]})

    if args.get("homepage"):
        add({"homepage": {"$regex": args.get("homepage").strip(), "$options": "i"}})

    if args.get("title"):
        add({"title": {"$regex": args.get("title").strip(), "$options": "i"}})

    if args.get("original_title"):
        add({"original_title": {"$regex": args.get("original_title").strip(), "$options": "i"}})

    if args.get("overview"):
        add({"overview": {"$regex": args.get("overview").strip(), "$options": "i"}})

    if args.get("status"):
        add({"status": args.get("status").strip()})

    if args.get("original_language"):
        add({"original_language": args.get("original_language").strip()})

    if args.get("languages"):
        langs = [p.strip() for p in args.get("languages").split(",") if p.strip()]
        if langs:
            add({"languages": {"$in": langs}})

    if args.get("genre_id"):
        gids = []
        for p in str(args.get("genre_id")).split(","):
            try:
                gids.append(int(float(p.strip())))
            except Exception:
                pass
        if gids:
            add({"genres": {"$in": gids}})

    if args.get("production_company_id"):
        pids = []
        for p in str(args.get("production_company_id")).split(","):
            try:
                pids.append(int(float(p.strip())))
            except Exception:
                pass
        if pids:
            add({"production_company_id": {"$in": pids}})

    def rf(field, mn_key, mx_key, kind="int"):
        mn = args.get(mn_key)
        mx = args.get(mx_key)
        if mn is None and mx is None:
            return
        parse = _i if kind == "int" else _f
        q = {}
        if mn is not None:
            v = parse(mn)
            if v is None:
                raise ValueError(f"{mn_key} must be a number")
            q["$gte"] = v
        if mx is not None:
            v = parse(mx)
            if v is None:
                raise ValueError(f"{mx_key} must be a number")
            q["$lte"] = v
        add({field: q})

    rf("budget", "budget_min", "budget_max", "int")
    rf("revenue", "revenue_min", "revenue_max", "int")
    rf("runtime", "runtime_min", "runtime_max", "int")
    rf("rating", "rating_min", "rating_max", "float")
    rf("vote_count", "vote_count_min", "vote_count_max", "int")
    rf("release_year", "release_year_min", "release_year_max", "int")

    filters = {"$and": and_parts} if and_parts else {}

    sort_by = args.get("sort_by", "release_date")
    order = args.get("order", "desc")
    sort_dir = DESCENDING if str(order).lower() == "desc" else ASCENDING
    allowed_sort = {
        "release_date",
        "rating",
        "vote_count",
        "release_year",
        "title",
        "budget",
        "revenue",
        "runtime",
    }
    if sort_by not in allowed_sort:
        raise ValueError(f"sort_by must be one of {sorted(list(allowed_sort))}")

    return filters, sort_by, sort_dir


def normalize_doc(d):
    d["id"] = str(d.pop("_id"))
    if isinstance(d.get("release_date"), datetime):
        d["release_date"] = d["release_date"].isoformat()
    return d

