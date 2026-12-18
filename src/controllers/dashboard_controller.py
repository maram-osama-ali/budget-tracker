from flask import Blueprint, render_template
from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
def index():
    user_id = current_user_id()
    repo = RepositoryFactory.get_repository("dashboard")
    return render_template(
        "dashboard.html",
        totals=repo.totals(user_id),
        by_category=repo.spending_by_category(user_id),
        trend=repo.monthly_trend(user_id),
        recent=repo.recent_transactions(user_id),
        budget=repo.budget_vs_actual(user_id),
    )
