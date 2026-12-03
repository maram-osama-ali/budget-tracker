"""Member 4 (FR-21): Search.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `search_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

search_bp = Blueprint("search", __name__, url_prefix="/search")


@search_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Search", owner="Member 4", frs="FR-21"
    )
