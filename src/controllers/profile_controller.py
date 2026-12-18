
"""Member 1 (FR-03): Profile Management, Bonus FR-23 and FR-24."""

import os
import re
import json
import csv
import io
import bcrypt

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    Response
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


# Bonus FR-24: Export My Data as CSV
@profile_bp.route("/export-data")
def export_data():

    user_id = session.get("user_id")

    if not user_id:
        flash("Please login first.", "error")
        return redirect(url_for("auth.login"))

    user_id = str(user_id)

    # Get repositories.
    user_repo = RepositoryFactory.get_repository("user")
    expense_repo = RepositoryFactory.get_repository("expense")
    income_repo = RepositoryFactory.get_repository("income")
    category_repo = RepositoryFactory.get_repository("category")
    membership_repo = RepositoryFactory.get_repository("membership")
    group_repo = RepositoryFactory.get_repository("group")
    settlement_repo = RepositoryFactory.get_repository("settlement")
    notification_repo = RepositoryFactory.get_repository("notification")
    preference_repo = RepositoryFactory.get_repository("notification_preference")
    invitation_repo = RepositoryFactory.get_repository("invitation")

    user = user_repo.get_by_id(user_id)

    if not user:
        session.clear()
        return redirect(url_for("auth.login"))

    records = []

    # 1. Account information.
    # Password and security fields are intentionally excluded.
    allowed_user_fields = [
        "user_id",
        "full_name",
        "email",
        "currency",
        "avatar_path",
        "budget_month_start",
        "notification_prefs",
        "created_at"
    ]

    account_data = {
        key: user.get(key, "")
        for key in allowed_user_fields
        if key in user
    }

    records.append({
        "record_type": "account",
        **account_data
    })

    # 2. Expenses, including temporarily deleted expenses.
    expenses = expense_repo.get_by_user(
        user_id,
        include_deleted=True
    )

    for expense in expenses:
        records.append({
            "record_type": "expense",
            "expense_id": expense.id,
            "user_id": expense.user_id,
            "category_id": expense.category_id,
            "title": expense.title,
            "amount": expense.amount,
            "expense_date": expense.expense_date,
            "payment_method": expense.payment_method,
            "note": expense.note,
            "rule_id": expense.rule_id,
            "share_id": expense.share_id,
            "is_deleted": expense.is_deleted,
            "deleted_at": expense.deleted_at,
            "created_at": expense.created_at,
            "updated_at": expense.updated_at
        })

    # 3. Income.
    incomes = income_repo.get_by_user(int(user_id))

    for income in incomes:
        records.append({
            "record_type": "income",
            **income.to_dict()
        })

    # 4. Categories belonging to the user or default categories.
    categories = category_repo.get_for_user(int(user_id))

    for category in categories:
        records.append({
            "record_type": "category",
            **category.to_dict()
        })

    # 5. User memberships.
    memberships = membership_repo.get_by_user(user_id)

    # Keep membership IDs separated by group.
    membership_ids_by_group = {}
    group_ids = set()

    for membership in memberships:
        group_id = str(membership["group_id"])
        membership_id = str(membership["membership_id"])

        if group_id not in membership_ids_by_group:
            membership_ids_by_group[group_id] = set()

        membership_ids_by_group[group_id].add(membership_id)
        group_ids.add(group_id)

        records.append({
            "record_type": "membership",
            **membership
        })

    # Include groups created by the user.
    created_groups = group_repo.get_by_creator(user_id)

    for group in created_groups:
        group_ids.add(str(group["group_id"]))

    # 6. Group information and invitations created by the user.
    for group_id in group_ids:

        group = group_repo.get_by_id(group_id)

        if group:
            records.append({
                "record_type": "group",
                "group_id": group.get("group_id", ""),
                "name": group.get("name", ""),
                "description": group.get("description", ""),
                "currency": group.get("currency", ""),
                "status": group.get("status", ""),
                "created_at": group.get("created_at", "")
            })

        invitations = invitation_repo.get_by_group(group_id)

        for invitation in invitations:

            if str(invitation["invited_by"]) == user_id:
                records.append({
                    "record_type": "invitation",
                    "invitation_id": invitation["invitation_id"],
                    "group_id": invitation["group_id"],
                    "invited_by": invitation["invited_by"],
                    "status": invitation["status"],
                    "expires_at": invitation["expires_at"],
                    "created_at": invitation["created_at"]
                })

        # 7. Only settlements involving this user's membership in this group.
        settlements = settlement_repo.get_by_group(group_id)

        current_group_membership_ids = membership_ids_by_group.get(
            group_id, set()
        )

        for settlement in settlements:

            if (
                str(settlement.payer_id) in current_group_membership_ids
                or str(settlement.payee_id) in current_group_membership_ids
            ):
                settlement_data = settlement.to_dict()

                # Exclude free-text fields that could contain other people's data.
                settlement_data.pop("note", None)
                settlement_data.pop("reject_reason", None)

                records.append({
                    "record_type": "settlement",
                    **settlement_data
                })

    # 8. User notifications.
    notifications = notification_repo.get_by_user(user_id)

    for notification in notifications:
        records.append({
            "record_type": "notification",
            "notification_id": notification.get("notification_id", ""),
            "user_id": notification.get("user_id", ""),
            "type": notification.get("type", ""),
            "ref_type": notification.get("ref_type", ""),
            "ref_id": notification.get("ref_id", ""),
            "is_read": notification.get("is_read", ""),
            "created_at": notification.get("created_at", "")
        })

    # 9. Notification preferences.
    preferences = preference_repo.get_by_user(user_id)

    for preference in preferences:

        enabled_value = str(
            preference.get("is_enabled", "")
        ).strip().lower()

        records.append({
            "record_type": "notification_preference",
            "preference_id": preference.get("preference_id", ""),
            "user_id": preference.get("user_id", ""),
            "notification_type": preference.get("type", ""),
            "is_enabled": (
                "True" if enabled_value == "true"
                else "False" if enabled_value == "false"
                else ""
            )
        })

    # Create one CSV containing all exported records.
    fieldnames = ["record_type"]

    for record in records:
        for field in record:
            if field not in fieldnames:
                fieldnames.append(field)

    output = io.StringIO()

    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
        extrasaction="ignore"
    )

    writer.writeheader()
    writer.writerows(records)

    response = Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv"
    )

    response.headers["Content-Disposition"] = (
        "attachment; filename=bridgebudget_my_data.csv"
    )

    return response

