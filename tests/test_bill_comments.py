"""FR-26 (bonus): comments on a shared bill."""
import pytest

from _bill_fixtures import bill_env  # noqa: F401
from models.bill_comment import BillComment
from models.bill_service import BillService
from repositories.bill_comment_repository import BillCommentRepository


def test_comments_are_validated_saved_in_order_and_kept_per_bill(bill_env):
    bill_id = BillService().record_bill(
        group_id=bill_env.group_id, recorded_by=bill_env.user_ids[0],
        title="Internet", total="400.00", bill_date="2026-11-05", category_id=4,
        paid_by=bill_env.member_ids[0], split_method="equal",
        participants=bill_env.member_ids)
    other_bill_id = BillService().record_bill(
        group_id=bill_env.group_id, recorded_by=bill_env.user_ids[0],
        title="Water", total="90.00", bill_date="2026-11-06", category_id=4,
        paid_by=bill_env.member_ids[0], split_method="equal",
        participants=bill_env.member_ids)
    repo = BillCommentRepository()

    # empty and too long comments are rejected and not saved
    assert BillComment.validate("   ") == ["A comment cannot be empty."]
    with pytest.raises(ValueError):
        repo.add(bill_id, bill_env.user_ids[1], "")
    with pytest.raises(ValueError):
        repo.add(bill_id, bill_env.user_ids[1], "x" * 501)
    assert repo.get_by_bill(bill_id) == []

    first = repo.add(bill_id, bill_env.user_ids[1], "  Is this the new plan?  ")
    repo.add(bill_id, bill_env.user_ids[0], "Yes, from November.")
    repo.add(other_bill_id, bill_env.user_ids[2], "Unrelated comment")

    comments = repo.get_by_bill(bill_id)
    assert [c.body for c in comments] == ["Is this the new plan?", "Yes, from November."]
    assert comments[0].comment_id == int(first)
    assert len(repo.get_by_bill(other_bill_id)) == 1

    assert repo.delete(first) is True
    assert [c.body for c in repo.get_by_bill(bill_id)] == ["Yes, from November."]
