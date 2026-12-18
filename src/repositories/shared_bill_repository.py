"""Repository for shared bills (FR-09). Only this class reads shared_bills.csv."""
from datetime import datetime

from core.file_singleton import FileManager
from models.shared_bill import SharedBill

ENTITY = "shared_bills"
ID_FIELD = "bill_id"
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def _now():
    return datetime.now().strftime(TIMESTAMP_FORMAT)


class SharedBillRepository:
    def __init__(self):
        self.file = FileManager()

    def get_by_group(self, group_id, include_deleted=False):
        """Bills of a group, newest first. Deleted bills are hidden by default."""
        bills = [
            SharedBill(**row) for row in self.file.read_all(ENTITY)
            if row["group_id"] == str(group_id)
            and (include_deleted or row["is_deleted"] != "1")
        ]
        bills.sort(key=lambda b: (b.bill_date, b.bill_id), reverse=True)
        return bills

    def get_by_id(self, bill_id, include_deleted=False):
        row = self.file.find_by_id(ENTITY, ID_FIELD, bill_id)
        if row is None or (row["is_deleted"] == "1" and not include_deleted):
            return None
        return SharedBill(**row)

    def add(self, group_id, paid_by, category_id, title, total_amount,
            bill_date, split_method, note=""):
        now = _now()
        row = {
            "group_id": group_id,
            "paid_by": paid_by,
            "category_id": category_id,
            "title": title.strip(),
            "total_amount": f"{total_amount:.2f}",
            "bill_date": bill_date,
            "split_method": split_method,
            "note": (note or "").strip(),
            "receipt_path": "",
            "is_deleted": "0",
            "created_at": now,
            "updated_at": now,
        }
        return self.file.insert(ENTITY, ID_FIELD, row)

    def update(self, bill_id, changes):
        changes = dict(changes)
        changes["updated_at"] = _now()
        return self.file.update(ENTITY, ID_FIELD, bill_id, changes)

    def delete(self, bill_id):
        """Soft delete: the row stays but is hidden and ignored by balances."""
        return self.file.update(ENTITY, ID_FIELD, bill_id, {
            "is_deleted": "1",
            "updated_at": _now(),
        })

    def purge(self, bill_id):
        """Remove the row for good. Only used to undo a bill that failed to save."""
        return self.file.delete(ENTITY, ID_FIELD, bill_id)
