
from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt_identity

import repository


def roles_required(*allowed_roles):
    """Restrict an endpoint to users with permitted roles."""

    def decorator(view_function):

        @wraps(view_function)
        def wrapped(*args, **kwargs):

            try:
                user_id = int(get_jwt_identity())
            except (TypeError, ValueError):
                return jsonify({
                    "error": "Invalid authenticated account."
                }), 401

            user = repository.get_user(user_id)

            if user is None:
                return jsonify({
                    "error": "Account not found."
                }), 401

            if user["role"] not in allowed_roles:
                return jsonify({
                    "error": "You do not have permission to perform this action."
                }), 403

            return view_function(*args, **kwargs)

        return wrapped

    return decorator
