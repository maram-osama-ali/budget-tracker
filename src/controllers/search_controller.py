from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id

search_bp = Blueprint("search", __name__, url_prefix="/search")
repo = RepositoryFactory.get_repository("search")


@search_bp.before_request
def require_login():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("auth.login"))


@search_bp.route("/")
def index():
    keyword = request.args.get("q", "").strip()
    results = []
    if keyword:
        results = repo.search(current_user_id(), keyword)
    return render_template("search/results.html", keyword=keyword, results=results)