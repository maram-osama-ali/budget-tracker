
from datetime import datetime, timedelta

from core.file_singleton import FileManager
from models.settlement import Settlement


class SettlementRepository:
    """Repository for managing group settlements."""

    def __init__(self):
        self.file_manager = FileManager()
        self.file_name = "settlements"
        self.id_field = "settlement_id"

    def get_by_group(self, group_id):
        """Get all settlements in a group."""

        rows = self.file_manager.read_all(self.file_name)

        return [
            Settlement(**row)
            for row in rows
            if row["group_id"] == str(group_id)
        ]

    def get_by_id(self, settlement_id):
        """Get one settlement by ID."""

        row = self.file_manager.find_by_id(
            self.file_name,
            self.id_field,
            settlement_id
        )

        if row is None:
            return None

        return Settlement(**row)

    def add(self, settlement):
        """Add a new pending settlement."""

        if not isinstance(settlement, Settlement):
            raise ValueError("A Settlement object is required.")

        settlement.validate()

        if settlement.status != "pending":
            raise ValueError("New settlements must be pending.")

        if not settlement.created_at:
            settlement.created_at = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        return self.file_manager.insert(
            self.file_name,
            self.id_field,
            settlement.to_dict()
        )

    def confirm(self, settlement_id):
        """Confirm a pending settlement."""

        settlement = self.get_by_id(settlement_id)

        if settlement is None:
            return False

        if settlement.status != "pending":
            return False

        changes = {
            "status": "confirmed",
            "resolved_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        }

        return self.file_manager.update(
            self.file_name,
            self.id_field,
            settlement_id,
            changes
        )

    def reject(self, settlement_id, reject_reason):
        """Reject a pending settlement."""

        settlement = self.get_by_id(settlement_id)

        if settlement is None:
            return False

        if settlement.status != "pending":
            return False

        if not reject_reason or not reject_reason.strip():
            raise ValueError("Rejection reason is required.")

        changes = {
            "status": "rejected",
            "reject_reason": reject_reason.strip(),
            "resolved_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        }

        return self.file_manager.update(
            self.file_name,
            self.id_field,
            settlement_id,
            changes
        )

    def pending_older_than(self, days):
        """Get pending settlements older than a number of days."""

        if days < 0:
            raise ValueError("Days cannot be negative.")

        rows = self.file_manager.read_all(self.file_name)

        cutoff = datetime.now() - timedelta(days=days)
        old_settlements = []

        for row in rows:
            if row["status"] != "pending":
                continue

            created_at = datetime.strptime(
                row["created_at"],
                "%Y-%m-%d %H:%M:%S"
            )

            if created_at < cutoff:
                old_settlements.append(Settlement(**row))

        return old_settlements
