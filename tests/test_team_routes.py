import csv
import shutil

import pytest

import app as app_module
import config


def make_app():
    if hasattr(app_module, "create_app"):
        return app_module.create_app()
    return app_module.app


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    shutil.copytree(config.SEED_DIR, tmp_path / "data")
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path / "data"))
    return tmp_path / "data"


@pytest.fixture
def client(data_dir):
    test_client = make_app().test_client()
    login(test_client, "1")
    return test_client


def login(test_client, user_id):
    with test_client.session_transaction() as session:
        session["user_id"] = user_id


def read_rows(data_dir, name):
    with open(data_dir / f"{name}.csv", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def append_row(data_dir, name, values):
    with open(data_dir / f"{name}.csv", "a", newline="", encoding="utf-8") as file:
        file.write(",".join(values) + "\n")


def test_recurring_rule_add_edit_pause_resume_stop(client, data_dir):
    page = client.get("/recurring/")
    assert page.status_code == 200

    response = client.post("/recurring/add", data={"title": "", "amount": "0", "category_id": "", "frequency": "daily", "start_date": "bad"})
    assert "Title is required." in response.text

    response = client.post("/recurring/add", data={
        "title": "Gym", "amount": "300", "category_id": "6", "payment_method": "card",
        "frequency": "monthly", "start_date": "2026-11-01", "end_date": "", "note": "",
    }, follow_redirects=True)
    assert "Recurring expense added." in response.text

    rule_id = read_rows(data_dir, "recurring_rules")[-1]["rule_id"]

    assert client.get(f"/recurring/{rule_id}/edit").status_code == 200
    response = client.post(f"/recurring/{rule_id}/edit", data={"title": "", "amount": "300", "category_id": "6", "frequency": "monthly", "start_date": "2026-11-01"})
    assert "Title is required." in response.text
    response = client.post(f"/recurring/{rule_id}/edit", data={
        "title": "Gym plus", "amount": "350", "category_id": "6", "payment_method": "card",
        "frequency": "monthly", "start_date": "2026-11-01", "end_date": "", "note": "",
    }, follow_redirects=True)
    assert "Recurring expense updated." in response.text

    assert "Paused." in client.post(f"/recurring/{rule_id}/pause", follow_redirects=True).text
    assert "Resumed." in client.post(f"/recurring/{rule_id}/resume", follow_redirects=True).text
    assert "Stopped." in client.post(f"/recurring/{rule_id}/stop", follow_redirects=True).text

    login(client, "2")
    assert "Rule not found." in client.get(f"/recurring/{rule_id}/edit", follow_redirects=True).text


def test_group_create_invite_join_and_manage_members(client, data_dir):
    response = client.post("/groups/create", data={"name": "", "currency": ""}, follow_redirects=True)
    assert "Group name and currency are required." in response.text

    response = client.post("/groups/create", data={"name": "Flat 4B", "description": "Rent", "currency": "egp"}, follow_redirects=True)
    assert "Group created successfully!" in response.text
    group_id = read_rows(data_dir, "groups")[-1]["group_id"]

    response = client.post(f"/groups/{group_id}/invite", data={"email": "second@bridgebudget.com"}, follow_redirects=True)
    assert "Invitation created!" in response.text
    invitation = read_rows(data_dir, "invitations")[-1]

    login(client, "2")
    assert "Only group admins can invite members." in client.post(f"/groups/{group_id}/invite", data={}, follow_redirects=True).text
    assert "Please enter an invitation code." in client.post("/groups/join", data={"code": ""}, follow_redirects=True).text
    assert "Invalid, expired, or revoked invitation code." in client.post("/groups/join", data={"code": "WRONG123"}, follow_redirects=True).text
    response = client.post("/groups/join", data={"code": invitation["code"]}, follow_redirects=True)
    assert "You joined Flat 4B successfully!" in response.text
    assert "Invalid, expired, or revoked invitation code." in client.post("/groups/join", data={"code": invitation["code"]}, follow_redirects=True).text

    login(client, "1")
    page = client.get("/groups/")
    assert "Second User" in page.text

    member_id = [row for row in read_rows(data_dir, "memberships") if row["user_id"] == "2"][0]["membership_id"]
    owner_id = [row for row in read_rows(data_dir, "memberships") if row["user_id"] == "1"][0]["membership_id"]

    assert "Invalid role selected." in client.post(f"/groups/{group_id}/members/{member_id}/role", data={"role": "boss"}, follow_redirects=True).text
    assert "Member role updated successfully." in client.post(f"/groups/{group_id}/members/{member_id}/role", data={"role": "admin"}, follow_redirects=True).text
    assert "Member role updated successfully." in client.post(f"/groups/{group_id}/members/{member_id}/role", data={"role": "member"}, follow_redirects=True).text
    assert "A group must have at least one admin." in client.post(f"/groups/{group_id}/members/{owner_id}/role", data={"role": "member"}, follow_redirects=True).text

    assert "Group name cannot be empty." in client.post(f"/groups/{group_id}/rename", data={"name": ""}, follow_redirects=True).text
    assert "Group renamed successfully!" in client.post(f"/groups/{group_id}/rename", data={"name": "Flat 5C"}, follow_redirects=True).text

    response = client.post(f"/groups/{group_id}/invite", data={"email": ""}, follow_redirects=True)
    assert "Invitation created!" in response.text
    new_invitation = read_rows(data_dir, "invitations")[-1]["invitation_id"]
    assert "Invitation revoked successfully." in client.post(f"/groups/invitations/{new_invitation}/revoke", follow_redirects=True).text
    assert "This invitation cannot be revoked." in client.post(f"/groups/invitations/{new_invitation}/revoke", follow_redirects=True).text

    assert "You cannot remove the last admin." in client.post(f"/groups/{group_id}/members/{owner_id}/remove", follow_redirects=True).text
    assert "Member removed from the group successfully." in client.post(f"/groups/{group_id}/members/{member_id}/remove", follow_redirects=True).text

    assert "Group permanently deleted." in client.post(f"/groups/{group_id}/delete", follow_redirects=True).text
    assert "Group not found." in client.post(f"/groups/{group_id}/delete", follow_redirects=True).text


def test_group_archive_and_non_admin_actions(client, data_dir):
    client.post("/groups/create", data={"name": "Trip", "currency": "EGP"})
    group_id = read_rows(data_dir, "groups")[-1]["group_id"]

    login(client, "2")
    assert "Only group admins can rename the group." in client.post(f"/groups/{group_id}/rename", data={"name": "X"}, follow_redirects=True).text
    assert "Only group admins can archive the group." in client.post(f"/groups/{group_id}/archive", follow_redirects=True).text
    assert "Only group admins can delete the group." in client.post(f"/groups/{group_id}/delete", follow_redirects=True).text

    login(client, "1")
    assert "Group archived successfully." in client.post(f"/groups/{group_id}/archive", follow_redirects=True).text
    assert "Active group not found." in client.post(f"/groups/{group_id}/rename", data={"name": "Y"}, follow_redirects=True).text


def test_settlement_request_confirm_and_reject(client, data_dir):
    client.post("/groups/create", data={"name": "Flat", "currency": "EGP"})
    group_id = read_rows(data_dir, "groups")[-1]["group_id"]
    client.post(f"/groups/{group_id}/invite", data={})
    code = read_rows(data_dir, "invitations")[-1]["code"]
    login(client, "2")
    client.post("/groups/join", data={"code": code})

    memberships = read_rows(data_dir, "memberships")
    owner = [row for row in memberships if row["user_id"] == "1"][0]["membership_id"]
    member = [row for row in memberships if row["user_id"] == "2"][0]["membership_id"]

    append_row(data_dir, "shared_bills", ["1", group_id, owner, "1", "Dinner", "300.00", "2026-11-20", "equal", "", "", "0", "", ""])
    append_row(data_dir, "bill_shares", ["1", "1", owner, "", "150.00"])
    append_row(data_dir, "bill_shares", ["2", "1", member, "", "150.00"])

    page = client.get(f"/settlements/balances/{group_id}")
    assert page.status_code == 200
    assert client.get(f"/settlements/{group_id}/settle").status_code == 200

    response = client.post(f"/settlements/{group_id}/settle", data={"payee_id": member, "amount": "50", "settlement_date": "2026-11-25"}, follow_redirects=True)
    assert "Members cannot settle with themselves." in response.text
    response = client.post(f"/settlements/{group_id}/settle", data={"payee_id": "999", "amount": "50", "settlement_date": "2026-11-25"}, follow_redirects=True)
    assert "Please select a valid group member." in response.text
    response = client.post(f"/settlements/{group_id}/settle", data={"payee_id": owner, "amount": "100", "settlement_date": "2026-11-25"}, follow_redirects=True)
    assert "Settlement request created." in response.text
    response = client.post(f"/settlements/{group_id}/settle", data={"payee_id": owner, "amount": "50", "settlement_date": "2026-11-26"}, follow_redirects=True)
    assert "Settlement request created." in response.text

    first, second = [row["settlement_id"] for row in read_rows(data_dir, "settlements")][-2:]
    assert "You cannot confirm this settlement." in client.post(f"/settlements/{first}/confirm", follow_redirects=True).text

    login(client, "1")
    assert "Settlement confirmed." in client.post(f"/settlements/{first}/confirm", follow_redirects=True).text
    assert "Settlement rejected." in client.post(f"/settlements/{second}/reject", data={"reject_reason": "Wrong amount"}, follow_redirects=True).text
    assert client.get(f"/settlements/balances/{group_id}").status_code == 200
    assert "Settlement not found." in client.post("/settlements/999/confirm", follow_redirects=True).text
    assert "Settlement not found." in client.post("/settlements/999/reject", follow_redirects=True).text

    login(client, "3")
    assert "You are not a member of this group." in client.get(f"/settlements/balances/{group_id}", follow_redirects=True).text


def test_profile_update_password_change_and_export(client):
    assert client.get("/profile/").status_code == 200

    assert "Name and email are required." in client.post("/profile/", data={"full_name": "", "email": ""}, follow_redirects=True).text
    assert "Please enter a valid email." in client.post("/profile/", data={"full_name": "Demo", "email": "bad"}, follow_redirects=True).text
    assert "Invalid currency." in client.post("/profile/", data={"full_name": "Demo", "email": "demo@bridgebudget.com", "currency": "XXX", "budget_month_start": "1"}, follow_redirects=True).text
    assert "Budget month start day must be between 1 and 28." in client.post("/profile/", data={"full_name": "Demo", "email": "demo@bridgebudget.com", "currency": "EGP", "budget_month_start": "30"}, follow_redirects=True).text
    assert "Enter your current password to change your email." in client.post("/profile/", data={"full_name": "Demo", "email": "new@bridgebudget.com", "currency": "EGP", "budget_month_start": "1"}, follow_redirects=True).text
    assert "Incorrect current password." in client.post("/profile/", data={"full_name": "Demo", "email": "new@bridgebudget.com", "current_password": "nope", "currency": "EGP", "budget_month_start": "1"}, follow_redirects=True).text
    assert "Profile updated successfully." in client.post("/profile/", data={"full_name": "Demo Person", "email": "demo@bridgebudget.com", "currency": "EGP", "budget_month_start": "5"}, follow_redirects=True).text

    assert client.get("/profile/change-password").status_code == 200
    assert "Current password is incorrect." in client.post("/profile/change-password", data={"current_password": "nope", "new_password": "Newpass123", "confirm_password": "Newpass123"}).text
    assert "New passwords do not match." in client.post("/profile/change-password", data={"current_password": "Demo1234", "new_password": "Newpass123", "confirm_password": "Other1234"}).text
    assert "Password changed successfully." in client.post("/profile/change-password", data={"current_password": "Demo1234", "new_password": "Newpass123", "confirm_password": "Newpass123"}, follow_redirects=True).text

    response = client.get("/profile/export-data")
    assert response.status_code == 200
    assert "Carrefour groceries" in response.data.decode("utf-8")


def test_profile_page_links_to_change_password_and_export(client):
    page = client.get("/profile/").get_data(as_text=True)
    assert "/profile/change-password" in page
    assert "/profile/export-data" in page
