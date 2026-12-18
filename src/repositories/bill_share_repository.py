"""Repository for the part of each bill owed by each member (FR-09, FR-18)."""
from core.file_singleton import FileManager
from models.shared_bill import BillShare

ENTITY = "bill_shares"
ID_FIELD = "share_id"


class BillShareRepository:
    def __init__(self):
        self.file = FileManager()

    def get_by_bill(self, bill_id):
        return [
            BillShare(**row) for row in self.file.read_all(ENTITY)
            if row["bill_id"] == str(bill_id)
        ]

    def get_by_id(self, share_id):
        row = self.file.find_by_id(ENTITY, ID_FIELD, share_id)
        return BillShare(**row) if row else None

    def get_by_membership(self, member_id):
        return [
            BillShare(**row) for row in self.file.read_all(ENTITY)
            if row["member_id"] == str(member_id)
        ]

    def add_many(self, bill_id, parts):
        """Save one share per part and return the new share ids in the same order.

        ``parts`` is the list returned by ``SplitCalculator.split``.
        """
        ids = []
        for part in parts:
            value = part["share_value"]
            ids.append(self.file.insert(ENTITY, ID_FIELD, {
                "bill_id": bill_id,
                "member_id": part["member_id"],
                "share_value": "" if value is None else f"{value.normalize():f}",
                "amount_owed": f"{part['amount_owed']:.2f}",
            }))
        return ids

    def update(self, share_id, share_value, amount_owed):
        return self.file.update(ENTITY, ID_FIELD, share_id, {
            "share_value": "" if share_value is None else f"{share_value.normalize():f}",
            "amount_owed": f"{amount_owed:.2f}",
        })

    def delete(self, share_id):
        return self.file.delete(ENTITY, ID_FIELD, share_id)

    def delete_by_bill(self, bill_id):
        """Remove every share of a bill. Returns how many were removed."""
        rows = self.file.read_all(ENTITY)
        kept = [row for row in rows if row["bill_id"] != str(bill_id)]
        if len(kept) != len(rows):
            self.file.write_all(ENTITY, kept)
        return len(rows) - len(kept)
