"""Member 1 (FR-01, FR-02): Login and registration.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `auth_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Login and registration", owner="Member 1", frs="FR-01, FR-02"
    )
