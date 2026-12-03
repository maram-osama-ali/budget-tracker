"""Member 2 (FR-04, FR-05, FR-06): Expenses.

PLACEHOLDER: replace the route below with your real pages.
Keep the blueprint variable name `expense_bp`, because app.py imports it.
"""
from flask import Blueprint, render_template

expense_bp = Blueprint("expense", __name__, url_prefix="/expenses")


@expense_bp.route("/")
def index():
    return render_template(
        "coming_soon.html", title="Expenses", owner="Member 2", frs="FR-04, FR-05, FR-06"
    )
