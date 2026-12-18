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

Pass if at least 4 of 5 participants succeed. Only one first-time participant was available, and she succeeded, so this part of NFR-4 is **not fully verified** (1 of 5 run, 1 of 1 passed).

Supporting automated evidence (`tests/test_usability_flow.py`, does not replace the user test):
- `test_add_expense_is_reachable_from_home_and_every_field_has_a_label`: the home page links straight to Add expense, the form has an `<h1>`, the skip link, and a linked label for every field.
- `test_add_expense_takes_one_form_and_one_click`: adding an expense is one form and one Save click, followed by the "Expense added." message and the new row in the list.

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
