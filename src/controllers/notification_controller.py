"""Member 3 (FR-10): Notifications.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `notification_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

notification_bp = Blueprint("notification", __name__, url_prefix="/notifications")


@notification_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Notifications", owner="Member 3", frs="FR-10"
    )
