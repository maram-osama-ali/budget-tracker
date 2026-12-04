
"""Member 3 (FR-07, FR-08): Group management."""

from datetime import datetime

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from core.session_helper import current_user_id
from repositories.group_repository import GroupRepository
from repositories.membership_repository import MembershipRepository
from repositories.invitation_repository import InvitationRepository
from repositories.notification_repository import NotificationRepository

group_bp = Blueprint("group", __name__, url_prefix="/groups")


@group_bp.route("/")
def index():
    """Display all groups belonging to the current user."""

    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()
    invitation_repo = InvitationRepository()

    memberships = membership_repo.get_by_user(user_id)

    groups = []

    for membership in memberships:
        group = group_repo.get_by_id(membership["group_id"])

        if group and group["status"] == "active":
            group["role"] = membership["role"]
            group["invitations"] = invitation_repo.get_by_group(
                group["group_id"]
            )
            groups.append(group)

    return render_template("groups.html", groups=groups)


@group_bp.route("/create", methods=["POST"])
def create():
    """Create a group and make its creator an admin."""

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    currency = request.form.get("currency", "").strip().upper()

    if not name or not currency:
        flash("Group name and currency are required.", "error")
        return redirect(url_for("group.index"))

    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()

    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        group_id = group_repo.create(
            name,
            description,
            currency,
            user_id,
            now
        )

        membership_repo.create(
            user_id,
            group_id,
            role="admin",
            joined_at=now
        )

        flash("Group created successfully!", "success")

    except ValueError as error:
        flash(str(error), "error")

    return redirect(url_for("group.index"))


@group_bp.route("/<int:group_id>/invite", methods=["POST"])
def invite(group_id):
    """Create an invitation for a group. Only admins can invite."""

    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()
    invitation_repo = InvitationRepository()

    group = group_repo.get_by_id(group_id)

    if group is None or group["status"] != "active":
        flash("Group not found.", "error")
        return redirect(url_for("group.index"))

    memberships = membership_repo.get_by_group(group_id)

    is_admin = any(
        membership["user_id"] == str(user_id)
        and membership["role"] == "admin"
        for membership in memberships
    )

    if not is_admin:
        flash("Only group admins can invite members.", "error")
        return redirect(url_for("group.index"))

    email = request.form.get("email", "").strip()

    try:
        invitation = invitation_repo.create(
            group_id=group_id,
            invited_by=user_id,
            email=email or None
        )

        flash(
            f"Invitation created! Code: {invitation['code']}",
            "success"
        )

    except ValueError as error:
        flash(str(error), "error")

    return redirect(url_for("group.index"))


@group_bp.route(
    "/invitations/<int:invitation_id>/revoke",
    methods=["POST"]
)
def revoke_invitation(invitation_id):
    """Revoke a pending invitation. Only group admins can do this."""

    user_id = current_user_id()

    invitation_repo = InvitationRepository()
    membership_repo = MembershipRepository()

    invitation = invitation_repo.get_by_id(invitation_id)

    if invitation is None:
        flash("Invitation not found.", "error")
        return redirect(url_for("group.index"))

    memberships = membership_repo.get_by_group(
        invitation["group_id"]
    )

    is_admin = any(
        membership["user_id"] == str(user_id)
        and membership["role"] == "admin"
        for membership in memberships
    )

    if not is_admin:
        flash("Only group admins can revoke invitations.", "error")
        return redirect(url_for("group.index"))

    if invitation_repo.revoke(invitation_id):
        flash("Invitation revoked successfully.", "success")
    else:
        flash("This invitation cannot be revoked.", "error")

    return redirect(url_for("group.index"))


@group_bp.route("/<int:group_id>/rename", methods=["POST"])
def rename(group_id):
    """Rename a group. Only admins can do this."""

    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()

    group = group_repo.get_by_id(group_id)

    if group is None or group["status"] != "active":
        flash("Active group not found.", "error")
        return redirect(url_for("group.index"))

    memberships = membership_repo.get_by_group(group_id)

    is_admin = any(
        m["user_id"] == str(user_id) and m["role"] == "admin"
        for m in memberships
    )

    if not is_admin:
        flash("Only group admins can rename the group.", "error")
        return redirect(url_for("group.index"))

    new_name = request.form.get("name", "").strip()

    if not new_name:
        flash("Group name cannot be empty.", "error")
        return redirect(url_for("group.index"))

    group_repo.update(group_id, {"name": new_name})

    flash("Group renamed successfully!", "success")

    return redirect(url_for("group.index"))



@group_bp.route("/<int:group_id>/archive", methods=["POST"])
def archive(group_id):
    """Archive a group. Only admins can do this."""

    user_id = current_user_id()
    group_repo = GroupRepository()
    membership_repo = MembershipRepository()

    group = group_repo.get_by_id(group_id)

    if group is None or group["status"] != "active":
        flash("Active group not found.", "error")
        return redirect(url_for("group.index"))

    memberships = membership_repo.get_by_group(group_id)

    is_admin = any(
        m["user_id"] == str(user_id) and m["role"] == "admin"
        for m in memberships
    )

    if not is_admin:
        flash("Only group admins can archive the group.", "error")
        return redirect(url_for("group.index"))

    group_repo.update(group_id, {"status": "archived"})
    flash("Group archived successfully.", "success")

    return redirect(url_for("group.index"))


@group_bp.route("/join", methods=["POST"])
def join():
    """Join a group using a valid invitation code."""

    user_id = current_user_id()
    code = request.form.get("code", "").strip().upper()

    if not code:
        flash("Please enter an invitation code.", "error")
        return redirect(url_for("group.index"))

    invitation_repo = InvitationRepository()
    group_repo = GroupRepository()
    membership_repo = MembershipRepository()
    notification_repo = NotificationRepository()

    if not invitation_repo.is_valid(code):
        flash("Invalid, expired, or revoked invitation code.", "error")
        return redirect(url_for("group.index"))

    invitation = invitation_repo.get_by_code(code)
    group_id = invitation["group_id"]

    group = group_repo.get_by_id(group_id)

    if group is None or group["status"] != "active":
        flash("This group is no longer available.", "error")
        return redirect(url_for("group.index"))

    if membership_repo.is_member(user_id, group_id):
        flash("You are already a member of this group.", "error")
        return redirect(url_for("group.index"))

    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        membership_repo.create(
            user_id,
            group_id,
            role="member",
            joined_at=now
        )

        invitation_repo.mark_accepted(
            invitation["invitation_id"]
        )

        # Notify the group creator (admin).
        admin_id = group["created_by"]

        notification_repo.create(
            user_id=admin_id,
            notification_type="invitation",
            message=f"A new member joined your group: {group['name']}",
            ref_type="group",
            ref_id=group_id
        )

        flash(f"You joined {group['name']} successfully!", "success")

    except ValueError as error:
        flash(str(error), "error")

    return redirect(url_for("group.index"))
