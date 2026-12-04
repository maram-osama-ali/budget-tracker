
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
        """Generate a unique 8-character invitation code."""

        characters = string.ascii_uppercase + string.digits

        while True:
            code = "".join(
                secrets.choice(characters) for _ in range(8)
            )

            existing = self.get_by_code(code)

            if existing is None:
                return code

    def create(self, group_id, invited_by, email=None):
        """Create an invitation valid for 7 days."""

        now = datetime.now()
        code = self.generate_code()

        invitation = {
            "group_id": group_id,
            "invited_by": invited_by,
            "email": email or "",
            "code": code,
            "expires_at": (now + timedelta(days=7)).strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "status": "pending",
            "created_at": now.strftime("%Y-%m-%d %H:%M:%S")
        }

        invitation_id = self.file_manager.insert(
            self.file_name,
            "invitation_id",
            invitation
        )

        return self.get_by_id(invitation_id)

    def get_by_id(self, invitation_id):
        return self.file_manager.find_by_id(
            self.file_name,
            "invitation_id",
            invitation_id
        )

    def get_by_code(self, code):
        invitations = self.file_manager.read_all(self.file_name)

        for invitation in invitations:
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
        """Check whether an invitation code is valid and not expired."""

        invitation = self.get_by_code(code)

        if invitation is None:
            return False

        if invitation["status"] != "pending":
            return False

        expires_at = datetime.strptime(
            invitation["expires_at"],
            "%Y-%m-%d %H:%M:%S"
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
