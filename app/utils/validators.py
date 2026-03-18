def parse_int(value, *, name: str):
    try:
        return int(float(str(value).strip()))
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"{name} must be an integer") from exc


def parse_float(value, *, name: str):
    try:
        return float(str(value).strip())
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"{name} must be a number") from exc

