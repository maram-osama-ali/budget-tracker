
"""Member 3 (FR-10): Notification management."""

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from core.session_helper import current_user_id
from repositories.notification_repository import NotificationRepository
from repositories.notification_preference_repository import (
    NotificationPreferenceRepository
)


notification_bp = Blueprint(
    "notification",
    __name__,
    url_prefix="/notifications"
)


NOTIFICATION_TYPES = {
    "new_bill": "New Bill",
    "invitation": "Group Invitations",
    "amount_owed": "Amount Owed",
    "settlement_request": "Settlement Requests",
    "settlement_confirmed": "Settlement Confirmations",
    "settlement_rejected": "Settlement Rejections",
    "budget_alert": "Budget Alerts"
}


@notification_bp.route("/")
def index():
    """Display notifications belonging to the current user."""

    user_id = current_user_id()
    notification_repo = NotificationRepository()

    notifications = notification_repo.get_by_user(user_id)
    unread_count = notification_repo.count_unread(user_id)

    return render_template(
        "notifications.html",
        notifications=notifications,
        unread_count=unread_count
    )


@notification_bp.route("/<int:notification_id>/read", methods=["POST"])
def mark_read(notification_id):
    """Mark one notification as read."""

    user_id = current_user_id()
    notification_repo = NotificationRepository()

    notification = notification_repo.get_by_id(notification_id)

    if notification is None or notification["user_id"] != str(user_id):
        flash("Notification not found.", "error")
        return redirect(url_for("notification.index"))

    if notification_repo.mark_as_read(notification_id):
        flash("Notification marked as read.", "success")
    else:
        flash("Could not update notification.", "error")

    return redirect(url_for("notification.index"))


@notification_bp.route("/read-all", methods=["POST"])
def mark_all_read():
    """Mark all notifications of the current user as read."""

    user_id = current_user_id()
    notification_repo = NotificationRepository()

    updated_count = notification_repo.mark_all_as_read(user_id)

    flash(
        f"{updated_count} notification(s) marked as read.",
        "success"
    )

    return redirect(url_for("notification.index"))


@notification_bp.route("/settings", methods=["GET", "POST"])
def settings():
    """Display and update notification preferences."""

    user_id = current_user_id()
    preference_repo = NotificationPreferenceRepository()

    if request.method == "POST":
        for notification_type in NOTIFICATION_TYPES:
            is_enabled = (
                request.form.get(notification_type) == "on"
            )

            preference_repo.set_preference(
                user_id,
                notification_type,
                is_enabled
            )

        flash("Notification preferences updated successfully.", "success")
        return redirect(url_for("notification.settings"))

    preferences = {
        notification_type: preference_repo.is_enabled(
            user_id,
            notification_type
        )
        for notification_type in NOTIFICATION_TYPES
    }

    return render_template(
        "notification_settings.html",
        notification_types=NOTIFICATION_TYPES,
        preferences=preferences
    )
