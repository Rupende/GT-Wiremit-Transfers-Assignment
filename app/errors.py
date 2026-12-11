from flask import jsonify


def error_response(status_code: int, error_code: str, message: str):
    """Return a consistent JSON error response.

    Every 4xx/5xx in this API goes through here so the shape is uniform:
        { "error": "short_code", "message": "human readable" }

    - `error_code` is a stable identifier for clients to branch on.
    - `message` is for humans (debug logs, API docs, dev experience).
    """
    return jsonify({"error": error_code, "message": message}), status_code


