import os
import uuid
from datetime import date, datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

import config
from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id


expense_bp = Blueprint("expense", __name__, url_prefix="/expenses")
DATE_FORMAT = "%Y-%m-%d"


def _repo():
    return RepositoryFactory.get_repository("expense")


def _categories_for_dropdown():
    cat_repo = RepositoryFactory.get_repository("category")
    return cat_repo.get_for_user(current_user_id())


def _refresh_alerts(user_id):
    try:
        RepositoryFactory.get_repository("dashboard").refresh_alerts(user_id)
    except Exception:
        pass


def _save_receipt(file_storage):
    if not file_storage or file_storage.filename == "":
        return None
    ext = file_storage.filename.rsplit(".", 1)[-1].lower()
    if ext not in config.ALLOWED_RECEIPT_EXTENSIONS:
        return None
    os.makedirs(config.RECEIPTS_FOLDER, exist_ok=True)
    filename = f"{uuid.uuid4().hex}_{secure_filename(file_storage.filename)}"
    file_storage.save(os.path.join(config.RECEIPTS_FOLDER, filename))
    return f"uploads/receipts/{filename}"


def _validate(form):
    errors = []
    title = form.get("title", "").strip()
    amount_raw = form.get("amount", "").strip()
    expense_date = form.get("expense_date", "").strip()
    category_id = form.get("category_id", "").strip()
    payment_method = form.get("payment_method", "").strip()
    note = form.get("note", "").strip()

    if not title:
        errors.append("Title is required.")

    try:
        amount = float(amount_raw)
        if amount <= 0:
            errors.append("Amount must be greater than zero.")
    except ValueError:
        errors.append("Amount must be a number.")

    if not expense_date:
        errors.append("Date is required.")
    else:
        try:
            if datetime.strptime(expense_date, DATE_FORMAT).date() > date.today():
                errors.append("Date cannot be in the future.")
        except ValueError:
            errors.append("Date format is invalid.")

    if not category_id:
        errors.append("Category is required.")

    if not payment_method:
        errors.append("Payment method is required.")

    cleaned = {
        "title": title,
        "amount": amount_raw,
        "expense_date": expense_date,
        "category_id": category_id,
        "payment_method": payment_method,
        "note": note,
    }
    return errors, cleaned


@expense_bp.route("/", endpoint="index")
@expense_bp.route("/")
def list_expenses():
    user_id = current_user_id()
    args = request.args
    has_filters = any(args.get(k) for k in
                       ("start_date", "end_date", "category_id", "min_amount", "max_amount", "sort"))
    repo = _repo()
    if has_filters:
        expenses = repo.filter(
            user_id,
            start_date=args.get("start_date") or None,
            end_date=args.get("end_date") or None,
            category_id=args.get("category_id") or None,
            min_amount=args.get("min_amount") or None,
            max_amount=args.get("max_amount") or None,
            sort=args.get("sort", "date_desc"),
        )
    else:
        expenses = repo.get_by_user(user_id)

    recently_deleted = repo.get_recently_deleted(user_id)
    total = sum(e.amount for e in expenses)
    return render_template(
        "expenses/list.html",
        expenses=expenses,
        recently_deleted=recently_deleted,
        total=total,
        categories=_categories_for_dropdown(),
        filters=args,
    )


@expense_bp.route("/add", methods=["GET", "POST"])
def add_expense():
    if request.method == "POST":
        errors, cleaned = _validate(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "expenses/form.html", expense=cleaned, mode="add",
                categories=_categories_for_dropdown(), current_receipt=None,
            )

        receipt_path = _save_receipt(request.files.get("receipt"))
        _repo().add(
            user_id=current_user_id(),
            category_id=cleaned["category_id"],
            title=cleaned["title"],
            amount=cleaned["amount"],
            expense_date=cleaned["expense_date"],
            payment_method=cleaned["payment_method"],
            note=cleaned["note"],
            receipt_path=receipt_path or "",
        )
        _refresh_alerts(current_user_id())
        flash("Expense added.", "success")
        return redirect(url_for("expense.list_expenses"))

    return render_template(
        "expenses/form.html", expense=None, mode="add",
        categories=_categories_for_dropdown(), current_receipt=None,
    )


@expense_bp.route("/<int:expense_id>/edit", methods=["GET", "POST"])
def edit_expense(expense_id):
    repo = _repo()
    expense = repo.get_by_id(expense_id)

    if expense is None or expense.user_id != current_user_id():
        flash("Expense not found.", "error")
        return redirect(url_for("expense.list_expenses"))

    if expense.is_from_shared_bill:
        flash("This expense comes from a shared bill and can only be changed there.", "error")
        return redirect(url_for("expense.list_expenses"))

    if request.method == "POST":
        errors, cleaned = _validate(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "expenses/form.html", expense=cleaned, mode="edit",
                expense_id=expense_id, categories=_categories_for_dropdown(),
                current_receipt=expense.receipt_path,
            )

        new_receipt = _save_receipt(request.files.get("receipt"))
        if new_receipt:
            cleaned["receipt_path"] = new_receipt
        repo.update(expense_id, cleaned)
        _refresh_alerts(current_user_id())
        flash("Expense updated.", "success")
        return redirect(url_for("expense.list_expenses"))

    form_values = {
        "title": expense.title,
        "amount": expense.amount,
        "expense_date": expense.expense_date,
        "category_id": expense.category_id,
        "payment_method": expense.payment_method,
        "note": expense.note,
    }
    return render_template(
        "expenses/form.html", expense=form_values, mode="edit",
        expense_id=expense_id, categories=_categories_for_dropdown(),
        current_receipt=expense.receipt_path,
    )


@expense_bp.route("/<int:expense_id>/delete", methods=["POST"])
def delete_expense(expense_id):
    repo = _repo()
    expense = repo.get_by_id(expense_id)

    if expense is None or expense.user_id != current_user_id():
        flash("Expense not found.", "error")
        return redirect(url_for("expense.list_expenses"))

    if expense.is_from_shared_bill:
        flash("Expenses from a shared bill cannot be deleted directly.", "error")
        return redirect(url_for("expense.list_expenses"))

    repo.soft_delete(expense_id)
    flash("Expense deleted. You can undo this for 10 seconds.", "success")
    return redirect(url_for("expense.list_expenses"))


@expense_bp.route("/<int:expense_id>/undo", methods=["POST"])
def undo_delete(expense_id):
    repo = _repo()
    expense = repo.get_by_id(expense_id)

    if expense is None or expense.user_id != current_user_id():
        flash("Expense not found.", "error")
    elif repo.can_undo(expense):
        repo.undo_delete(expense_id)
        flash("Expense restored.", "success")
    else:
        flash("The undo window has passed.", "error")

    return redirect(url_for("expense.list_expenses"))
