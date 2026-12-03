"""Who is the current user? Every controller asks this function.

Until the login page (FR-02) is finished, it falls back to config.DEV_USER_ID
so that every member can test their pages. Member 1 may extend this file.
"""
from flask import session

import config


def current_user_id():
    user_id = session.get("user_id")
    if user_id is None:
        return config.DEV_USER_ID
    return int(user_id)
