from flask import Blueprint, flash, redirect, render_template, request, url_for

from core.session_helper import current_user_id
from models.category import Category
from repositories.repository_factory import RepositoryFactory

category_bp = Blueprint("category", __name__, url_prefix="/categories")


def get_own_category(category_id):
    repo = RepositoryFactory.get_repository("category")
    category = repo.get_by_id(category_id)
    if category is None or category.user_id != current_user_id():
        return None
    return category


@category_bp.route("/")
def index():
    repo = RepositoryFactory.get_repository("category")
    categories = repo.get_for_user(current_user_id())
    defaults = [c for c in categories if c.is_default]
    custom = [c for c in categories if not c.is_default]
    return render_template("categories/list.html", defaults=defaults, custom=custom)


@category_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        color = request.form.get("color", "")
        repo = RepositoryFactory.get_repository("category")

        errors = Category.validate(name, color)
        if not errors and repo.name_exists(current_user_id(), name):
            errors.append("You already have a category with this name.")
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("categories/form.html", form=request.form, title="Add category")

        repo.add(current_user_id(), name, color)
        flash("Category added.", "success")
        return redirect(url_for("category.index"))

    form = {"color": "#2A9D8F"}
    return render_template("categories/form.html", form=form, title="Add category")


@category_bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
def edit(category_id):
    category = get_own_category(category_id)
    if category is None:
        flash("You can only edit your own categories.", "error")
        return redirect(url_for("category.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        color = request.form.get("color", "")
        repo = RepositoryFactory.get_repository("category")

        errors = Category.validate(name, color)
        if not errors and repo.name_exists(current_user_id(), name, ignore_id=category_id):
            errors.append("You already have a category with this name.")
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("categories/form.html", form=request.form, title="Edit category")

        repo.update(category_id, name, color)
        flash("Category updated.", "success")
        return redirect(url_for("category.index"))

    return render_template("categories/form.html", form=category.to_dict(), title="Edit category")


@category_bp.route("/<int:category_id>/delete", methods=["GET", "POST"])
def delete(category_id):
    category = get_own_category(category_id)
    if category is None:
        flash("You can only delete your own categories.", "error")
        return redirect(url_for("category.index"))

    repo = RepositoryFactory.get_repository("category")
    expense_count = repo.count_expenses(category_id)
    others = [c for c in repo.get_for_user(current_user_id()) if c.category_id != category_id]

    if request.method == "POST":
        if expense_count > 0:
            move_to = request.form.get("move_to", "")
            allowed_ids = [str(c.category_id) for c in others]
            if move_to not in allowed_ids:
                flash("Choose a category to move the expenses to.", "error")
                return render_template("categories/delete.html", category=category, expense_count=expense_count, others=others)
            repo.move_expenses(category_id, int(move_to))

        repo.delete(category_id)
        flash("Category deleted.", "success")
        return redirect(url_for("category.index"))

    return render_template("categories/delete.html", category=category, expense_count=expense_count, others=others)