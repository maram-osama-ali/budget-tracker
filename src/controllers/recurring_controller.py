from flask import Blueprint, flash, redirect, render_template, request, url_for

from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id
from models.recurring_rule import RecurringRule, FREQUENCIES

recurring_bp = Blueprint("recurring", __name__, url_prefix="/recurring")


def _repo():
    return RepositoryFactory.get_repository("recurring_rule")


def _categories():
    return RepositoryFactory.get_repository("category").get_for_user(current_user_id())


def _owned_rule(rule_id):
    rule = _repo().get_by_id(rule_id)
    if rule is None or rule.user_id != current_user_id():
        return None
    return rule


@recurring_bp.route("/")
def index():
    user_id = current_user_id()
    _repo().generate_due(user_id)
    rules = _repo().get_by_user(user_id)
    return render_template("recurring/list.html", rules=rules)


@recurring_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        f = request.form
        errors = RecurringRule.validate(
            f.get("title", ""), f.get("amount", ""), f.get("category_id", ""),
            f.get("frequency", ""), f.get("start_date", ""), f.get("end_date", ""),
        )
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("recurring/form.html", rule=f, mode="add",
                                    categories=_categories(), frequencies=FREQUENCIES)
        _repo().add(
            user_id=current_user_id(),
            category_id=f.get("category_id"),
            title=f.get("title"),
            amount=f.get("amount"),
            payment_method=f.get("payment_method"),
            frequency=f.get("frequency"),
            start_date=f.get("start_date"),
            note=f.get("note", ""),
            end_date=f.get("end_date", ""),
        )
        flash("Recurring expense added.", "success")
        return redirect(url_for("recurring.index"))

    return render_template("recurring/form.html", rule=None, mode="add",
                            categories=_categories(), frequencies=FREQUENCIES)


@recurring_bp.route("/<int:rule_id>/edit", methods=["GET", "POST"])
def edit(rule_id):
    rule = _owned_rule(rule_id)
    if rule is None:
        flash("Rule not found.", "error")
        return redirect(url_for("recurring.index"))

    if request.method == "POST":
        f = request.form
        errors = RecurringRule.validate(
            f.get("title", ""), f.get("amount", ""), f.get("category_id", ""),
            f.get("frequency", ""), f.get("start_date", ""), f.get("end_date", ""),
        )
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("recurring/form.html", rule=f, mode="edit",
                                    rule_id=rule_id, categories=_categories(),
                                    frequencies=FREQUENCIES)
        _repo().update(rule_id, {
            "category_id": f.get("category_id"),
            "title": f.get("title"),
            "amount": f.get("amount"),
            "payment_method": f.get("payment_method"),
            "frequency": f.get("frequency"),
            "start_date": f.get("start_date"),
            "note": f.get("note", ""),
            "end_date": f.get("end_date", ""),
        })
        flash("Recurring expense updated.", "success")
        return redirect(url_for("recurring.index"))

    form_values = {
        "title": rule.title, "amount": rule.amount, "category_id": rule.category_id,
        "payment_method": rule.payment_method, "frequency": rule.frequency,
        "start_date": rule.start_date, "end_date": rule.end_date or "",
        "note": rule.note,
    }
    return render_template("recurring/form.html", rule=form_values, mode="edit",
                            rule_id=rule_id, categories=_categories(),
                            frequencies=FREQUENCIES)


@recurring_bp.route("/<int:rule_id>/pause", methods=["POST"])
def pause(rule_id):
    if _owned_rule(rule_id):
        _repo().set_status(rule_id, "paused")
        flash("Paused.", "success")
    return redirect(url_for("recurring.index"))


@recurring_bp.route("/<int:rule_id>/resume", methods=["POST"])
def resume(rule_id):
    if _owned_rule(rule_id):
        _repo().set_status(rule_id, "active")
        flash("Resumed.", "success")
    return redirect(url_for("recurring.index"))


@recurring_bp.route("/<int:rule_id>/stop", methods=["POST"])
def stop(rule_id):
    if _owned_rule(rule_id):
        _repo().set_status(rule_id, "stopped")
        flash("Stopped.", "success")
    return redirect(url_for("recurring.index"))
