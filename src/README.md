# BridgeBudget

Shared Expense & Budget Tracker — CSAI 203 course project (Phase 4).
Flask web app using the MVC pattern with CSV file storage, plus the
Repository, Singleton and Factory patterns (Labs 7 and 8).

## Run the app

```bash
cd src
python -m venv venv
# Windows:  .\venv\Scripts\Activate.ps1
# macOS:    source venv/bin/activate
pip install -r requirements.txt
python init_data.py
python app.py
```

Open http://127.0.0.1:5000

`python init_data.py --reset` restores the sample data from `seed/`.

## Project structure

| Folder | Layer | Contents |
|---|---|---|
| `models/` | Model | Entity classes and their validation rules |
| `repositories/` | Model (data access) | One repository per CSV file, plus `repository_factory.py` |
| `core/` | Model (data access) | `file_singleton.py` (the only class that opens CSV files), `session_helper.py` |
| `controllers/` | Controller | One Flask Blueprint per feature area |
| `templates/` | View | Jinja2 pages; every page extends `base.html` |
| `static/` | View | `css/style.css` (shared) and per-page css/js files |
| `seed/` | Data | Clean sample CSV files (committed) |
| `data/` | Data | Runtime CSV files created by `init_data.py` (not committed) |
| `../docs/` | — | Data schema and Phase 4 report (repository root) |

## Team rules

1. Work only on your own branch and your own files.
2. A controller never opens a CSV file: it uses
   `RepositoryFactory.get_repository("<name>")`.
3. Every page starts with `{% extends "base.html" %}` and uses Bootstrap classes.
4. Column names follow the data dictionary of the design document. Never rename one.
5. Commit often with clear messages. Open a Pull Request when a feature is done.
   Never delete a branch after merging.

## Work split

| Member | Requirements | Files |
|---|---|---|
| 1 | FR-01, FR-02, FR-03 | users |
| 2 | FR-04, FR-05, FR-06 | expenses |
| 3 | FR-07, FR-08, FR-10 | groups, memberships, invitations, notifications |
| 4 | FR-17, FR-20, FR-21 | categories, incomes, search |
