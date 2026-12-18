
from flask import Blueprint, flash, redirect, render_template, request, url_for

from repositories.repository_factory import RepositoryFactory
from services.balance_service import BalanceService
from models.settlement import Settlement
from core.session_helper import current_user_id


settlement_bp = Blueprint(
    "settlement",
    __name__,
    url_prefix="/settlements"
)


def _repo():
    return RepositoryFactory.get_repository("settlement")


def _membership_repo():
    return RepositoryFactory.get_repository("membership")


def _get_membership(group_id):
    """Get the current user's membership in a group."""

    user_id = str(current_user_id())

    memberships = _membership_repo().get_by_group(group_id)

    for membership in memberships:
        if membership["user_id"] == user_id:
            return membership

    return None


def _balance_service():
    return BalanceService(
        RepositoryFactory.get_repository("shared_bill"),
        RepositoryFactory.get_repository("bill_share"),
        _membership_repo(),
        _repo()
    )


@settlement_bp.route("/balances/<group_id>")
def balances(group_id):
    """Display group balances and suggested transfers."""

    if _get_membership(group_id) is None:
        flash("You are not a member of this group.", "error")
        return redirect(url_for("group.index"))

    try:
        service = _balance_service()

        balances_data = service.calculate_group_balances(group_id)
        transfers = service.get_suggested_transfers(group_id)

        return render_template(
            "settlements/balances.html",
            balances=balances_data,
            transfers=transfers,
            group_id=group_id
        )

    except (ValueError, FileNotFoundError) as error:
        flash(str(error), "error")
        return redirect(url_for("group.index"))


@settlement_bp.route("/<group_id>/settle", methods=["GET", "POST"])
def settle(group_id):
    """Create a settlement request."""

    membership = _get_membership(group_id)

    if membership is None:
        flash("You are not a member of this group.", "error")
        return redirect(url_for("group.index"))

    members = _membership_repo().get_by_group(group_id)

    if request.method == "POST":
        try:
            new_settlement = Settlement(
                settlement_id="",
                group_id=group_id,
                payer_id=membership["membership_id"],
                payee_id=request.form.get("payee_id"),
                amount=request.form.get("amount"),
                settlement_date=request.form.get("settlement_date"),
                note=request.form.get("note", "")
            )

            new_settlement.validate()

            payee_exists = False

            for member in members:
                if member["membership_id"] == new_settlement.payee_id:
                    payee_exists = True
                    break

            if not payee_exists:
                raise ValueError("Please select a valid group member.")

            _repo().add(new_settlement)

            flash("Settlement request created.", "success")

            return redirect(
                url_for("settlement.balances", group_id=group_id)
            )

        except ValueError as error:
            flash(str(error), "error")

    return render_template(
        "settlements/form.html",
        group_id=group_id,
        membership=membership,
        members=members
    )


@settlement_bp.route("/<settlement_id>/confirm", methods=["POST"])
def confirm(settlement_id):
    """Allow the receiving member to confirm a settlement."""

    settlement = _repo().get_by_id(settlement_id)

    if settlement is None:
        flash("Settlement not found.", "error")
        return redirect(url_for("group.index"))

    membership = _get_membership(settlement.group_id)

    if membership is None or str(membership["membership_id"]) != str(settlement.payee_id):
        flash("You cannot confirm this settlement.", "error")
        return redirect(url_for("group.index"))

    if _repo().confirm(settlement_id):
        flash("Settlement confirmed.", "success")
    else:
        flash("Settlement could not be confirmed.", "error")

    return redirect(
        url_for("settlement.balances", group_id=settlement.group_id)
    )


@settlement_bp.route("/<settlement_id>/reject", methods=["POST"])
def reject(settlement_id):
    """Allow the receiving member to reject a settlement."""

    settlement = _repo().get_by_id(settlement_id)

    if settlement is None:
        flash("Settlement not found.", "error")
        return redirect(url_for("group.index"))

    membership = _get_membership(settlement.group_id)

    if membership is None or str(membership["membership_id"]) != str(settlement.payee_id):
        flash("You cannot reject this settlement.", "error")
        return redirect(url_for("group.index"))

    reason = request.form.get("reject_reason", "")

    try:
        if _repo().reject(settlement_id, reason):
            flash("Settlement rejected.", "success")
        else:
            flash("Settlement could not be rejected.", "error")

    except ValueError as error:
        flash(str(error), "error")

    return redirect(
        url_for("settlement.balances", group_id=settlement.group_id)
    )
