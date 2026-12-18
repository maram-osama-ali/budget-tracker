# Deployment

## Files

| File | Purpose |
|---|---|
| `../Dockerfile` | Builds the application image (Python 3.12) |
| `../.env.example` | Environment variables to set |
| `backup.py` | Back up and restore the CSV data folder |
| `run_backup.py` | Runs one backup of `src/data` into `deployment/backups` |
| `load_test.py` | Load test used for NFR-1 |

## Environment variables

| Variable | Value | Needed |
|---|---|---|
| `SECRET_KEY` | a long random string | always in production |
| `APP_ENV` | `production` | to use `ProductionConfig` (stops start-up without `SECRET_KEY`) |

## Run with Docker (from the project root)

```
docker build -t bridgebudget .
docker run -d --name bridgebudget -p 5000:5000 -e APP_ENV=production -e SECRET_KEY=change-me -v bridgebudget-data:/app/src/data bridgebudget
```

Open http://127.0.0.1:5000. The volume keeps the data when the container is removed. On first start the container copies the sample data from `src/seed`.

Stop and start again:

```
docker stop bridgebudget
docker start bridgebudget
```

## Run without Docker

```
cd src
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe init_data.py
.\venv\Scripts\python.exe app.py
```

## Daily backup (NFR-5)

One backup, from the project root:

```
python deployment/run_backup.py
```

Every day at 02:00 on Windows:

```
schtasks /create /sc daily /st 02:00 /tn BridgeBudgetBackup /tr "C:\path\to\budget-tracker-main\src\venv\Scripts\python.exe C:\path\to\budget-tracker-main\deployment\run_backup.py"
```

Every day at 02:00 on Linux (cron):

```
0 2 * * * cd /path/to/budget-tracker-main && python deployment/run_backup.py
```

Restore the latest backup:

```
python -c "from deployment.backup import restore_latest; restore_latest('deployment/backups', 'src/data')"
```

## Load test (NFR-1)

Start the app, then from the project root:

```
python deployment/load_test.py http://127.0.0.1:5000 50 5
```

Arguments: address, number of users, rounds per user.
