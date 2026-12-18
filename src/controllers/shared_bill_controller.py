"""Member 3 (FR-09, FR-18, FR-26): shared bills inside a group."""
from datetime import date

from flask import (
    Blueprint, abort, flash, redirect, render_template, request, url_for,
)

from core.session_helper import current_user_id
from models.bill_comment import BillComment
from models.bill_service import BillService
from models.split_calculator import SplitCalculator
from repositories.repository_factory import RepositoryFactory

bill_bp = Blueprint("bill", __name__, url_prefix="/groups/<int:group_id>/bills")

get_repo = RepositoryFactory.get_repository
calculator = SplitCalculator()


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _load_group(group_id):
    """Return (group, my_membership). Anyone who is not a member gets a 404 (NFR-2)."""
    group = get_repo("group").get_by_id(group_id)
    if group is None:
        abort(404)
    mine = next(
        (m for m in get_repo("membership").get_by_user(current_user_id())
         if m["group_id"] == str(group_id)),
        None,
    )
    if mine is None:
        abort(404)
    return group, mine


def _members(group_id):
    """Members of the group with their names, for the forms and the tables."""
    users = get_repo("user")
    result = []
    for membership in get_repo("membership").get_by_group(group_id):
        user = users.get_by_id(membership["user_id"]) or {}
        result.append({
            "membership_id": int(membership["membership_id"]),
            "user_id": membership["user_id"],
            "role": membership["role"],
            "name": user.get("full_name", "Unknown"),
        })
    return result


def _name_of(members, membership_id):
    for member in members:
        if member["membership_id"] == membership_id:
            return member["name"]
    return "Former member"


def _default_categories():
    return [c for c in get_repo("category").get_for_user(current_user_id())
            if c.is_default]


def _can_manage(group, mine, bill, members):
    """Admins and the member who paid may change or delete a bill."""
    if mine["role"] == "admin":
        return True
    payer = next((m for m in members if m["membership_id"] == bill.paid_by), None)
    return payer is not None and payer["user_id"] == str(current_user_id())


def _read_form(members):
    """Pull the bill form into plain values. Validation happens in BillService."""
    form = request.form
    participants, values = [], []
    for member in members:
        mid = member["membership_id"]
        if form.get(f"include_{mid}"):
            participants.append(mid)
            values.append(form.get(f"value_{mid}", ""))
    method = form.get("split_method", "")
    return {
        "title": form.get("title", ""),
        "total": form.get("total_amount", ""),
        "bill_date": form.get("bill_date", ""),
        "category_id": form.get("category_id", ""),
        "paid_by": form.get("paid_by", ""),
        "split_method": method,
        "note": form.get("note", ""),
        "participants": participants,
        "values": values if method != "equal" else None,
    }, form


def _render_form(group, members, title, editing, form_data, status=200):
    return render_template(
        "bills/form.html", group=group, members=members, title=title,
        editing=editing, form=form_data, categories=_default_categories(),
        methods=calculator.labels(),
    ), status


def _blank_form(members, mine):
    return {
        "title": "", "total_amount": "", "category_id": "",
        "bill_date": date.today().isoformat(), "split_method": "equal",
        "paid_by": str(mine["membership_id"]), "note": "",
        "included": {m["membership_id"] for m in members}, "values": {},
    }


def _form_from_post(raw, members):
    """Keep what the person typed so the form is not emptied after an error."""
    included = {m["membership_id"] for m in members if raw.get(f"include_{m['membership_id']}")}
    values = {m["membership_id"]: raw.get(f"value_{m['membership_id']}", "")
              for m in members}
    return {
        "title": raw.get("title", ""), "total_amount": raw.get("total_amount", ""),
        "category_id": raw.get("category_id", ""), "bill_date": raw.get("bill_date", ""),
        "split_method": raw.get("split_method", "equal"), "paid_by": raw.get("paid_by", ""),
        "note": raw.get("note", ""), "included": included, "values": values,
    }


# ----------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------
@bill_bp.route("/")
def index(group_id):
    group, mine = _load_group(group_id)
    members = _members(group_id)
    my_id = int(mine["membership_id"])
    shares = get_repo("bill_share")

    rows = []
    for bill in get_repo("shared_bill").get_by_group(group_id):
        my_share = next((s for s in shares.get_by_bill(bill.bill_id)
                         if s.member_id == my_id), None)
        rows.append({
            "bill": bill,
            "payer": _name_of(members, bill.paid_by),
            "my_share": my_share.amount_owed if my_share else None,
            "method": calculator.labels().get(bill.split_method, bill.split_method),
        })
    return render_template("bills/list.html", group=group, rows=rows)


@bill_bp.route("/add", methods=["GET", "POST"])
def add(group_id):
    group, mine = _load_group(group_id)
    if group["status"] != "active":
        flash("This group is archived. You cannot add bills to it.", "error")
        return redirect(url_for("bill.index", group_id=group_id))
    members = _members(group_id)

    if request.method == "POST":
        data, raw = _read_form(members)
        try:
            bill_id = BillService().record_bill(
                group_id, current_user_id(), **data)
        except ValueError as error:
            flash(str(error), "error")
            return _render_form(group, members, "Add shared bill", False,
                                _form_from_post(raw, members), 400)
        flash("Shared bill added. Each share is now in the participants' expenses.", "success")
        return redirect(url_for("bill.view", group_id=group_id, bill_id=bill_id))

    return _render_form(group, members, "Add shared bill", False,
                        _blank_form(members, mine))


@bill_bp.route("/<int:bill_id>")
def view(group_id, bill_id):
    group, mine = _load_group(group_id)
    bill = get_repo("shared_bill").get_by_id(bill_id)
    if bill is None or bill.group_id != group_id:
        abort(404)
    members = _members(group_id)
    users = get_repo("user")

    shares = [{
        "name": _name_of(members, s.member_id),
        "share": s,
    } for s in get_repo("bill_share").get_by_bill(bill_id)]

    comments = []
    for comment in get_repo("bill_comment").get_by_bill(bill_id):
        author = users.get_by_id(comment.user_id) or {}
        comments.append({
            "comment": comment,
            "author": author.get("full_name", "Unknown"),
            "can_delete": (str(comment.user_id) == str(current_user_id())
                           or mine["role"] == "admin"),
        })

    category = get_repo("category").get_by_id(bill.category_id) if bill.category_id else None
    return render_template(
        "bills/view.html", group=group, bill=bill, shares=shares,
        payer=_name_of(members, bill.paid_by),
        category=category.name if category else "—",
        method=calculator.labels().get(bill.split_method, bill.split_method),
        comments=comments, can_manage=_can_manage(group, mine, bill, members),
    )


@bill_bp.route("/<int:bill_id>/edit", methods=["GET", "POST"])
def edit(group_id, bill_id):
    group, mine = _load_group(group_id)
    bill = get_repo("shared_bill").get_by_id(bill_id)
    if bill is None or bill.group_id != group_id:
        abort(404)
    members = _members(group_id)

    if not _can_manage(group, mine, bill, members):
        flash("Only a group admin or the member who paid can edit this bill.", "error")
        return redirect(url_for("bill.view", group_id=group_id, bill_id=bill_id))
    if group["status"] != "active":
        flash("This group is archived. Its bills cannot be changed.", "error")
        return redirect(url_for("bill.view", group_id=group_id, bill_id=bill_id))

    if request.method == "POST":
        data, raw = _read_form(members)
        try:
            BillService().update_bill(bill_id, group_id, current_user_id(), **data)
        except ValueError as error:
            flash(str(error), "error")
            return _render_form(group, members, "Edit shared bill", True,
                                _form_from_post(raw, members), 400)
        flash("Shared bill updated.", "success")
        return redirect(url_for("bill.view", group_id=group_id, bill_id=bill_id))

    shares = get_repo("bill_share").get_by_bill(bill_id)
    form = {
        "title": bill.title, "total_amount": f"{bill.total_amount:.2f}",
        "category_id": str(bill.category_id or ""), "bill_date": bill.bill_date,
        "split_method": bill.split_method, "paid_by": str(bill.paid_by),
        "note": bill.note,
        "included": {s.member_id for s in shares},
        "values": {s.member_id: (s.share_value or "") for s in shares},
    }
    return _render_form(group, members, "Edit shared bill", True, form)


@bill_bp.route("/<int:bill_id>/delete", methods=["POST"])
def delete(group_id, bill_id):
    group, mine = _load_group(group_id)
    bill = get_repo("shared_bill").get_by_id(bill_id)
    if bill is None or bill.group_id != group_id:
        abort(404)
    if not _can_manage(group, mine, bill, _members(group_id)):
        flash("Only a group admin or the member who paid can delete this bill.", "error")
        return redirect(url_for("bill.view", group_id=group_id, bill_id=bill_id))

    BillService().delete_bill(bill_id, group_id)
    flash("Shared bill deleted. The shares were removed from the expenses.", "success")
    return redirect(url_for("bill.index", group_id=group_id))


# ----------------------------------------------------------------------
# Comments (FR-26, bonus)
# ----------------------------------------------------------------------
@bill_bp.route("/<int:bill_id>/comments", methods=["POST"])
def add_comment(group_id, bill_id):
    _load_group(group_id)
    bill = get_repo("shared_bill").get_by_id(bill_id)
    if bill is None or bill.group_id != group_id:
        abort(404)
    try:
        get_repo("bill_comment").add(bill_id, current_user_id(),
                                     request.form.get("body", ""))
        flash("Comment added.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("bill.view", group_id=group_id, bill_id=bill_id))


@bill_bp.route("/<int:bill_id>/comments/<int:comment_id>/delete", methods=["POST"])
def delete_comment(group_id, bill_id, comment_id):
    group, mine = _load_group(group_id)
    repo = get_repo("bill_comment")
    comment = repo.get_by_id(comment_id)
    if comment is None or comment.bill_id != bill_id:
        abort(404)
    bill = get_repo("shared_bill").get_by_id(bill_id)
    if bill is None or bill.group_id != group_id:
        abort(404)
    if str(comment.user_id) != str(current_user_id()) and mine["role"] != "admin":
        flash("You can only delete your own comments.", "error")
    else:
        repo.delete(comment_id)
        flash("Comment deleted.", "success")
    return redirect(url_for("bill.view", group_id=group_id, bill_id=bill_id))
