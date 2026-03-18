import ast
import json
from datetime import datetime


def to_str(val, default=""):
    if val is None:
        return default
    return str(val).strip()


def to_int(val, default=0):
    s = to_str(val, "")
    if not s:
        return default
    try:
        return int(float(s))
    except Exception:
        return default


def to_float(val, default=0.0):
    s = to_str(val, "")
    if not s:
        return default
    try:
        return float(s)
    except Exception:
        return default


def parse_date(val):
    s = to_str(val, "")
    if not s:
        return None, None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt, dt.year
        except ValueError:
            continue
    return None, None


def parse_list(val):
    if val is None:
        return []
    if isinstance(val, list):
        return [to_str(x) for x in val if to_str(x)]
    s = to_str(val, "")
    if not s:
        return []

    if (s.startswith("[") and s.endswith("]")) or (s.startswith("{") and s.endswith("}")):
        try:
            parsed = json.loads(s)
            if isinstance(parsed, list):
                return [to_str(x) for x in parsed if to_str(x)]
        except Exception:
            pass
        try:
            parsed = ast.literal_eval(s)
            if isinstance(parsed, list):
                return [to_str(x) for x in parsed if to_str(x)]
        except Exception:
            pass

    delim = ";" if ";" in s else ("," if "," in s else None)
    if delim:
        return [p.strip() for p in s.split(delim) if p.strip()]
    return [s]


def parse_int_list(val):
    out = []
    for x in parse_list(val):
        try:
            out.append(int(float(to_str(x))))
        except Exception:
            continue
    return out

