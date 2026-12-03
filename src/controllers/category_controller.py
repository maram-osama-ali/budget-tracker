"""Member 4 (FR-17): Categories.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `category_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

category_bp = Blueprint("category", __name__, url_prefix="/categories")


@category_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Categories", owner="Member 4", frs="FR-17"
    )
