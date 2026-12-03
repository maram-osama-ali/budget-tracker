"""Member 4 (FR-20): Income.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `income_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

income_bp = Blueprint("income", __name__, url_prefix="/income")


@income_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Income", owner="Member 4", frs="FR-20"
    )
