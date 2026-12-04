from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.category import Category
from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id

category_bp = Blueprint("category", __name__, url_prefix="/categories")
repo = RepositoryFactory.get_repository("category")


@category_bp.before_request
def require_login():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("auth.login"))


@category_bp.route("/")
def index():
    defaults = []
    custom = []
    for category in repo.get_for_user(current_user_id()):
        if category.is_default:
            defaults.append(category)
        else:
            custom.append(category)
    return render_template("categories/list.html", defaults=defaults, custom=custom)


@category_bp.route("/add", methods=["GET", "POST"])
def add():
    form = {"color": "#2A9D8F"}

    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        color = form.get("color", "")

        errors = Category.validate(name, color)
        if errors:
            flash(errors[0], "error")
        elif repo.name_exists(current_user_id(), name):
            flash("You already have a category with this name.", "error")
        else:
            repo.add(current_user_id(), name, color)
            flash("Category added.", "success")
            return redirect(url_for("category.index"))

    return render_template("categories/form.html", form=form, title="Add category")


@category_bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
def edit(category_id):
    category = repo.get_by_id(category_id)
    if category is None or category.user_id != current_user_id():
        flash("You can only edit your own categories.", "error")
        return redirect(url_for("category.index"))

    form = category.to_dict()

    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        color = form.get("color", "")

        errors = Category.validate(name, color)
        if errors:
            flash(errors[0], "error")
        elif repo.name_exists(current_user_id(), name, category_id):
            flash("You already have a category with this name.", "error")
        else:
            repo.update(category_id, name, color)
            flash("Category updated.", "success")
            return redirect(url_for("category.index"))

    return render_template("categories/form.html", form=form, title="Edit category")


@category_bp.route("/<int:category_id>/delete", methods=["GET", "POST"])
def delete(category_id):
    category = repo.get_by_id(category_id)
    if category is None or category.user_id != current_user_id():
        flash("You can only delete your own categories.", "error")
        return redirect(url_for("category.index"))

    expense_count = repo.count_expenses(category_id)
    others = []
    for other in repo.get_for_user(current_user_id()):
        if other.category_id != category_id:
            others.append(other)

    if request.method == "POST":
        move_to = request.form.get("move_to", "")
        allowed = [str(other.category_id) for other in others]

        if expense_count > 0 and move_to not in allowed:
            flash("Choose a category to move the expenses to.", "error")
        else:
            if expense_count > 0:
                repo.move_expenses(category_id, int(move_to))
            repo.delete(category_id)
            flash("Category deleted.", "success")
            return redirect(url_for("category.index"))

    return render_template("categories/delete.html", category=category, expense_count=expense_count, others=others)