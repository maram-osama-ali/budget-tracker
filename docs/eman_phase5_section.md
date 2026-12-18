# Final Report — Member 3 section (Eman Eltabaai)

Requirements: FR-09 Record Shared Bill and FR-18 Split Customization (Phase 5), plus FR-07 Create Group, FR-08 Invite Members and FR-10 Notifications from Phase 4. Non-functional requirement: NFR-3 Data Integrity. Bonus: FR-26 Comments on a shared bill, the Strategy pattern for the split methods and test coverage in the CI.

## 1. Testing and verification

### 1.1 Automated unit tests

Run from the project root:

```
.\src\venv\Scripts\python.exe -m pytest
```

| File | Tests | Requirement | What it proves |
|---|---|---|---|
| `tests/test_split.py` | 3 | FR-18 | 100.00 split equally between 3 gives 33.34 + 33.33 + 33.33; percentages that add up to 90 are rejected; an exact split that adds up to 90.00 for a 100.00 bill is rejected; shares 1:2 of 10.00 give 3.33 + 6.67. |
| `tests/test_nfr3_integrity.py` | 39 | NFR-3 | See section 1.3. |
| `tests/test_bill_comments.py` | 1 | FR-26 | Empty and 501-character comments are rejected and not saved; valid ones are trimmed, shown oldest first and kept per bill; a comment can be deleted. |
| `tests/test_member3_pages.py` | 12 | FR-07, FR-09, FR-10, FR-18, FR-26 | `test_client` tests of the groups, shared bills and notification pages (section 1.2). |
| `tests/test_notifications.py` | 8 | FR-10 | Create, list, unread count, mark read, mark all read, delete and "no notification when the type is switched off". Moved here from `src/tests`. |

Every test that touches data uses its own temporary copy of the seed CSV files (`tmp_path`), so the real data in `src/data` is never touched.

### 1.2 Page tests (`test_client`) and manual tests

The page tests post the real forms through Flask's `test_client`:

| Test | Requirement | What it proves |
|---|---|---|
| `test_groups_page_lists_the_group_with_a_shared_bills_button` | FR-07 | The groups page shows the group and links to its bills. |
| `test_recording_a_bill_creates_shares_expenses_and_notifications` | FR-09 | One bill, three shares of 100.00, one personal expense per participant locked to the bill, one notification for each of the two other members and none for the person who recorded it. |
| `test_form_page_renders_for_a_member` | FR-09 | The add-bill form opens and lists the members. |
| `test_percentages_that_do_not_add_to_100_save_nothing` | FR-18 | HTTP 400, message "not 100", nothing saved, nobody notified. |
| `test_exact_split_keeps_what_the_user_typed_after_an_error` | FR-18 | Wrong exact amounts are rejected and the form keeps the title. |
| `test_a_user_outside_the_group_gets_404_everywhere` | NFR-2 | A non-member gets 404 on the list, view, add form, add post and delete; nothing is changed. |
| `test_editing_a_bill_updates_the_shares_and_the_personal_expenses` | FR-09 | Changing to a 400.00 shares split with one participant removed updates two shares and the personal expenses and removes the third. |
| `test_only_admin_or_payer_can_delete_and_delete_removes_the_expenses` | FR-09 | A member who is neither admin nor payer cannot delete; the admin can, and the generated expenses disappear. |
| `test_a_group_with_unsettled_balances_cannot_be_deleted` | FR-07 | Deleting a group that has an unsettled bill is refused with a message. |
| `test_a_group_without_bills_can_still_be_deleted` | FR-07 | Deleting an empty group still works. |
| `test_comment_form_posts_and_shows_the_comment` | FR-26 | A comment is posted and shown; a blank comment is refused. |
| `test_notification_pages_list_mark_read_and_save_preferences` | FR-10 | The centre lists the bill notification; another user cannot mark it read; the owner can; switching `new_bill` off stops new notifications. |

Manual tests in the browser (to be run and filled in by the member):

| # | Steps | Expected result | Result |
|---|---|---|---|
| M1 | Groups → Create group → name "Flat", EGP | Group shown, you are Admin | |
| M2 | Generate invitation code, log in as a second user, Join with the code | Second user is a member; the admin gets a notification | |
| M3 | Shared bills → Add bill → 300.00 equally between 3 | Each share is 100.00; Expenses of each member show it with the badge "from shared bill" | |
| M4 | Add a bill of 100.00 split equally between 3 | Shares 33.34, 33.33, 33.33 | |
| M5 | Add a percentage bill with 50 + 30 + 10 | "The percentages add up to 90, not 100."; nothing saved | |
| M6 | Add an exact bill that does not add up to the total | Error with both numbers; the form keeps your input | |
| M7 | Add a bill with total 0, -5 and "abc" | Each is rejected | |
| M8 | Add a shares bill 1 : 2 : 3 | Amounts proportional to 1 : 2 : 3, adding up to the total | |
| M9 | Try to edit or delete the generated expense in Expenses | "can only be changed there" | |
| M10 | Edit the bill (remove one participant), then delete it | Shares and expenses follow; after deleting, the expenses are gone | |
| M11 | Log in as a user outside the group and open `/groups/1/bills/` | 404 | |
| M12 | Post a comment, then delete it | Shown with author and time, then removed | |
| M13 | Notifications → mark one read, mark all read; Settings → switch "New Bill" off and record a bill | Counters change; no new notification of that type | |
| M14 | Try to delete a group that has an unsettled bill | Refused: "still has unsettled balances" | |

### 1.3 NFR-3 Data integrity

SRS criteria: at least 15–20 unit tests of validation and split rules (zero, negative, non-numeric, mismatching totals, for example 100.00 split 3 ways) plus 100 concurrent shared-bill creations. Pass: every invalid input is rejected and not saved, every split sums exactly to its bill, and the sum of net balances in each group is 0.00.

All of it is in `tests/test_nfr3_integrity.py` (39 test cases):

| Group of tests | Cases | What it proves |
|---|---|---|
| `test_invalid_totals_are_rejected` | 12 | 0, 0.00, -5, -0.01, "abc", empty, spaces, NaN, inf, 1e309, 10.005 (three decimals) and 10,000,000,000 are rejected. |
| `test_invalid_split_values_are_rejected` | 9 | Exact amounts that do not add up, negative amounts, percentages that are not 100 or are out of range, zero and negative shares, non-numeric and over-precise values, missing values. |
| `test_invalid_participants_are_rejected` | 1 | Nobody chosen, the same person twice, more than 20 people and an unknown split method. |
| `test_every_split_sums_exactly_to_the_total` | 1 | 500 random bills (1 to 20 participants, all four methods, odd cents): the parts always add up to the total exactly and none is negative. |
| `test_fix_rounding_…`, `test_strategy_pattern_…` | 2 | Largest-remainder rounding; a new split method can be added with `register` without touching the calculator. |
| `test_invalid_bill_saves_nothing` | 10 | A bad total, empty title, future date, bad date, bad split values, no participants or unknown category raises an error and the row counts of bills, shares, expenses and notifications are unchanged. |
| `test_payer_and_participants_must_belong_to_the_group` | 1 | A payer or participant from outside the group is rejected and nothing is saved. |
| `test_a_failure_half_way_is_rolled_back` | 1 | If saving the second personal expense fails, the bill, shares and the first expense are removed again. |
| `test_net_balances_add_up_to_zero_after_record_edit_and_delete` | 1 | After recording, editing (new payer, new method, fewer participants) and deleting, the net balances add up to 0.00. |
| `test_100_concurrent_bills_keep_every_split_and_the_group_balanced` | 1 | 100 bills are created at once from 20 threads (all four methods): 100 distinct bill ids, 300 shares with distinct ids, 300 personal expenses (one per share), every bill's shares add up to its total and the net balances add up to 0.00. |

Result: all 39 pass (the concurrency test was repeated 8 times in a row without a failure). Reproduce with `python -m pytest tests/test_nfr3_integrity.py -v`.

How the integrity is achieved: money is never a `float`: `SplitCalculator` works with `Decimal` and whole cents; `fix_rounding` hands the cents left over by a division to the parts with the biggest remainder; `SplitCalculator.split` finally checks that the parts add up to the total and refuses otherwise; `BillService` validates and splits before it writes the first row, and rolls back if a write fails half way; `FileManager.insert` is protected by a lock and numbers the rows inside it, so concurrent creations never get the same id.

Known limitation (CSV storage): `FileManager.update` and `write_all` read the file before taking the lock, so two edits of the same file at the very same moment could overwrite each other. NFR-3 only asks for concurrent creations, which use `insert` and are safe; a relational database would remove this limitation.

### 1.4 CI and coverage

`.github/workflows/ci.yml` runs on every push and pull request: install `src/requirements.txt`, run `pytest --cov=src --cov-report=term-missing --cov-report=xml` (the coverage report is uploaded as an artifact), and then build the Docker image `bridgebudget` if a `Dockerfile` exists in the repository root. Measured on the current code: 66 tests pass; coverage of the new files is 97% for `split_calculator.py`, 90% for `bill_service.py`, 81% for `shared_bill_controller.py`, 100% for `shared_bill_repository.py` and 100% for `notification_repository.py`.

## 2. User documentation

### Groups (FR-07, FR-08)
1. Open **Groups**, fill in name, description and currency and click **Create Group**. You become its admin. A group holds at most 20 members.
2. As admin, click **Generate Invitation Code** (the e-mail is optional). The 8-character code is valid for 7 days; a pending invitation can be revoked.
3. A new member enters the code under **Join an Existing Group**.
4. The admin can change a member's role, remove a member, rename or archive the group. A group must keep at least one admin. A group that still has unsettled balances cannot be deleted; archive it instead.

### Shared bills (FR-09, FR-18)
1. In **Groups** click **Shared bills** on a group, then **+ Add bill**.
2. Fill in the title, total, date, category, who paid and an optional note, and tick the participants.
3. Choose how the bill is divided:
   * **Equally**: everyone pays the same; spare cents go to the first people (100.00 between 3 gives 33.34, 33.33, 33.33).
   * **Exact amounts**: type what each person owes; the amounts must add up to the total.
   * **Percentages**: type each percentage; they must add up to 100.
   * **Shares**: type a number of shares for each person (2 means a double part); the total is divided in proportion.
4. Click **Save bill**. Each participant's share appears in their own Expenses (marked "from shared bill") and the other participants receive a notification.
5. Open a bill with **View** to see who owes what and to read or write **comments**. The group admin or the member who paid can **Edit** or **Delete** the bill; the personal expenses follow.

### Notifications (FR-10)
1. The bell and **Notifications** show your notifications, newest first. Use **Mark as read** or **Mark all as read**.
2. **Settings** lets you switch each type on or off (new bill, invitation, amount owed, settlement request, confirmation and rejection, budget alert).

## 3. Technical documentation

### Endpoints

| Method | URL | Controller function | Purpose |
|---|---|---|---|
| GET | `/groups/` | `group.index` | My groups, members and invitations |
| POST | `/groups/create` | `group.create` | Create a group (FR-07) |
| POST | `/groups/join` | `group.join` | Join with an invite code (FR-08) |
| POST | `/groups/<group_id>/invite` | `group.invite` | Create an invitation code (admin) |
| POST | `/groups/invitations/<invitation_id>/revoke` | `group.revoke_invitation` | Revoke a pending invitation |
| POST | `/groups/<group_id>/rename`, `/archive`, `/delete` | `group.rename`, `group.archive`, `group.delete_group` | Admin actions; delete is refused while balances are unsettled |
| POST | `/groups/<group_id>/members/<membership_id>/role`, `/remove` | `group.update_member_role`, `group.remove_member` | Member management |
| GET | `/groups/<group_id>/bills/` | `bill.index` | Bills of a group |
| GET, POST | `/groups/<group_id>/bills/add` | `bill.add` | Record a bill (FR-09, FR-18) |
| GET | `/groups/<group_id>/bills/<bill_id>` | `bill.view` | Shares and comments of a bill |
| GET, POST | `/groups/<group_id>/bills/<bill_id>/edit` | `bill.edit` | Change a bill |
| POST | `/groups/<group_id>/bills/<bill_id>/delete` | `bill.delete` | Delete a bill |
| POST | `/groups/<group_id>/bills/<bill_id>/comments` | `bill.add_comment` | Add a comment (FR-26) |
| POST | `/groups/<group_id>/bills/<bill_id>/comments/<comment_id>/delete` | `bill.delete_comment` | Delete a comment (author or admin) |
| GET | `/notifications/` | `notification.index` | Notification centre |
| POST | `/notifications/<id>/read`, `/notifications/read-all` | `notification.mark_read`, `notification.mark_all_read` | Mark as read |
| GET, POST | `/notifications/settings` | `notification.settings` | Choose the types to receive |

Every route requires a logged-in session. Every bill route first checks that the user is a member of the group and answers 404 otherwise, so a user never learns that another group's bill exists. The payer and every participant must be members of the group, and only default categories can be used so that every participant sees the category.

### MVC classes

| Layer | Classes |
|---|---|
| Model | `SharedBill`, `BillShare` (`shared_bill.py`), `SplitCalculator` with `SplitStrategy`, `EqualSplit`, `ExactSplit`, `PercentageSplit`, `SharesSplit` (`split_calculator.py`), `BillService` (`bill_service.py`), `BillComment` (`bill_comment.py`), `SharedBillRepository`, `BillShareRepository`, `BillCommentRepository` |
| View | `bills/list.html`, `bills/form.html`, `bills/view.html`, `groups.html`, `notifications.html`, `notification_settings.html`, `static/js/bill_form.js` |
| Controller | `bill_bp` in `shared_bill_controller.py`, `group_bp`, `notification_bp` |

`BillService` follows sequence diagram SD-3: it checks the group, validates the bill, asks `SplitCalculator` for the parts, saves the bill and one `bill_share` per participant, adds each share to that participant's expenses (`expenses.share_id`) and sends the `new_bill` notifications (a notification failure never undoes a saved bill). The repositories are obtained through `RepositoryFactory` (`shared_bill`, `bill_share`, `bill_comment`), and all CSV access goes through the `FileManager` singleton.

### Strategy pattern (bonus 1D)

`SplitStrategy` is the abstract class with `check` (validate the typed values) and `compute` (return the cents of each participant). `EqualSplit`, `ExactSplit`, `PercentageSplit` and `SharesSplit` implement it, and `SplitCalculator` picks one by the method name. Before the pattern a new method meant adding another `if` branch to the calculator; now it is one new class plus `register()` (proved by `test_strategy_pattern_allows_a_new_split_method_without_changing_the_calculator`). `fix_rounding` is shared by all strategies.

### Rules worth knowing
* A bill needs a total greater than zero, a title of at most 100 characters, a date that is not in the future, a payer and at least one participant; a group has at most 20 participants.
* Editing keeps the share rows of members who stay, updates their personal expenses, adds rows for new participants and removes the share and expense of participants who are taken off.
* Deleting is a soft delete: the bill is hidden and the generated expenses are soft-deleted, so balances ignore them.
* Group deletion is refused while the bills of the group leave any net balance different from zero (`BillService.has_unsettled_balances`). Settlements (FR-15) are not subtracted yet; when Member 1's `BalanceCalculator` is merged, `net_balances` should take its figures.

### Data files

See `docs/data_schema.md`, section "Member 3": `groups.csv`, `memberships.csv`, `invitations.csv`, `notifications.csv`, `notification_preferences.csv`, `shared_bills.csv`, `bill_shares.csv` and `bill_comments.csv`.
