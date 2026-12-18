"""FR-26 (bonus): a comment written by a group member on a shared bill."""

BODY_MAX = 500


class BillComment:
    def __init__(self, comment_id, bill_id, user_id, body, created_at=""):
        self.comment_id = int(comment_id)
        self.bill_id = int(bill_id)
        self.user_id = int(user_id)
        self.body = body
        self.created_at = created_at

    def to_dict(self):
        return {
            "comment_id": self.comment_id,
            "bill_id": self.bill_id,
            "user_id": self.user_id,
            "body": self.body,
            "created_at": self.created_at,
        }

    @staticmethod
    def validate(body):
        """Return a list of error messages; an empty list means the comment is valid."""
        text = (body or "").strip()
        if not text:
            return ["A comment cannot be empty."]
        if len(text) > BODY_MAX:
            return [f"A comment can have at most {BODY_MAX} characters."]
        return []
