from flask import Blueprint, render_template, request

from core.session_helper import current_user_id
from repositories.repository_factory import RepositoryFactory

search_bp = Blueprint("search", __name__, url_prefix="/search")


@search_bp.route("/")
def index():
    keyword = request.args.get("q", "").strip()
    results = []
    if keyword:
        repo = RepositoryFactory.get_repository("search")
        results = repo.search(current_user_id(), keyword)
    return render_template("search/results.html", keyword=keyword, results=results)