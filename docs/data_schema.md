# BridgeBudget — CSV File Schema (Phase 4)

The application stores its data in CSV files (UTF-8, comma-separated, first row = column names),
as allowed by the project specification. Each file matches the table of the same name in the
data dictionary of the design document, with the same column names.

Clean sample files live in `src/seed/`; the running application reads and writes copies in `src/data/`.
Only the repositories access these files, through `src/core/file_singleton.py`.

Each member fills in the section for their own files:
file name, purpose, and a table of `Column | Type | Rules | Purpose`.

## Member 1 — users.csv

## Member 2 — expenses.csv

## Member 3 — groups.csv, memberships.csv, invitations.csv, notifications.csv, notification_preferences.csv, shared_bills.csv, bill_shares.csv, bill_comments.csv

### groups.csv — FR-07

| Column | Type | Rules | Purpose |
|---|---|---|---|
| group_id | int | Primary key, automatic | Identifies the group |
| name | text | Required | Group name; the admin can rename it |
| description | text | Optional | What the group is for |
| currency | text | EGP, USD, EUR or GBP | Currency of the group's bills |
| status | `active` / `archived` | Default `active` | An archived group cannot receive new bills |
| created_by | int | FK → users | The user who created the group (first admin) |
| created_at | datetime | `YYYY-MM-DD HH:MM:SS` | Creation time |

### memberships.csv — FR-07

| Column | Type | Rules | Purpose |
|---|---|---|---|
| membership_id | int | Primary key | Identifies one user in one group; bills and shares refer to it |
| user_id | int | FK → users | The member |
| group_id | int | FK → groups | The group; at most 20 memberships per group, one per user |
| role | `admin` / `member` | A group always keeps at least one admin | Permissions |
| joined_at | datetime | | When the user joined |

### invitations.csv — FR-08

| Column | Type | Rules | Purpose |
|---|---|---|---|
| invitation_id | int | Primary key | |
| group_id | int | FK → groups | Group the invitation is for |
| invited_by | int | FK → users | Admin who created it |
| email | text | Optional | Invited address; empty means "anyone with the code" |
| code | text | 8 characters A–Z 0–9, unique | The invite code |
| expires_at | datetime | Creation + 7 days | After this time the code is refused |
| status | `pending` / `accepted` / `revoked` / `expired` | Default `pending` | Admin can revoke pending ones |
| created_at | datetime | | |

### notifications.csv — FR-10

| Column | Type | Rules | Purpose |
|---|---|---|---|
| notification_id | int | Primary key | |
| user_id | int | FK → users | The user who receives it |
| type | text | `new_bill`, `invitation`, `amount_owed`, `settlement_request`, `settlement_confirmed`, `settlement_rejected`, `budget_alert` | Lets the user switch types on or off |
| message | text | | What the user reads |
| ref_type, ref_id | text, int | Optional | What the notification is about (for example `bill` and its id) |
| is_read | `true` / `false` | Default `false` | Read status |
| created_at | datetime | | Newest are shown first |

### notification_preferences.csv — FR-10

| Column | Type | Rules | Purpose |
|---|---|---|---|
| preference_id | int | Primary key | |
| user_id | int | FK → users | |
| type | text | One of the notification types above | |
| is_enabled | `true` / `false` | A missing row means enabled | When `false`, no notification of that type is created for the user |

### shared_bills.csv — FR-09, FR-18

| Column | Type | Rules | Purpose |
|---|---|---|---|
| bill_id | int | Primary key | |
| group_id | int | FK → groups | Group of the bill |
| paid_by | int | FK → **memberships** | Member who paid the whole bill |
| category_id | int | FK → categories (a default category) | Category given to every generated expense |
| title | text | Required, at most 100 characters | |
| total_amount | decimal(2) | Greater than zero, at most 9,999,999,999.99 | Total paid |
| bill_date | date `YYYY-MM-DD` | Not in the future | |
| split_method | `equal` / `exact` / `percentage` / `shares` | Required | How the bill is divided |
| note | text | Optional, at most 500 characters | |
| receipt_path | text | Empty for now | Reserved for the receipt image |
| is_deleted | 0/1 | Default 0 | Soft delete: a deleted bill is hidden and ignored by balances |
| created_at, updated_at | datetime | | |

### bill_shares.csv — FR-09, FR-18

| Column | Type | Rules | Purpose |
|---|---|---|---|
| share_id | int | Primary key | Also stored in `expenses.share_id` of the generated expense |
| bill_id | int | FK → shared_bills | |
| member_id | int | FK → **memberships**; unique per bill | The participant who owes this share |
| share_value | decimal(4) | Empty for an equal split | What was typed: exact amount, percentage or number of shares |
| amount_owed | decimal(2) | At least 0; all shares of a bill add up to its `total_amount` | Final amount owed |

### bill_comments.csv — FR-26 (bonus)

| Column | Type | Rules | Purpose |
|---|---|---|---|
| comment_id | int | Primary key | |
| bill_id | int | FK → shared_bills | Bill the comment belongs to |
| user_id | int | FK → users | Author (a member of the bill's group) |
| body | text | 1–500 characters | The comment |
| created_at | datetime | | Comments are shown oldest first |

## Member 4 — categories.csv, incomes.csv
