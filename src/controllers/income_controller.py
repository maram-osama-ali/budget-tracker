from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from core.session_helper import current_user_id
from models.income import SOURCES, Income
from repositories.repository_factory import RepositoryFactory

income_bp = Blueprint("income", __name__, url_prefix="/income")


@income_bp.route("/")
def index():
    repo = RepositoryFactory.get_repository("income")
    incomes = repo.get_by_user(current_user_id())
    total = sum(income.amount for income in incomes)
    return render_template("income/list.html", incomes=incomes, total=total)


@income_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        source = request.form.get("source", "")
        amount = request.form.get("amount", "")
        income_date = request.form.get("income_date", "")
        note = request.form.get("note", "").strip()

        errors = Income.validate(source, amount, income_date, note)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("income/form.html", sources=SOURCES, form=request.form, title="Add income")

        repo = RepositoryFactory.get_repository("income")
        repo.add(current_user_id(), source, amount, income_date, note)
        flash("Income added.", "success")
        return redirect(url_for("income.index"))

    form = {"income_date": date.today().isoformat()}
    return render_template("income/form.html", sources=SOURCES, form=form, title="Add income")


@income_bp.route("/<int:income_id>/edit", methods=["GET", "POST"])
def edit(income_id):
    repo = RepositoryFactory.get_repository("income")
    income = repo.get_by_id(income_id, current_user_id())
    if income is None:
        flash("Income not found.", "error")
        return redirect(url_for("income.index"))

    if request.method == "POST":
        source = request.form.get("source", "")
        amount = request.form.get("amount", "")
        income_date = request.form.get("income_date", "")
        note = request.form.get("note", "").strip()

        errors = Income.validate(source, amount, income_date, note)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("income/form.html", sources=SOURCES, form=request.form, title="Edit income")

        repo.update(income_id, source, amount, income_date, note)
        flash("Income updated.", "success")
        return redirect(url_for("income.index"))

    return render_template("income/form.html", sources=SOURCES, form=income.to_dict(), title="Edit income")


@income_bp.route("/<int:income_id>/delete", methods=["POST"])
def delete(income_id):
    repo = RepositoryFactory.get_repository("income")
    income = repo.get_by_id(income_id, current_user_id())
    if income is None:
        flash("Income not found.", "error")
    else:
        repo.delete(income_id)
        flash("Income deleted.", "success")
    return redirect(url_for("income.index"))