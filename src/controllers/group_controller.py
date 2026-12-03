"""Member 3 (FR-07, FR-08): Groups.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `group_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

group_bp = Blueprint("group", __name__, url_prefix="/groups")


@group_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Groups", owner="Member 3", frs="FR-07, FR-08"
    )
