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

## Member 3 — groups.csv, memberships.csv, invitations.csv, notifications.csv

## Member 4 — categories.csv, incomes.csv
