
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
from repositories.user_repository import UserRepository
from repositories.group_repository import GroupRepository
from repositories.membership_repository import MembershipRepository
from repositories.invitation_repository import InvitationRepository
from repositories.notification_repository import NotificationRepository
from models.bill_service import BillService

group_bp = Blueprint("group", __name__, url_prefix="/groups")


def _is_group_admin(membership_repo, group_id, user_id):
    """Check whether a user is an admin of a group."""
    return any(
        row["user_id"] == str(user_id) and row["role"] == "admin"
        for row in membership_repo.get_by_group(group_id)
    )


def _count_group_admins(membership_repo, group_id):
    return sum(
        1 for row in membership_repo.get_by_group(group_id)
        if row["role"] == "admin"
    )


@group_bp.route("/")
def index():
    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()
    invitation_repo = InvitationRepository()
    user_repo = UserRepository()

    memberships = membership_repo.get_by_user(user_id)
    groups = []

    for membership in memberships:
        group = group_repo.get_by_id(membership["group_id"])

        if group and group["status"] == "active":
            group["role"] = membership["role"]
            group["invitations"] = invitation_repo.get_by_group(
                group["group_id"]
            )

            group_members = membership_repo.get_by_group(
                group["group_id"]
            )

            members = []

            for member in group_members:
                user = user_repo.get_by_id(member["user_id"])

                if user:
                    members.append({
                        "membership_id": member["membership_id"],
                        "user_id": member["user_id"],
                        "full_name": user.get("full_name", "Unknown"),
                        "email": user.get("email", ""),
                        "role": member["role"],
                        "joined_at": member["joined_at"]
                    })

            group["members"] = members
            group["member_count"] = len(members)
            groups.append(group)

    return render_template("groups.html", groups=groups)


@group_bp.route("/create", methods=["POST"])
def create():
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
            name, description, currency, user_id, now
        )

        membership_repo.create(
            user_id, group_id, role="admin", joined_at=now
        )

        flash("Group created successfully!", "success")

    except ValueError as error:
        flash(str(error), "error")

    return redirect(url_for("group.index"))


@group_bp.route("/<int:group_id>/invite", methods=["POST"])
def invite(group_id):
    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()
    invitation_repo = InvitationRepository()

    group = group_repo.get_by_id(group_id)

    if group is None or group["status"] != "active":
        flash("Group not found.", "error")
        return redirect(url_for("group.index"))

    if not _is_group_admin(membership_repo, group_id, user_id):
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
    user_id = current_user_id()

    invitation_repo = InvitationRepository()
    membership_repo = MembershipRepository()

    invitation = invitation_repo.get_by_id(invitation_id)

    if invitation is None:
        flash("Invitation not found.", "error")
        return redirect(url_for("group.index"))

    group_id = invitation["group_id"]

    if not _is_group_admin(membership_repo, group_id, user_id):
        flash("Only group admins can revoke invitations.", "error")
        return redirect(url_for("group.index"))

    if invitation_repo.revoke(invitation_id):
        flash("Invitation revoked successfully.", "success")
    else:
        flash("This invitation cannot be revoked.", "error")

    return redirect(url_for("group.index"))


@group_bp.route("/<int:group_id>/rename", methods=["POST"])
def rename(group_id):
    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()

    group = group_repo.get_by_id(group_id)

    if group is None or group["status"] != "active":
        flash("Active group not found.", "error")
        return redirect(url_for("group.index"))

    if not _is_group_admin(membership_repo, group_id, user_id):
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
    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()

    group = group_repo.get_by_id(group_id)

    if group is None or group["status"] != "active":
        flash("Active group not found.", "error")
        return redirect(url_for("group.index"))

    if not _is_group_admin(membership_repo, group_id, user_id):
        flash("Only group admins can archive the group.", "error")
        return redirect(url_for("group.index"))

    group_repo.update(group_id, {"status": "archived"})
    flash("Group archived successfully.", "success")

    return redirect(url_for("group.index"))


@group_bp.route(
    "/<int:group_id>/members/<int:membership_id>/role",
    methods=["POST"]
)
def update_member_role(group_id, membership_id):
    user_id = current_user_id()

    membership_repo = MembershipRepository()
    group_repo = GroupRepository()

    group = group_repo.get_by_id(group_id)
    membership = membership_repo.get_by_id(membership_id)

    if group is None or group["status"] != "active":
        flash("Active group not found.", "error")
        return redirect(url_for("group.index"))

    if not _is_group_admin(membership_repo, group_id, user_id):
        flash("Only group admins can change member roles.", "error")
        return redirect(url_for("group.index"))

    if membership is None or membership["group_id"] != str(group_id):
        flash("Group member not found.", "error")
        return redirect(url_for("group.index"))

    new_role = request.form.get("role", "").strip()

    if new_role not in ("admin", "member"):
        flash("Invalid role selected.", "error")
        return redirect(url_for("group.index"))

    if membership["role"] == "admin" and new_role == "member":
        if _count_group_admins(membership_repo, group_id) <= 1:
            flash("A group must have at least one admin.", "error")
            return redirect(url_for("group.index"))

    membership_repo.update_role(membership_id, new_role)
    flash("Member role updated successfully.", "success")

    return redirect(url_for("group.index"))


@group_bp.route(
    "/<int:group_id>/members/<int:membership_id>/remove",
    methods=["POST"]
)
def remove_member(group_id, membership_id):
    user_id = current_user_id()

    membership_repo = MembershipRepository()
    group_repo = GroupRepository()

    group = group_repo.get_by_id(group_id)
    membership = membership_repo.get_by_id(membership_id)

    if group is None or group["status"] != "active":
        flash("Active group not found.", "error")
        return redirect(url_for("group.index"))

    if not _is_group_admin(membership_repo, group_id, user_id):
        flash("Only group admins can remove members.", "error")
        return redirect(url_for("group.index"))

    if membership is None or membership["group_id"] != str(group_id):
        flash("Group member not found.", "error")
        return redirect(url_for("group.index"))

    if membership["role"] == "admin":
        if _count_group_admins(membership_repo, group_id) <= 1:
            flash("You cannot remove the last admin.", "error")
            return redirect(url_for("group.index"))

    membership_repo.delete(membership_id)
    flash("Member removed from the group successfully.", "success")

    return redirect(url_for("group.index"))


@group_bp.route("/<int:group_id>/delete", methods=["POST"])
def delete_group(group_id):
    user_id = current_user_id()

    group_repo = GroupRepository()
    membership_repo = MembershipRepository()
    invitation_repo = InvitationRepository()

    group = group_repo.get_by_id(group_id)

    if group is None:
        flash("Group not found.", "error")
        return redirect(url_for("group.index"))

    if not _is_group_admin(membership_repo, group_id, user_id):
        flash("Only group admins can delete the group.", "error")
        return redirect(url_for("group.index"))

    # FR-07: never lose a debt silently.
    if BillService().has_unsettled_balances(group_id):
        flash(
            "This group still has unsettled balances. "
            "Settle them first, or archive the group instead.",
            "error"
        )
        return redirect(url_for("group.index"))

    # Remove related records before deleting the group itself.
    membership_repo.delete_by_group(group_id)
    invitation_repo.delete_by_group(group_id)
    group_repo.delete(group_id)

    flash("Group permanently deleted.", "success")
    return redirect(url_for("group.index"))


@group_bp.route("/join", methods=["POST"])
def join():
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
            user_id, group_id, role="member", joined_at=now
        )

        invitation_repo.mark_accepted(invitation["invitation_id"])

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
