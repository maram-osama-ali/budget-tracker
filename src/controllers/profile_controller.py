"""Member 1 (FR-03): Profile.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `profile_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")


@profile_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Profile", owner="Member 1", frs="FR-03"
    )
