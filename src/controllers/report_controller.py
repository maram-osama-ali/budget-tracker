from datetime import date

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, session, url_for

from models.report import Report
from models.report_exporter import export_csv, export_pdf
from repositories.repository_factory import RepositoryFactory
from core.session_helper import current_user_id

report_bp = Blueprint("report", __name__, url_prefix="/reports")
repo = RepositoryFactory.get_repository("report")


@report_bp.before_request
def require_login():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("auth.login"))


@report_bp.route("/")
def index():
    today = date.today()
    form = {"start": today.replace(day=1).isoformat(), "end": today.isoformat()}
    reports = repo.get_by_user(current_user_id())
    return render_template("reports/list.html", form=form, reports=reports)


@report_bp.route("/generate", methods=["POST"])
def generate():
    start = request.form.get("start", "")
    end = request.form.get("end", "")

    errors = Report.validate(start, end)
    if errors:
        flash(errors[0], "error")
        return redirect(url_for("report.index"))

    user_id = current_user_id()
    summary = repo.build_summary(user_id, start, end)
    report_id = repo.add(user_id, start, end, summary)
    flash("Report generated.", "success")
    return redirect(url_for("report.view", report_id=report_id))


@report_bp.route("/<int:report_id>")
def view(report_id):
    report = repo.get_by_id(report_id, current_user_id())
    if report is None:
        abort(404)
    return render_template("reports/view.html", report=report, summary=report.summary)


@report_bp.route("/<int:report_id>/export/<file_format>")
def export(report_id, file_format):
    report = repo.get_by_id(report_id, current_user_id())
    if report is None:
        abort(404)

    if file_format == "csv":
        content = export_csv(report)
        mimetype = "text/csv; charset=utf-8"
    elif file_format == "pdf":
        content = export_pdf(report)
        mimetype = "application/pdf"
    else:
        abort(400)

    repo.mark_exported(report_id, file_format)
    headers = {"Content-Disposition": f"attachment; filename={report.file_name(file_format)}"}
    return Response(content, mimetype=mimetype, headers=headers)
