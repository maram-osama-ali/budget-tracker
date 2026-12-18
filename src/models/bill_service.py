"""FR-09 / FR-18 business rules for shared bills.

One place that records, changes and deletes a bill together with everything that
depends on it (SD-3 of the design document):

* the bill and one ``bill_share`` per participant,
* each share as a personal expense of that participant (``share_id`` set),
* a ``new_bill`` notification for the other participants.

Everything is validated and split *before* the first row is written, so an
invalid bill saves nothing (NFR-3). If a write still fails half way, the rows
already written are rolled back.
"""
import logging
from decimal import Decimal

from models.shared_bill import SharedBill
from models.split_calculator import SplitCalculator
from repositories.repository_factory import RepositoryFactory

log = logging.getLogger(__name__)

GENERATED_PAYMENT_METHOD = "other"


class BillService:
    def __init__(self):
        get = RepositoryFactory.get_repository
        self.bills = get("shared_bill")
        self.shares = get("bill_share")
        self.groups = get("group")
        self.memberships = get("membership")
        self.categories = get("category")
        self.expenses = get("expense")
        self.users = get("user")
        self.notifications = get("notification")
        self.calculator = SplitCalculator()

    # ------------------------------------------------------------------
    # Record (FR-09)
    # ------------------------------------------------------------------
    def record_bill(self, group_id, recorded_by, title, total, bill_date,
                    category_id, paid_by, split_method, participants,
                    values=None, note=""):
        """Validate, split and save a bill. Returns the new bill id.

        Raises ``ValueError`` with a readable message when anything is invalid;
        in that case nothing is saved.
        """
        data = self._prepare(group_id, title, total, bill_date, category_id,
                             paid_by, split_method, participants, values, note)
        group = data["group"]

        bill_id = self.bills.add(
            group_id, data["paid_by"], data["category_id"], data["title"],
            data["total"], bill_date, split_method, data["note"],
        )
        expense_ids = []
        try:
            share_ids = self.shares.add_many(bill_id, data["parts"])
            for share_id, part in zip(share_ids, data["parts"]):
                user_id = data["members"][part["member_id"]]["user_id"]
                expense_ids.append(self._add_expense(
                    user_id, share_id, part["amount_owed"], data, group))
        except Exception:
            self._rollback(bill_id, expense_ids)
            raise

        self._notify(data, group, recorded_by, bill_id, "added")
        return bill_id

    # ------------------------------------------------------------------
    # Edit
    # ------------------------------------------------------------------
    def update_bill(self, bill_id, group_id, edited_by, title, total, bill_date,
                    category_id, paid_by, split_method, participants,
                    values=None, note=""):
        bill = self.bills.get_by_id(bill_id)
        if bill is None or bill.group_id != int(group_id):
            raise ValueError("Bill not found.")

        data = self._prepare(group_id, title, total, bill_date, category_id,
                             paid_by, split_method, participants, values, note)
        group = data["group"]

        old = {s.member_id: s for s in self.shares.get_by_bill(bill_id)}
        new = {p["member_id"]: p for p in data["parts"]}

        for member_id, share in old.items():
            user_id = data["members"][member_id]["user_id"] if member_id in data["members"] \
                else self._user_of_membership(member_id)
            expense = self._expense_for_share(user_id, share.share_id)
            if member_id in new:
                part = new[member_id]
                self.shares.update(share.share_id, part["share_value"], part["amount_owed"])
                if expense:
                    self.expenses.update(expense.id, self._expense_fields(
                        part["amount_owed"], data, group))
            else:
                self.shares.delete(share.share_id)
                if expense:
                    self.expenses.soft_delete(expense.id)
                    self.expenses.update(expense.id, {"share_id": ""})

        added = [p for m, p in new.items() if m not in old]
        if added:
            share_ids = self.shares.add_many(bill_id, added)
            for share_id, part in zip(share_ids, added):
                user_id = data["members"][part["member_id"]]["user_id"]
                self._add_expense(user_id, share_id, part["amount_owed"], data, group)

        self.bills.update(bill_id, {
            "paid_by": data["paid_by"],
            "category_id": data["category_id"],
            "title": data["title"],
            "total_amount": f"{data['total']:.2f}",
            "bill_date": bill_date,
            "split_method": split_method,
            "note": data["note"],
        })
        self._notify(data, group, edited_by, bill_id, "updated")

    # ------------------------------------------------------------------
    # Delete
    # ------------------------------------------------------------------
    def delete_bill(self, bill_id, group_id):
        """Soft-delete a bill and the personal expenses generated from it."""
        bill = self.bills.get_by_id(bill_id)
        if bill is None or bill.group_id != int(group_id):
            raise ValueError("Bill not found.")
        for share in self.shares.get_by_bill(bill_id):
            expense = self._expense_for_share(
                self._user_of_membership(share.member_id), share.share_id)
            if expense:
                self.expenses.soft_delete(expense.id)
        self.bills.delete(bill_id)

    # ------------------------------------------------------------------
    # Balances (NFR-3)
    # ------------------------------------------------------------------
    def net_balances(self, group_id):
        """Net balance of every member from the bills only: paid minus owed.

        Positive = the group owes the member, negative = the member owes the
        group. Settlements (FR-15) are added by Member 1's balance calculator;
        this method is the bills part and is what NFR-3 checks: all balances of
        a group always add up to 0.00.
        """
        net = {}
        for bill in self.bills.get_by_group(group_id):
            net[bill.paid_by] = net.get(bill.paid_by, Decimal("0")) + bill.total_amount
            for share in self.shares.get_by_bill(bill.bill_id):
                net[share.member_id] = net.get(share.member_id, Decimal("0")) - share.amount_owed
        return net

    def has_unsettled_balances(self, group_id):
        """FR-07: True while any member still owes or is owed money."""
        return any(balance != 0 for balance in self.net_balances(group_id).values())

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _prepare(self, group_id, title, total, bill_date, category_id, paid_by,
                 split_method, participants, values, note):
        group = self.groups.get_by_id(group_id)
        if group is None or group["status"] != "active":
            raise ValueError("Active group not found.")

        errors = SharedBill.validate(title, total, bill_date, category_id,
                                     paid_by, split_method, note)
        if errors:
            raise ValueError(errors[0])

        members = {int(m["membership_id"]): m
                   for m in self.memberships.get_by_group(group_id)}
        paid_by = self._to_int(paid_by)
        if paid_by not in members:
            raise ValueError("The payer must be a member of the group.")

        participants = [self._to_int(p) for p in (participants or [])]
        if any(p not in members for p in participants):
            raise ValueError("Every participant must be a member of the group.")

        category = self.categories.get_by_id(self._to_int(category_id))
        if category is None or not category.is_default:
            raise ValueError("Choose a valid category.")

        parts = self.calculator.split(split_method, total, participants, values)

        return {
            "group": group,
            "members": members,
            "title": title.strip(),
            "total": Decimal(str(total).strip().replace(",", ".")).quantize(Decimal("0.01")),
            "bill_date": bill_date,
            "category_id": category.category_id,
            "paid_by": paid_by,
            "note": (note or "").strip(),
            "parts": parts,
        }

    @staticmethod
    def _to_int(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return -1

    def _expense_fields(self, amount, data, group):
        return {
            "category_id": data["category_id"],
            "title": data["title"],
            "amount": f"{amount:.2f}",
            "expense_date": data["bill_date"],
            "note": f"Shared bill in {group['name']}",
        }

    def _add_expense(self, user_id, share_id, amount, data, group):
        return self.expenses.add(
            user_id, data["category_id"], data["title"], f"{amount:.2f}",
            data["bill_date"], GENERATED_PAYMENT_METHOD,
            note=f"Shared bill in {group['name']}", share_id=share_id,
        )

    def _user_of_membership(self, membership_id):
        membership = self.memberships.get_by_id(membership_id)
        return membership["user_id"] if membership else None

    def _expense_for_share(self, user_id, share_id):
        if user_id is None:
            return None
        for expense in self.expenses.get_by_user(user_id, include_deleted=True):
            if expense.share_id == str(share_id):
                return expense
        return None

    def _rollback(self, bill_id, expense_ids):
        for expense_id in expense_ids:
            self.expenses.soft_delete(expense_id)
        self.shares.delete_by_bill(bill_id)
        self.bills.purge(bill_id)

    def _notify(self, data, group, actor_user_id, bill_id, verb):
        """FR-10: tell the other participants. A failure here never undoes the bill."""
        actor = self.users.get_by_id(actor_user_id) or {}
        actor_name = actor.get("full_name", "A member")
        for part in data["parts"]:
            user_id = data["members"][part["member_id"]]["user_id"]
            if str(user_id) == str(actor_user_id):
                continue
            try:
                self.notifications.create(
                    user_id=user_id,
                    notification_type="new_bill",
                    message=(f"{actor_name} {verb} the bill '{data['title']}' in "
                             f"{group['name']}. Your share is "
                             f"{part['amount_owed']:.2f} {group['currency']}."),
                    ref_type="bill",
                    ref_id=bill_id,
                )
            except Exception:
                log.exception("Could not notify user %s about bill %s", user_id, bill_id)
