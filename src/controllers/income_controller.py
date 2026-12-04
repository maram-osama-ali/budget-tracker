from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.income import SOURCES, Income
from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id

income_bp = Blueprint("income", __name__, url_prefix="/income")
repo = RepositoryFactory.get_repository("income")


@income_bp.before_request
def require_login():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("auth.login"))


@income_bp.route("/")
def index():
    incomes = repo.get_by_user(current_user_id())
    total = sum(income.amount for income in incomes)
    return render_template("income/list.html", incomes=incomes, total=total)


@income_bp.route("/add", methods=["GET", "POST"])
def add():
    form = {"income_date": date.today().isoformat()}

    if request.method == "POST":
        form = request.form
        source = form.get("source", "")
        amount = form.get("amount", "")
        income_date = form.get("income_date", "")
        note = form.get("note", "").strip()

        errors = Income.validate(source, amount, income_date, note)
        if errors:
            flash(errors[0], "error")
        else:
            repo.add(current_user_id(), source, amount, income_date, note)
            flash("Income added.", "success")
            return redirect(url_for("income.index"))

    return render_template("income/form.html", sources=SOURCES, form=form, title="Add income")


@income_bp.route("/<int:income_id>/edit", methods=["GET", "POST"])
def edit(income_id):
    income = repo.get_by_id(income_id, current_user_id())
    if income is None:
        flash("Income not found.", "error")
        return redirect(url_for("income.index"))

    form = income.to_dict()

    if request.method == "POST":
        form = request.form
        source = form.get("source", "")
        amount = form.get("amount", "")
        income_date = form.get("income_date", "")
        note = form.get("note", "").strip()

        errors = Income.validate(source, amount, income_date, note)
        if errors:
            flash(errors[0], "error")
        else:
            repo.update(income_id, source, amount, income_date, note)
            flash("Income updated.", "success")
            return redirect(url_for("income.index"))

    return render_template("income/form.html", sources=SOURCES, form=form, title="Edit income")


@income_bp.route("/<int:income_id>/delete", methods=["POST"])
def delete(income_id):
    income = repo.get_by_id(income_id, current_user_id())
    if income is None:
        flash("Income not found.", "error")
    else:
        repo.delete(income_id)
        flash("Income deleted.", "success")
    return redirect(url_for("income.index"))