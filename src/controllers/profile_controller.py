
"""Member 1 (FR-03): Profile Management and Bonus FR-23."""

import os
import re
import json
import bcrypt

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
)

from werkzeug.utils import secure_filename
from repositories.repository_factory import RepositoryFactory
import config


profile_bp = Blueprint("profile", __name__, url_prefix="/profile")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

CURRENCIES = ["EGP", "USD", "EUR"]

NOTIFICATION_TYPES = [
    "shared_bills",
    "invitations",
    "unpaid_amounts",
    "settlements",
    "budget_alerts"
]


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@profile_bp.route("/", methods=["GET", "POST"])
def index():

    if not session.get("user_id"):
        flash("Please login first.", "error")
        return redirect(url_for("auth.login"))

    user_repo = RepositoryFactory.get_repository("user")
    user = user_repo.get_by_id(session["user_id"])

    if not user:
        session.clear()
        return redirect(url_for("auth.login"))

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        new_email = request.form.get("email", "").strip().lower()
        current_password = request.form.get("current_password", "")
        currency = request.form.get("currency", "")
        budget_month_start = request.form.get("budget_month_start", "")

        if not full_name or not new_email:
            flash("Name and email are required.", "error")
            return redirect(url_for("profile.index"))

        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", new_email):
            flash("Please enter a valid email.", "error")
            return redirect(url_for("profile.index"))

        if currency not in CURRENCIES:
            flash("Invalid currency.", "error")
            return redirect(url_for("profile.index"))

        if not budget_month_start.isdigit():
            flash("Invalid budget month start day.", "error")
            return redirect(url_for("profile.index"))

        budget_month_start = int(budget_month_start)

        if budget_month_start < 1 or budget_month_start > 28:
            flash("Budget month start day must be between 1 and 28.", "error")
            return redirect(url_for("profile.index"))

        changes = {
            "full_name": full_name,
            "currency": currency,
            "budget_month_start": budget_month_start
        }

        # Changing email requires the current password.
        if new_email != user["email"].lower():

            if not current_password:
                flash("Enter your current password to change your email.", "error")
                return redirect(url_for("profile.index"))

            password_matches = bcrypt.checkpw(
                current_password.encode("utf-8"),
                user["password_hash"].encode("utf-8")
            )

            if not password_matches:
                flash("Incorrect current password.", "error")
                return redirect(url_for("profile.index"))

            existing_user = user_repo.get_by_email(new_email)

            if existing_user:
                flash("This email is already registered.", "error")
                return redirect(url_for("profile.index"))

            changes["email"] = new_email

        # Save notification preferences.
        notification_prefs = {}

        for notification_type in NOTIFICATION_TYPES:
            notification_prefs[notification_type] = {
                "in_app": request.form.get(
                    notification_type + "_in_app"
                ) == "on",
                "email": request.form.get(
                    notification_type + "_email"
                ) == "on"
            }

        changes["notification_prefs"] = json.dumps(notification_prefs)

        # Remove profile picture if requested.
        avatar = request.files.get("avatar")

        if (
            request.form.get("remove_avatar") == "yes"
            and not (avatar and avatar.filename)
        ):

            avatar_path = user.get("avatar_path", "")

            if avatar_path:
                old_filename = os.path.basename(avatar_path)
                old_file_path = os.path.join(
                    config.UPLOAD_FOLDER, old_filename
                )

                if os.path.exists(old_file_path):
                    os.remove(old_file_path)

                changes["avatar_path"] = ""

        # Upload profile picture if provided.
        if avatar and avatar.filename:

            if not allowed_file(avatar.filename):
                flash("Invalid image format.", "error")
                return redirect(url_for("profile.index"))

            filename = secure_filename(avatar.filename)
            extension = filename.rsplit(".", 1)[1].lower()

            new_filename = (
                "user_" + str(user["user_id"]) + "_avatar." + extension
            )

            os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)

            avatar.save(
                os.path.join(config.UPLOAD_FOLDER, new_filename)
            )

            changes["avatar_path"] = "uploads/" + new_filename

        user_repo.update(user["user_id"], changes)

        session["full_name"] = full_name

        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile.index"))

    # Load notification preferences.
    notification_prefs = {}

    saved_preferences = user.get("notification_prefs", "{}")

    if saved_preferences:
        try:
            notification_prefs = json.loads(saved_preferences)
        except (json.JSONDecodeError, TypeError):
            notification_prefs = {}

    return render_template(
        "profile.html",
        user=user,
        notification_prefs=notification_prefs
    )


# Bonus FR-23: Change Password
@profile_bp.route("/change-password", methods=["GET", "POST"])
def change_password():

    if not session.get("user_id"):
        flash("Please login first.", "error")
        return redirect(url_for("auth.login"))

    user_repo = RepositoryFactory.get_repository("user")
    user = user_repo.get_by_id(session["user_id"])

    if not user:
        session.clear()
        return redirect(url_for("auth.login"))

    if request.method == "POST":

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        password_matches = bcrypt.checkpw(
            current_password.encode("utf-8"),
            user["password_hash"].encode("utf-8")
        )

        if not password_matches:
            flash("Current password is incorrect.", "error")
            return render_template("change_password.html")

        if (
            len(new_password) < 8
            or not re.search(r"[A-Za-z]", new_password)
            or not re.search(r"\d", new_password)
        ):
            flash(
                "New password must be at least 8 characters and contain a letter and a number.",
                "error"
            )
            return render_template("change_password.html")

        if new_password != confirm_password:
            flash("New passwords do not match.", "error")
            return render_template("change_password.html")

        if new_password == current_password:
            flash("New password must be different from the current password.", "error")
            return render_template("change_password.html")

        new_password_hash = bcrypt.hashpw(
            new_password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        user_repo.update(user["user_id"], {
            "password_hash": new_password_hash
        })

        flash("Password changed successfully.", "success")
        return redirect(url_for("profile.index"))

    return render_template("change_password.html")


