"""JWT creation and authentication helpers for the API."""

from datetime import datetime, timedelta, timezone
from functools import wraps
import os
import secrets

import jwt
from flask import g, jsonify, request

import repository


JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(32)


def create_token(user):
    """Create a two-hour HS256 token for a user record."""
    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=2),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def login_required(*roles):
    """Require a valid bearer token and, optionally, an allowed role."""

    def decorator(view_function):
        @wraps(view_function)
        def wrapped(*args, **kwargs):
            authorization = request.headers.get("Authorization", "")
            scheme, separator, token = authorization.partition(" ")
            if scheme.lower() != "bearer" or not separator or not token.strip():
                return jsonify({"error": "Authentication required."}), 401

            try:
                payload = jwt.decode(
                    token.strip(),
                    JWT_SECRET,
                    algorithms=["HS256"],
                    options={"require": ["exp", "sub", "role"]},
                )
                user_id = int(payload["sub"])
            except (jwt.InvalidTokenError, TypeError, ValueError):
                return jsonify({"error": "Invalid or expired token."}), 401

            user = repository.get_user(user_id)
            if user is None or payload["role"] != user["role"]:
                return jsonify({"error": "Invalid or expired token."}), 401

            g.current_user_id = user_id
            g.current_user_role = user["role"]

            if roles and user["role"] not in roles:
                return jsonify({"error": "You do not have permission."}), 403

            return view_function(*args, **kwargs)

        return wrapped

    return decorator