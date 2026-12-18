from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.budget_limit import BudgetLimit
from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id

budget_bp = Blueprint("budget", __name__, url_prefix="/budgets")
repo = RepositoryFactory.get_repository("budget_limit")
category_repo = RepositoryFactory.get_repository("category")


@budget_bp.before_request
def require_login():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("auth.login"))


def selected_month():
    month = request.args.get("month", "")
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        month = date.today().strftime("%Y-%m")
    return month


@budget_bp.route("/")
def index():
    user_id = current_user_id()
    month = selected_month()
    repo.refresh_alerts(user_id, month + "-01")
    rows = repo.progress(user_id, month + "-01")
    return render_template("budgets/list.html", rows=rows, month=month)


@budget_bp.route("/add", methods=["GET", "POST"])
def add():
    user_id = current_user_id()
    categories = category_repo.get_for_user(user_id)
    form = {"month": selected_month(), "alert_threshold": "80"}

    if request.method == "POST":
        form = request.form
        category_id = form.get("category_id", "")
        amount = form.get("limit_amount", "").strip()
        threshold = form.get("alert_threshold", "").strip()
        month = form.get("month", "")

        errors = BudgetLimit.validate(amount, threshold, month)
        allowed = [str(category.category_id) for category in categories]
        if category_id != "" and category_id not in allowed:
            errors.append("Choose a valid category.")

        if errors:
            flash(errors[0], "error")
        else:
            category = int(category_id) if category_id else None
            if repo.exists(user_id, category, month + "-01"):
                flash("This category already has a limit for this month.", "error")
            else:
                repo.add(user_id, category, month + "-01", amount, threshold)
                flash("Budget limit added.", "success")
                return redirect(url_for("budget.index", month=month))

    return render_template("budgets/form.html", form=form, categories=categories, title="Add budget limit", editing=False)


@budget_bp.route("/<int:limit_id>/edit", methods=["GET", "POST"])
def edit(limit_id):
    user_id = current_user_id()
    limit = repo.get_by_id(limit_id, user_id)
    if limit is None:
        flash("Budget limit not found.", "error")
        return redirect(url_for("budget.index"))

    categories = category_repo.get_for_user(user_id)
    form = limit.to_dict()

    if request.method == "POST":
        amount = request.form.get("limit_amount", "").strip()
        threshold = request.form.get("alert_threshold", "").strip()
        form = dict(form, limit_amount=amount, alert_threshold=threshold)

        errors = BudgetLimit.validate(amount, threshold, limit.month[:7])
        if errors:
            flash(errors[0], "error")
        else:
            repo.update(limit_id, amount, threshold)
            flash("Budget limit updated.", "success")
            return redirect(url_for("budget.index", month=limit.month[:7]))

    return render_template("budgets/form.html", form=form, categories=categories, title="Edit budget limit", editing=True)


@budget_bp.route("/<int:limit_id>/delete", methods=["POST"])
def delete(limit_id):
    limit = repo.get_by_id(limit_id, current_user_id())
    if limit is None:
        flash("Budget limit not found.", "error")
        return redirect(url_for("budget.index"))

    repo.delete(limit_id)
    flash("Budget limit deleted.", "success")
    return redirect(url_for("budget.index", month=limit.month[:7]))


@budget_bp.route("/copy", methods=["POST"])
def copy():
    month = selected_month()
    copied = repo.copy_from_previous(current_user_id(), month + "-01")
    if copied == 0:
        flash("No new limits to copy from last month.", "error")
    else:
        flash(f"Copied {copied} limit(s) from last month.", "success")
    return redirect(url_for("budget.index", month=month))
