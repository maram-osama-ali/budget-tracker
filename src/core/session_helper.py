
"""Return the ID of the authenticated user."""

from flask import session, abort


def current_user_id():
    user_id = session.get("user_id")

    # Never use a default development user for unauthenticated requests.
    if user_id is None:
        abort(401)

    return int(user_id)
