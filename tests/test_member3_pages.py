"""Page tests with Flask's test_client for Member 3's pages:
groups, shared bills (FR-09, FR-18, FR-26) and notifications (FR-10)."""
import pytest

from _bill_fixtures import bill_env, bill_form, login  # noqa: F401
from app import app
from repositories.repository_factory import RepositoryFactory as F


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def bills_url(env, suffix=""):
    return f"/groups/{env.group_id}/bills/{suffix}"


def add_bill(client, env, **overrides):
    return client.post(bills_url(env, "add"), data=bill_form(env, **overrides))


# ---------------------------------------------------------------- groups page
def test_groups_page_lists_the_group_with_a_shared_bills_button(client, bill_env):
    login(client, bill_env.user_ids[0])
    page = client.get("/groups/")
    assert page.status_code == 200
    assert b"Flat 12" in page.data
    assert bills_url(bill_env).encode() in page.data


# ---------------------------------------------------------- FR-09: record bill
def test_recording_a_bill_creates_shares_expenses_and_notifications(client, bill_env):
    login(client, bill_env.user_ids[0])
    unread_before = F.get_repository("notification").count_unread(bill_env.user_ids[0])
    response = add_bill(client, bill_env)

    assert response.status_code == 302
    bill = F.get_repository("shared_bill").get_by_group(bill_env.group_id)[0]
    shares = F.get_repository("bill_share").get_by_bill(bill.bill_id)
    assert [str(s.amount_owed) for s in shares] == ["100.00", "100.00", "100.00"]

    # each share appears in that member's personal expenses, locked to the bill
    for user_id in bill_env.user_ids:
        generated = [e for e in F.get_repository("expense").get_by_user(user_id) if e.share_id]
        assert len(generated) == 1
        assert generated[0].amount == 100.0
        assert generated[0].is_from_shared_bill

    # the two other members are notified, the person who recorded it is not
    notes = F.get_repository("notification")
    assert notes.count_unread(bill_env.user_ids[1]) == 1
    assert notes.count_unread(bill_env.user_ids[2]) == 1
    assert notes.count_unread(bill_env.user_ids[0]) == unread_before

    page = client.get(bills_url(bill_env))
    assert b"Electricity" in page.data


def test_form_page_renders_for_a_member(client, bill_env):
    login(client, bill_env.user_ids[1])
    page = client.get(bills_url(bill_env, "add"))
    assert page.status_code == 200
    assert b"How is it divided?" in page.data
    assert b"Hager" in page.data


# ----------------------------------------------------- FR-18: split validation
def test_percentages_that_do_not_add_to_100_save_nothing(client, bill_env):
    login(client, bill_env.user_ids[0])
    values = {f"value_{mid}": v for mid, v in zip(bill_env.member_ids, ["50", "30", "10"])}
    response = add_bill(client, bill_env, split_method="percentage", **values)

    assert response.status_code == 400
    assert b"not 100" in response.data
    assert F.get_repository("shared_bill").get_by_group(bill_env.group_id) == []
    assert F.get_repository("notification").count_unread(bill_env.user_ids[1]) == 0


def test_exact_split_keeps_what_the_user_typed_after_an_error(client, bill_env):
    login(client, bill_env.user_ids[0])
    values = {f"value_{mid}": v for mid, v in zip(bill_env.member_ids, ["100", "100", "50"])}
    response = add_bill(client, bill_env, split_method="exact", title="Groceries", **values)

    assert response.status_code == 400
    assert b"Groceries" in response.data            # form is not emptied
    assert F.get_repository("shared_bill").get_by_group(bill_env.group_id) == []


# ----------------------------------------------------------- privacy (NFR-2)
def test_a_user_outside_the_group_gets_404_everywhere(client, bill_env):
    login(client, bill_env.user_ids[0])
    add_bill(client, bill_env)
    bill_id = F.get_repository("shared_bill").get_by_group(bill_env.group_id)[0].bill_id

    login(client, bill_env.outsider_id)
    assert client.get(bills_url(bill_env)).status_code == 404
    assert client.get(bills_url(bill_env, str(bill_id))).status_code == 404
    assert client.get(bills_url(bill_env, "add")).status_code == 404
    assert add_bill(client, bill_env).status_code == 404
    assert client.post(bills_url(bill_env, f"{bill_id}/delete")).status_code == 404
    assert len(F.get_repository("shared_bill").get_by_group(bill_env.group_id)) == 1


# -------------------------------------------------------- edit and delete bill
def test_editing_a_bill_updates_the_shares_and_the_personal_expenses(client, bill_env):
    login(client, bill_env.user_ids[0])
    add_bill(client, bill_env)
    bill_id = F.get_repository("shared_bill").get_by_group(bill_env.group_id)[0].bill_id

    first, second, third = bill_env.member_ids
    form = bill_form(bill_env, total_amount="400.00", split_method="shares")
    del form[f"include_{third}"]                         # Aya is no longer a participant
    form[f"value_{first}"], form[f"value_{second}"] = "1", "3"
    response = client.post(bills_url(bill_env, f"{bill_id}/edit"), data=form)
    assert response.status_code == 302

    shares = {s.member_id: str(s.amount_owed)
              for s in F.get_repository("bill_share").get_by_bill(bill_id)}
    assert shares == {first: "100.00", second: "300.00"}

    expenses = F.get_repository("expense")
    aya = [e for e in expenses.get_by_user(bill_env.user_ids[2]) if e.title == "Electricity"]
    assert aya == []                                     # her share is gone
    hager = [e for e in expenses.get_by_user(bill_env.user_ids[1]) if e.share_id]
    assert [e.amount for e in hager] == [300.0]


def test_only_admin_or_payer_can_delete_and_delete_removes_the_expenses(client, bill_env):
    login(client, bill_env.user_ids[0])                  # Eman (admin) records, Eman pays
    add_bill(client, bill_env)
    bill_id = F.get_repository("shared_bill").get_by_group(bill_env.group_id)[0].bill_id

    login(client, bill_env.user_ids[1])                  # Hager: member, not the payer
    client.post(bills_url(bill_env, f"{bill_id}/delete"))
    assert F.get_repository("shared_bill").get_by_id(bill_id) is not None

    login(client, bill_env.user_ids[0])                  # Eman: admin and payer
    assert client.post(bills_url(bill_env, f"{bill_id}/delete")).status_code == 302
    assert F.get_repository("shared_bill").get_by_id(bill_id) is None
    for user_id in bill_env.user_ids:
        assert [e for e in F.get_repository("expense").get_by_user(user_id) if e.share_id] == []


# -------------------------------------------------------- FR-07 delete guard
def test_a_group_with_unsettled_balances_cannot_be_deleted(client, bill_env):
    login(client, bill_env.user_ids[0])
    add_bill(client, bill_env)

    response = client.post(f"/groups/{bill_env.group_id}/delete", follow_redirects=True)
    assert b"unsettled balances" in response.data
    assert F.get_repository("group").get_by_id(bill_env.group_id) is not None


def test_a_group_without_bills_can_still_be_deleted(client, bill_env):
    login(client, bill_env.user_ids[0])
    client.post(f"/groups/{bill_env.group_id}/delete")
    assert F.get_repository("group").get_by_id(bill_env.group_id) is None


# ------------------------------------------------------ FR-26 comments (pages)
def test_comment_form_posts_and_shows_the_comment(client, bill_env):
    login(client, bill_env.user_ids[0])
    add_bill(client, bill_env)
    bill_id = F.get_repository("shared_bill").get_by_group(bill_env.group_id)[0].bill_id

    login(client, bill_env.user_ids[1])
    client.post(bills_url(bill_env, f"{bill_id}/comments"), data={"body": "Thanks for paying!"})
    page = client.get(bills_url(bill_env, str(bill_id)))
    assert b"Thanks for paying!" in page.data

    client.post(bills_url(bill_env, f"{bill_id}/comments"), data={"body": "  "})
    assert len(F.get_repository("bill_comment").get_by_bill(bill_id)) == 1


# --------------------------------------------------- FR-10 notification pages
def test_notification_pages_list_mark_read_and_save_preferences(client, bill_env):
    login(client, bill_env.user_ids[0])
    add_bill(client, bill_env)

    login(client, bill_env.user_ids[1])
    page = client.get("/notifications/")
    assert page.status_code == 200
    assert b"Electricity" in page.data

    notes = F.get_repository("notification")
    note_id = notes.get_by_user(bill_env.user_ids[1])[0]["notification_id"]

    # another user cannot mark it as read
    login(client, bill_env.user_ids[2])
    client.post(f"/notifications/{note_id}/read")
    assert notes.count_unread(bill_env.user_ids[1]) == 1

    login(client, bill_env.user_ids[1])
    client.post(f"/notifications/{note_id}/read")
    assert notes.count_unread(bill_env.user_ids[1]) == 0

    assert client.get("/notifications/settings").status_code == 200
    client.post("/notifications/settings", data={"invitation": "on"})   # new_bill switched off
    login(client, bill_env.user_ids[0])
    add_bill(client, bill_env, title="Water")
    assert notes.count_unread(bill_env.user_ids[1]) == 0               # preference respected
