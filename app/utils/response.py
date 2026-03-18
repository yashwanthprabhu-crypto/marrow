from flask import jsonify


def ok(data, status: int = 200):
    return jsonify(data), status


def err(message: str, status: int = 400, **extra):
    payload = {"error": message}
    payload.update(extra)
    return jsonify(payload), status

