# BridgeBudget

Shared Expense & Budget Tracker — CSAI 203 Introduction to Software Engineering, Fall 2026.

A Flask web application (MVC, CSV file storage) where users track personal expenses and income, set monthly category budgets, split shared bills inside groups, settle debts and generate reports.

## Team Members

| Name            | ID        |
| --------------- | --------- |
| Eman Eltabaai   | 202401835 |
| Hager Ahmed     | 202400807 |
| Aya Arafa       | 202401194 |
| Maram Osama     | 202402447 |

## Run locally (Windows)

```
cd src
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe init_data.py
.\venv\Scripts\python.exe app.py
```

On macOS or Linux use `venv/bin/python` instead of `.\venv\Scripts\python.exe`.

Open http://127.0.0.1:5000. `init_data.py --reset` restores the sample data from `src/seed/`.

## Run with Docker

```
docker build -t bridgebudget .
docker run -p 5000:5000 -e SECRET_KEY=change-me bridgebudget
```

Open http://127.0.0.1:5000. The container copies the sample data into `src/data/` when it starts.

## Demo accounts

| Email | Password |
|---|---|
| demo@bridgebudget.com | Demo1234 |
| second@bridgebudget.com | Demo1234 |

The sample expenses, income, budget limits and savings goals belong to the first account.

## Tests

From the project root:

```
pip install -r src/requirements.txt
pytest
```

GitHub Actions (`.github/workflows/ci.yml`) runs every test with coverage and builds the Docker image on every push and pull request.

## Repository structure

| Folder | Contents |
|---|---|
| `src/` | Application code: `models/`, `repositories/`, `controllers/`, `templates/`, `static/`, `seed/` |
| `tests/` | Unit and integration tests |
| `deployment/` | Deployment instructions (`deployment/README.md`), backup, restore and load-test scripts |
| `docs/` | SRS, design document and final report |

## Documents

- [Software Requirements Specification](docs/CSAI203_SRS_team00_202401835.pdf)
- [Design Document](docs/CSAI203_Design_Team00_202401835.pdf)
- [Data schema](docs/data_schema.md)
