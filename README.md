# GitHub Activity Analyzer

Which programming languages are growing on GitHub? Which projects do the most people work on? And how much of the activity is just bots?

This project answers those questions with a sample of public GitHub events from January to September 2025. It downloads the raw data, cleans it, works out the numbers, and shows them on a small dashboard.

![The dashboard, with the main finding at the top and a chart of language trends below it](docs/dashboard-people.png)

The main finding is at the top of the page. Click a language to highlight it in the charts, or switch bots on to see how much they change the results.

## What I found

The sample has 7,539,220 events and 263,138 newly opened pull requests. The language numbers below count people only, without bots.

- **TypeScript is the most used language in new pull requests.** Its share went from 15.9% in January to 18.7% in September.
- **Python is growing, and AI coding tools are a big part of it.** Comparing January–March with July–September, Python went from 12.3% to 14.3%. Without pull requests that look like they come from AI coding tools, it only reaches 13.1%.
- **Java and Go lost share.** Java went from 8.0% to 6.3%, and Go from 4.7% to 3.8%. This held in every check I made.
- **Bots do a lot.** They made 30.1% of all events and opened 39.9% of the pull requests.
- **One bot can change the whole picture.** On 10 September, Dependabot opened 13,865 pull requests in JavaScript repositories in a single hour. With bots included, JavaScript jumps from 10.1% in August to 41.8% in September. Without bots, it stays between 11% and 13% from January to September. This is why the dashboard starts with bots switched off.
- **Hidden test accounts can fool you too.** At first, HTML looked like the fastest growing language. But about half of its pull requests came from 21 accounts that Amazon uses for automatic tests. They now count as bots, and HTML has a share of about 5%, not 10%.
- **The "busiest" repositories are mostly scripts.** When repositories are ranked by number of events, 19 of the top 20 have only one user. Ranked by different users, the top three are `llvm/llvm-project`, `NixOS/nixpkgs` and `home-assistant/core`.

With bots switched on, the headline and the charts change:

![The dashboard with bots included, where JavaScript jumps in September](docs/dashboard-with-bots.png)

## How it works

```
GH Archive → download → clean → analyze → PostgreSQL → FastAPI → React dashboard
```

| Step | What it does | Where |
|---|---|---|
| Download | Gets 36 files (3.66 GB) and skips the ones you already have | `spark/download.py` |
| Clean | Keeps the useful columns, removes duplicates, marks bots, saves Parquet files by date | `spark/clean.py`, with the bot rule in `spark/bots.py` |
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
- **The files have about a third fewer events from June.** The data source started missing many more events on 23 May 2025. See [below](#why-are-there-fewer-events-from-june). Compare shares (%), not raw counts.
- **Language means the main language of the repository**, not the language of the code in the pull request. Between 12% and 13% of the pull requests opened by people have no language. They are counted as "Unknown" and are not shown on the charts.
- **The bot rule is simple.** An account is a bot if its name ends in `[bot]`, or if it is one of the Amazon test accounts, like `aws-aemilia-pdx`. Many other scripts run under normal accounts, so the real share of automatic activity is higher.
- **Small languages can change by chance.** The lists of growing and shrinking languages compare January–March with July–September. A language needs at least 500 opened pull requests in those months to be listed. If it has fewer than 1,000, it gets a striped bar and a star (*).

## Why are there fewer events from June?

**Short answer:** GH Archive began to miss many more events than before. People did not suddenly do less on GitHub. I could not find out what caused the change on that day.

**What the data shows**

- **It happened within about an hour.** The hourly files get smaller on Friday 23 May 2025, between 16:00 and 18:00 UTC, and they stay smaller.
- **Everything drops together.** From May to June, events by bots fall by 39% and events by people by 36%. All 15 event types fall. Busy hours lose the most: 41% at 12:00 UTC, but 29% at 00:00.
- **No file is cut off.** All 36 files match the size and checksum from the server, and every minute has events. But the June to September files have small holes. In those files, 10% to 14% of all seconds have no events. From January to May it was never more than 0.2%.
- **GitHub itself did not slow down.** Every event has a number that goes up over time. These numbers kept rising as fast as before, or a little faster.

**What other people found**

- Other users reported [the same drop on the same date](https://github.com/igrigorik/gharchive.org/issues/310).
- The Google Open Source Blog says GH Archive [should not be used to measure volume](https://opensource.googleblog.com/2026/09/how-much-should-you-trust-your-oss-data.html), and estimates that it has caught only about half of the events since 2025.
- The likely weak point is how GH Archive collects data. [Its program](https://github.com/igrigorik/gharchive.org/blob/master/crawler/crawler.rb) asks GitHub for one page of new events, waits 0.75 seconds, and asks again. GitHub gives [at most 100 events per page](https://docs.github.com/en/rest/activity/events), so anything beyond that can be missed. This fits the pattern, but it does not explain why the loss jumped on that day.

**What I could not explain**

- The program was [changed on 25 May](https://github.com/igrigorik/gharchive.org/commit/f1f4200e), but the drop started two days earlier.
- GitHub had [a short problem](https://www.githubstatus.com/history?page=7) on 23 May from 17:40 to 18:30 UTC, but the files were already smaller before that, and they never recovered.
- I found no GitHub announcement about a change on that date.

### Do the language results still hold?

Mostly, yes. I removed about a third of the January to May events in a similar way, as a test. No top language moved by more than 0.1 points, so this kind of loss does not create false trends. It cannot rule out every other kind of loss.

These are the changes in share, for people only:

| Language | Jan–Mar to Jul–Sep | Jan–May to Jun–Sep | Before the drop: Jan–Feb to Apr–May | After the drop: Jun–Jul to Aug–Sep | Does it hold? |
|---|---|---|---|---|---|
| TypeScript | +13% | +9% | +2% | +11% | Yes. Most of the growth comes after June |
| Python | +17% | +19% | -1% | -5% | Partly. It is one jump between May and June |
| Java | -22% | -16% | -2% | -9% | Yes |
| Go | -19% | -12% | -8% | -12% | Yes |
| HTML | +11% | +9% | +1% | +6% | Weak. Without AI tools it is only +2% |
| JavaScript | +3% | +2% | +2% | +8% | No clear change |

- **Python's jump is at the same time as the data problem, but AI tools explain much of it.** Pull requests from branches starting with `codex/`, the name OpenAI's Codex tool uses, went from 0% in May to 12.1% in June. Many of them are in Python. Without AI tools, Python's growth falls from 17% to 7%.
- **Smaller languages are too close to call.** HCL, Dart, Vue and Swift are in the list of growing languages, but with a star (*). They have few pull requests, and their changes are not the same across the four hours of the day, so they may be chance.
- **Ruby, C and Jupyter Notebook also lost share**, by 26%, 18% and 15%. They fell in all four hours of the day.

I made these checks once, by hand. They are not part of the workflow. The dashboard leaves out the Amazon test accounts when bots are off, but it still includes pull requests made with AI tools.

## Data

The data comes from [GH Archive](https://www.gharchive.org/), which records public GitHub events. I only use data from before October 2025.

## License

The code is under the [MIT License](LICENSE).

The dashboard uses two free fonts, Gabarito and Atkinson Hyperlegible Next. Both are under the SIL Open Font License, and their license files are in [`frontend/public/licenses`](frontend/public/licenses).
