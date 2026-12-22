# GitHub Activity Analyzer

Which programming languages are growing on GitHub? Which projects do the most people work on? And how much of the activity is just bots?

This project answers those questions with a sample of public GitHub events from January to September 2025. It downloads the raw data, cleans it, works out the numbers, and shows them on a small dashboard.

![The dashboard, showing people only](docs/dashboard-people.png)

## What I found

The sample has 7,539,220 events and 263,138 newly opened pull requests. The language numbers below count people only, without bots.

- **TypeScript is the most used language in new pull requests.** Its share went from 15.4% in January to 17.7% in September.
- **Python and HTML are growing.** Comparing January–March with July–September, Python went from 11.8% to 13.6%, and HTML from 8.6% to 10.1%.
- **Java and Go lost share.** Java went from 7.7% to 6.0%, and Go from 4.5% to 3.6%.
- **Bots do a lot.** They made 29.4% of all events and opened 36.9% of the pull requests.
- **One bot can change the whole picture.** On 10 September, Dependabot opened 13,865 pull requests in JavaScript repositories in a single hour. With bots included, JavaScript jumps from 10.1% in August to 41.8% in September. Without bots, it stays between 10% and 12% all year. This is why the dashboard starts with bots switched off.
- **The "busiest" repositories are mostly scripts.** When repositories are ranked by number of events, 19 of the top 20 have only one user. Ranked by different users, the top three are `llvm/llvm-project`, `NixOS/nixpkgs` and `home-assistant/core`.

![The dashboard with bots included](docs/dashboard-with-bots.png)

## How it works

```
GH Archive → download → clean → analyze → PostgreSQL → FastAPI → React dashboard
```

| Step | What it does | Where |
|---|---|---|
| Download | Gets 36 files (3.66 GB) and skips the ones you already have | `spark/download.py` |
| Clean | Keeps the useful columns, removes duplicates, marks bots, saves Parquet files by date | `spark/clean.py` |
| Analyze | Builds five small summary tables | `spark/analyze.py` |
| Load | Puts the tables into PostgreSQL | `database/load.py` |
| Backend | A read-only API, made with FastAPI | `backend/` |
| Frontend | The dashboard, made with React and Recharts | `frontend/` |
| Airflow | Runs download, clean, analyze and load in order | `airflow/` |

Every step can be run again safely. It replaces the old result and never adds the same data twice.

## How to run it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) and about 10 GB of free disk space.

**1. Set a password.** Copy `.env.example` to `.env`, then change the password inside.

**2. Start the database, backend and dashboard:**

```
docker compose up -d --build
```

**3. Fill the database.** The first time, it is empty. Airflow can do all the work:

```
docker compose --profile airflow up -d --build
docker compose exec airflow airflow dags unpause github_activity
docker compose exec airflow airflow dags trigger github_activity
```

This downloads 3.66 GB, so the time depends on your internet connection.

**4. Open the dashboard** at http://localhost:3000. Refresh the page when the workflow is finished.

| Page | Address |
|---|---|
| Dashboard | http://localhost:3000 |
| API documentation | http://localhost:8000/docs |
| Airflow | http://localhost:8081 |

The Airflow user name is `admin`. To see its password:

```
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
```

To stop everything, run `docker compose --profile airflow down`. Your data is kept.

### Without Airflow

You can also run the steps yourself. You need Python 3.11 and Java 17.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python spark/download.py
python spark/clean.py
python spark/analyze.py
python database/load.py
```

On Windows, Spark also needs `winutils.exe` and `hadoop.dll` in `C:\hadoop\bin`. I used version 3.3.6 from [cdarlint/winutils](https://github.com/cdarlint/winutils). They are not official files, so scan them before you use them.

### Tests

The database must be running for the backend tests.

```
pip install -r backend/requirements-dev.txt
python -m pytest tests
python -m pytest backend/tests
```

## Limits

- **It is a small sample.** It covers four hours (00:00, 06:00, 12:00 and 18:00 UTC) on one Wednesday each month. A different day could give different numbers, and small changes may be chance.
- **The files have fewer events from June.** There are about 980,000 to 1,040,000 events per day in the sample until May, and about 620,000 to 640,000 after that. All the main event types drop at the same time. I don't know the reason, so I compare shares (%) and not raw counts.
- **Language means the main language of the repository**, not the language of the code in the pull request. About 12% of the pull requests opened by people have no language. They are counted as "Unknown" and are not shown on the charts.
- **Only accounts with names ending in `[bot]` count as bots.** Many scripts run under normal accounts, so the real share of automatic activity is higher.
- **Languages with fewer than 500 opened pull requests** in the two periods together are left out of the growth list.

## Data

The data comes from [GH Archive](https://www.gharchive.org/), which records public GitHub events. I only use data from before October 2025.
