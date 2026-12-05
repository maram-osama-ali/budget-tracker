
"""Repository for managing group invitations."""

from core.file_singleton import FileManager
from datetime import datetime, timedelta
import secrets
import string


class InvitationRepository:

    def __init__(self):
        self.file_manager = FileManager()
        self.file_name = "invitations"

    def generate_code(self):
        characters = string.ascii_uppercase + string.digits

        while True:
            code = "".join(
                secrets.choice(characters) for _ in range(8)
            )

            if self.get_by_code(code) is None:
                return code

    def create(self, group_id, invited_by, email=None):
        now = datetime.now()

        invitation = {
            "group_id": group_id,
            "invited_by": invited_by,
            "email": email or "",
            "code": self.generate_code(),
            "expires_at": (now + timedelta(days=7)).strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "status": "pending",
            "created_at": now.strftime("%Y-%m-%d %H:%M:%S")
        }

        invitation_id = self.file_manager.insert(
            self.file_name, "invitation_id", invitation
        )

        return self.get_by_id(invitation_id)

    def get_by_id(self, invitation_id):
        return self.file_manager.find_by_id(
            self.file_name, "invitation_id", invitation_id
        )

    def get_by_code(self, code):
        for invitation in self.file_manager.read_all(self.file_name):
            if invitation["code"] == code:
                return invitation
        return None

    def get_by_group(self, group_id):
        return [
            invitation
            for invitation in self.file_manager.read_all(self.file_name)
            if invitation["group_id"] == str(group_id)
        ]

    def is_valid(self, code):
        invitation = self.get_by_code(code)

        if invitation is None or invitation["status"] != "pending":
            return False

        expires_at = datetime.strptime(
            invitation["expires_at"], "%Y-%m-%d %H:%M:%S"
        )

        if datetime.now() > expires_at:
            self.file_manager.update(
                self.file_name,
                "invitation_id",
                invitation["invitation_id"],
                {"status": "expired"}
            )
            return False

        return True

    def mark_accepted(self, invitation_id):
        return self.file_manager.update(
            self.file_name,
            "invitation_id",
            invitation_id,
            {"status": "accepted"}
        )

    def revoke(self, invitation_id):
        invitation = self.get_by_id(invitation_id)

        if invitation is None or invitation["status"] != "pending":
            return False

        return self.file_manager.update(
            self.file_name,
            "invitation_id",
            invitation_id,
            {"status": "revoked"}
        )

    def delete_by_group(self, group_id):
        """Delete all invitations belonging to a group."""
        rows = self.file_manager.read_all(self.file_name)

        kept_rows = [
            row for row in rows
            if row["group_id"] != str(group_id)
        ]

        deleted_count = len(rows) - len(kept_rows)

        if deleted_count:
            self.file_manager.write_all(self.file_name, kept_rows)

        return deleted_count
