from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.savings_goal import SavingsGoal
from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id

goal_bp = Blueprint("goal", __name__, url_prefix="/goals")
repo = RepositoryFactory.get_repository("savings_goal")


@goal_bp.before_request
def require_login():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("auth.login"))


@goal_bp.route("/")
def index():
    goals = repo.get_by_user(current_user_id())
    return render_template("goals/list.html", goals=goals)


@goal_bp.route("/add", methods=["GET", "POST"])
def add():
    form = {}

    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        target = form.get("target_amount", "").strip()
        target_date = form.get("target_date", "")

        errors = SavingsGoal.validate(name, target, target_date)
        if errors:
            flash(errors[0], "error")
        else:
            repo.add(current_user_id(), name, target, target_date)
            flash("Savings goal added.", "success")
            return redirect(url_for("goal.index"))

    return render_template("goals/form.html", form=form, title="Add savings goal")


@goal_bp.route("/<int:goal_id>/edit", methods=["GET", "POST"])
def edit(goal_id):
    goal = repo.get_by_id(goal_id, current_user_id())
    if goal is None:
        flash("Savings goal not found.", "error")
        return redirect(url_for("goal.index"))

    form = goal.to_dict()

    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        target = form.get("target_amount", "").strip()
        target_date = form.get("target_date", "")

        errors = SavingsGoal.validate(name, target, target_date)
        if errors:
            flash(errors[0], "error")
        else:
            repo.update(goal_id, name, target, target_date)
            flash("Savings goal updated.", "success")
            return redirect(url_for("goal.index"))

    return render_template("goals/form.html", form=form, title="Edit savings goal")


@goal_bp.route("/<int:goal_id>/add-money", methods=["POST"])
def add_money(goal_id):
    amount = request.form.get("amount", "").strip()

    errors = SavingsGoal.validate_amount(amount)
    if errors:
        flash(errors[0], "error")
    elif repo.add_money(goal_id, current_user_id(), amount):
        flash("Money added to your goal.", "success")
    else:
        flash("Savings goal not found.", "error")
    return redirect(url_for("goal.index"))


@goal_bp.route("/<int:goal_id>/delete", methods=["POST"])
def delete(goal_id):
    goal = repo.get_by_id(goal_id, current_user_id())
    if goal is None:
        flash("Savings goal not found.", "error")
    else:
        repo.delete(goal_id)
        flash("Savings goal deleted.", "success")
    return redirect(url_for("goal.index"))
