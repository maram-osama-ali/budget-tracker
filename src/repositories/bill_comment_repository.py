"""Repository for comments on shared bills (FR-26, bonus)."""
from datetime import datetime

from core.file_singleton import FileManager
from models.bill_comment import BillComment

ENTITY = "bill_comments"
ID_FIELD = "comment_id"


class BillCommentRepository:
    def __init__(self):
        self.file = FileManager()

    def get_by_bill(self, bill_id):
        """Comments of a bill, oldest first (a conversation reads top to bottom)."""
        comments = [
            BillComment(**row) for row in self.file.read_all(ENTITY)
            if row["bill_id"] == str(bill_id)
        ]
        comments.sort(key=lambda c: (c.created_at, c.comment_id))
        return comments

    def get_by_id(self, comment_id):
        row = self.file.find_by_id(ENTITY, ID_FIELD, comment_id)
        return BillComment(**row) if row else None

    def add(self, bill_id, user_id, body):
        errors = BillComment.validate(body)
        if errors:
            raise ValueError(errors[0])
        return self.file.insert(ENTITY, ID_FIELD, {
            "bill_id": bill_id,
            "user_id": user_id,
            "body": body.strip(),
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })

    def delete(self, comment_id):
        return self.file.delete(ENTITY, ID_FIELD, comment_id)
