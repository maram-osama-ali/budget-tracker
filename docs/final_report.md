# BridgeBudget — Final Report (Phase 5)

Shared Expense & Budget Tracker — CSAI 203 course project.

| Name | ID |
|---|---|
| Eman Eltabaai | 202401835 |
| Hager Ahmed | 202400807 |
| Aya Arafa | 202401194 |
| Maram Osama | 202402447 |

## 1. Overview

BridgeBudget lets a person record personal expenses and income, set monthly budget limits, and share bills inside groups: members split a bill in four ways, see who owes whom, settle debts, and get dashboards, reports and notifications. It is a Flask web application that follows the MVC pattern and stores its data in CSV files.

## 2. Work split and requirements

| Member | Phase 4 | Phase 5 requirements | Extra tasks |
|---|---|---|---|
| Aya | FR-01, FR-02, FR-03 | FR-12 Balances, FR-15 Quick settlement | Dockerfile, `.env.example`, NFR-2 and NFR-5 proof, 3 unit tests |
| Maram | FR-04, FR-05, FR-06 | FR-11 Dashboard, FR-13 Filters, FR-19 Recurring | NFR-1 proof, 3 unit tests |
| Eman | FR-07, FR-08, FR-10 | FR-09 Shared bill, FR-18 Split methods | GitHub Actions workflow, final report, NFR-3 proof, 3 unit tests |
| Hager | FR-17, FR-20, FR-21 | FR-14 Budget limits, FR-16 Reports, FR-22 Export | NFR-4 proof, 3 unit tests |

## 3. Architecture and design patterns

* **MVC**: models and repositories (`src/models`, `src/repositories`), Jinja2 views (`src/templates`) and one Flask Blueprint per feature area (`src/controllers`).
* **Singleton**: `FileManager` is the only class that opens CSV files.
* **Repository and Factory**: one repository per data file; controllers and services ask `RepositoryFactory.get_repository("<name>")` for it.
* **Strategy**: the four split methods of FR-18 are interchangeable classes behind `SplitCalculator`.

## 4. Testing and continuous integration

All tests run with one command from the project root (`pytest`; `pytest.ini` points to `tests/` and `src/`). The GitHub Actions workflow `.github/workflows/ci.yml` installs the dependencies, runs the tests with coverage on every push and pull request and then builds the Docker image. The sections below hold each member's test tables and the proof of their non-functional requirement.

---

# Final Report — Member 1 section (Aya Arafa)

> **Section not added yet.** Aya Arafa writes `docs/aya_phase5_section.md`; run `python docs/build_final_report.py` again afterwards.

---

# Final Report — Member 2 section (Maram Osama)

> **Section not added yet.** Maram Osama writes `docs/maram_phase5_section.md`; run `python docs/build_final_report.py` again afterwards.

---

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

---

# Final Report — Member 4 section (Hager Ahmed Mekky)

Requirements: FR-14 Budget Limits, FR-16 Analytics & Reports, FR-22 Export Reports (Phase 5), plus FR-17, FR-20, FR-21 from Phase 4. Non-functional requirement: NFR-4 Usability.

## 1. Testing and verification

### 1.1 Automated unit tests

Run from the project root:

```
.\src\venv\Scripts\python.exe -m pytest
```

| Test | File | Requirement | What it proves |
|---|---|---|---|
| `test_budget_limit_rejects_zero_amount` | `tests/test_budgets.py` | FR-14 | A limit of 0 is rejected with "Limit must be greater than zero." |
| `test_budget_alert_is_sent_once_when_threshold_is_reached` | `tests/test_budgets.py` | FR-14 | Spending 850 of a 1000 limit (85%, threshold 80%) creates exactly one notification, even when the check runs twice, and the limit is marked as alerted. |
| `test_report_summary_totals` | `tests/test_reports.py` | FR-16 | For November 2026 the report gives income 1000.00, expenses 400.50 and net savings 599.50; a deleted expense and another user's expense are left out; Food is the top category at 75%; the previous period's expenses are 50.00. |

Each test uses its own temporary CSV folder (`tmp_path`), so the real data in `src/data` is never touched.

### 1.2 Manual tests

| # | Steps | Expected result | Result |
|---|---|---|---|
| M1 | Budgets → Add limit → Food, current month, 500 | Limit shown with a progress bar | Pass |
| M2 | Add a second Food limit for the same month | "This category already has a limit for this month." | Pass |
| M3 | Add a limit of 0 | "Limit must be greater than zero." | Pass |
| M4 | Add an Overall limit (no category) | Overall limit counts every category | Pass |
| M5 | Add Food expenses above 80% of the limit, open Budgets | Bar turns yellow; one notification "You have used …%" | Pass |
| M6 | Go above 100% | Bar turns red, "… over" shown; one notification "You have reached …" | Pass |
| M7 | Next month → Copy last month's limits | Limits copied once; a second copy copies nothing | Pass |
| M8 | Reports → 2026-11-01 to 2026-11-30 → Generate | Totals, categories, top 5, budget usage and change vs previous period shown | Pass |
| M9 | Generate with end date before start date | "The end date must be on or after the start date." | Pass |
| M10 | Export CSV and Export PDF | File name `BridgeBudget_report_2026-11-01_to_2026-11-30.csv/.pdf`; same figures as the screen; CSV has a header row and is UTF-8 | Pass |
| M11 | Log in as another user, open `/reports/1` and `/reports/1/export/pdf` | 404, no file | Pass |
| M12 | Open `/reports/1/export/xls` | 400, no file | Pass |

### 1.3 NFR-4 Usability (learnability and accessibility)

SRS criteria: at least 4 of 5 first-time users add an expense without help within 60 seconds; Lighthouse accessibility score ≥ 85; contrast ≥ 4.5:1; keyboard-only login and add expense; no horizontal scrolling from 360 to 1920 px.

**A. First-time user test.** Five people who have never used the app. Give them one sentence: "Log in with this account and add an expense of 50 for lunch today." Start a timer when the dashboard opens and stop it when the success message appears. Do not help.

| User | Time (s) | Needed help? | Success (≤ 60 s, no help) |
|---|---|---|---|
| 1 | < 60 | No | Yes |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

Pass if at least 4 rows are "Yes".

**B. Lighthouse.** In Chrome open each page below → F12 → Lighthouse → Category: Accessibility → Analyze page load. Record the score and attach screenshots in the appendix.

| Page | URL | Score |
|---|---|---|
| Home | `/` | 98 |
| Login | `/auth/login` | 97 |
| Expenses | `/expenses/` | 96 (84 before the fix) |
| Add expense | `/expenses/add` | 96 (83 before the fix) |
| Budgets | `/budgets/` | 95 |
| Reports | `/reports/` | 96 |
| Report view | `/reports/<id>` | 96 |

Pass if every score is ≥ 85.

**C. Contrast.** Measured with the WCAG 2.1 formula on the theme colours:

| Text / background | Ratio |
|---|---|
| Body text #16211f on page #f5f7f6 | 15.35 : 1 |
| Muted text #66736f on page #f5f7f6 | 4.60 : 1 |
| Muted text #66736f on card #ffffff | 4.94 : 1 |
| White on primary button #13736f | 5.66 : 1 |
| White on sidebar #115e58 | 7.59 : 1 |
| Positive amount #15803d on white | 5.02 : 1 |
| Negative amount #c2410c on white | 5.18 : 1 |

All pairs are ≥ 4.5 : 1.

**D. Keyboard-only walk-through.** Unplug the mouse. Tab from the address bar: the first stop is a "Skip to main content" link, then the menu. Log in, open Expenses, add an expense and save, using only Tab, Shift+Tab, Enter and Space. Every focused element shows a visible outline (amber in the sidebar).

| Step | Works by keyboard? |
|---|---|
| Log in | Yes |
| Open Expenses from the menu | Yes |
| Fill and save the add-expense form | Yes |

**E. Screen sizes.** Chrome DevTools → device toolbar → widths 360, 768, 1280 and 1920 px on the Budgets and Reports pages. Pass if there is no horizontal scroll bar.

| Width | Budgets | Reports |
|---|---|---|
| 360 | Yes | Yes |
| 768 | Yes | Yes |
| 1280 | Yes | Yes |
| 1920 | Yes | Yes |

Changes made for NFR-4: the Expenses list and Add expense form scored 84 and 83 because their labels were not linked to their fields, the add form had no `<h1>` and the actions column had an empty header; every label now has `for` and every field an `id`, the form title is an `<h1>`, and the empty header reads "Actions" for screen readers. Also a "Skip to main content" link at the top of every page, a visible focus outline on sidebar links, every form field has a `<label>`, every progress bar has an `aria-label`, status is shown by text as well as colour (for example "1500.00 over"), and delete asks for confirmation.

## 2. User documentation

### Budgets (FR-14)
1. Open **Budgets** in the sidebar.
2. Choose a month at the top and click **Show**.
3. Click **+ Add limit**, choose a category (or **Overall** for all categories), the month, the limit and the alert percentage (default 80), then **Save**.
4. Each limit shows how much you spent, the percentage and what is left. The bar is green below the alert percentage, yellow from it, red from 100%.
5. You get one notification when you reach the alert percentage and one at 100%. If an edit or deletion takes you back under, the alert can be sent again.
6. **Copy last month's limits** copies every limit of the previous month that the chosen month does not have yet.
7. **Edit** changes the limit or the alert percentage; **Delete** removes the limit after confirmation.

### Reports (FR-16, FR-22)
1. Open **Reports**, choose **From** and **To**, click **Generate report**.
2. The report shows income, expenses, net savings, the change in expenses compared with the previous period of the same length, spending by category, the top 5 expenses, budget usage and your group balances.
3. Every report is saved under **History**; click **View** to open it again.
4. Click **Export CSV** or **Export PDF** to download it. The file name contains the period.

## 3. Technical documentation

### Endpoints

| Method | URL | Controller function | Purpose |
|---|---|---|---|
| GET | `/budgets/?month=YYYY-MM` | `budget.index` | Limits of a month with progress; refreshes alerts |
| GET, POST | `/budgets/add` | `budget.add` | Add a limit |
| GET, POST | `/budgets/<limit_id>/edit` | `budget.edit` | Change limit or alert percentage |
| POST | `/budgets/<limit_id>/delete` | `budget.delete` | Delete a limit |
| POST | `/budgets/copy?month=YYYY-MM` | `budget.copy` | Copy last month's limits |
| GET | `/reports/` | `report.index` | New-report form and history |
| POST | `/reports/generate` | `report.generate` | Build and save a report |
| GET | `/reports/<report_id>` | `report.view` | Show a saved report |
| GET | `/reports/<report_id>/export/<csv or pdf>` | `report.export` | Download the report |
| GET | `/income/` | `income.index` | Income list (FR-20) |
| GET, POST | `/income/add`, `/income/<id>/edit` | `income.add`, `income.edit` | Add or edit income |
| POST | `/income/<id>/delete` | `income.delete` | Delete income |
| GET | `/categories/` | `category.index` | Default and custom categories (FR-17) |
| GET, POST | `/categories/add`, `/categories/<id>/edit`, `/categories/<id>/delete` | `category.*` | Manage custom categories |
| GET | `/search/?q=keyword` | `search.index` | Search expenses and income (FR-21) |

Every route requires a logged-in session, and every record is loaded together with the user id, so a user can never open another user's limit or report (404).

### MVC classes

| Layer | Classes |
|---|---|
| Model | `BudgetLimit`, `Report`, `report_exporter` (CSV and PDF), `BudgetLimitRepository`, `ReportRepository` |
| View | `budgets/list.html`, `budgets/form.html`, `reports/list.html`, `reports/view.html` |
| Controller | `budget_bp` in `budget_controller.py`, `report_bp` in `report_controller.py` |

`BudgetLimitRepository` reads expenses to compute spending and uses `NotificationRepository` for alerts. `ReportRepository` uses `CategoryRepository`, `BudgetLimitRepository` and, when present, Aya's `BalanceCalculator` for group balances. All CSV access goes through the `FileManager` singleton.

### Data files

`budget_limits.csv`

| Column | Type | Purpose |
|---|---|---|
| limit_id | int | Primary key |
| user_id | int | Owner |
| category_id | int or empty | Limited category; empty means the overall limit |
| month | date `YYYY-MM-01` | Budget month; one limit per category per month |
| limit_amount | decimal(2) | Spending cap, > 0 |
| alert_threshold | int 1–99 | Percentage for the first alert, default 80 |
| warn_alert_sent | 0/1 | Threshold alert already sent this month |
| full_alert_sent | 0/1 | 100% alert already sent this month |

`reports.csv`

| Column | Type | Purpose |
|---|---|---|
| report_id | int | Primary key |
| user_id | int | Owner |
| period_start, period_end | date | Reported period |
| format | SCREEN, CSV or PDF | Last format used |
| summary_data | JSON text | Snapshot of every figure, so an export always equals the screen |
| generated_at | datetime | Used to order the history |

### Assumptions and constraints
- A budget month is the calendar month.
- Alerts are checked when the Budgets page opens; the expense controller can call `refresh_alerts(user_id, month)` after saving an expense.
- PDF files are built with ReportLab.
- A report stores a snapshot; later changes to expenses do not change an old report.

---
