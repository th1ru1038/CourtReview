# CourtReview

A web app for looking into questionable NBA calls, built on the 2024-25 Last Two Minute (L2M)
reports. Referees and analysts can filter past cases, see whether the NBA judged each call
correct, and add, edit or delete cases. CS 348 project.

**Live app:** https://courtreview-2datcl.uc.r.appspot.com (sign in with a `@purdue.edu` address;
a 6-digit code is emailed, so check junk mail)

**Stack:** Python, FastAPI, Jinja2, MySQL 8.4, Google App Engine and Cloud SQL.

## Features

- **Case report:** filter by category, type, verdict and game dates, with counts of matching,
  correct and incorrect cases and the 50 newest matches
- **Add, edit, delete** a case and its review
- **Go to a case** by its number
- **Drop-downs** for category, type, verdict and game, all read from the database
- **Purdue-only login** with a one-time email code

## Run it locally

You need Python 3 (developed on 3.13) and a running MySQL server. Commands are for macOS or
Linux.

```bash
git clone https://github.com/th1ru1038/CourtReview.git
cd CourtReview
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Creates the database, tables, indexes, a limited app account and .env.
# If your MySQL root account has a password, set MYSQL_ROOT_PASSWORD first.
.venv/bin/python db/setup_db.py

# Download the data (about 51 MB) and load the 2024-25 season.
mkdir -p data
curl -L -o data/L2M_stats_nba.csv https://atlhawksfanatic.github.io/L2M/1-tidy/L2M/L2M_stats_nba.csv
.venv/bin/python db/load_l2m.py data/L2M_stats_nba.csv

.venv/bin/python -m uvicorn app:app --app-dir src
```

Open http://127.0.0.1:8000. Locally no email is sent: enter any `@purdue.edu` address and the
code is printed in the terminal.

## Project structure

```
src/app.py        Startup, login check, and the case report
src/cases.py      Add, edit, delete and case lookup
src/auth.py       Email-code login and CSRF protection
src/db.py         Database connection and isolation level
src/templates/    Pages
src/static/       Styles and scripts
db/schema.sql     Tables and indexes
db/setup_db.py    One-time database setup
db/load_l2m.py    Data loader
deploy.sh         Deploys to App Engine
docs/             Assignment, design notes and roadmap
```

## Database design

| Table | One row is | Key columns |
|---|---|---|
| `game` | a game | `game_id` (primary key), date, teams, score |
| `incident_type` | a kind of call, such as FOUL: SHOOTING | `type_id` (primary key), unique (`call_name`, `type_name`) |
| `incident_case` | one play under review | `case_id` (primary key), `game_id` and `type_id` (foreign keys), period, time, players, original call, `version` |
| `review` | one judgment of a case | `review_id` (primary key), `case_id` (foreign key, deletes with its case), reviewer, verdict, reason |
| `login_code` | one emailed login code | hash of the code, expiry, attempts |

The loaded season has 423 games, 44 incident types, 7,159 cases and 7,157 reviews.

## SQL injection protection

Every query that takes user input uses a **prepared cursor** (`prepared=True`): MySQL receives
the query with `%s` slots, and the values are sent separately, so input cannot change the query.

- The report's `WHERE` clause is built only from fixed condition strings (`build_filters` in
  `src/app.py`); values go in a separate list.
- Numbers and dates are parsed before the query runs, and form values are checked in
  `src/cases.py`.
- Forms carry a CSRF token, and the app's database account can read and change rows but cannot
  create or drop tables.

## Indexes

| Index | Query or feature it supports |
|---|---|
| `idx_game_date (game_date DESC, game_id, away_team, home_team)` | The report's date filter, and the game drop-down on the add and edit form (read in index order, with no sort or table lookups) |
| `idx_review_verdict (verdict)` | The verdict drop-down on every report visit |
| `idx_login_email_time (email, created_at)` | Login: counting an address's recent codes and finding the newest one |
| Unique (`call_name`, `type_name`) | The category and type drop-downs, and the category filter |
| Foreign keys on `incident_case` and `review` | The report's joins and finding each case's first review |
| Primary keys | Opening, editing and deleting a case by number |

`EXPLAIN` on the local database showed the difference:

- **A seven-day date filter:** a range scan estimated at 14 games, against 423 without the index
- **The verdict drop-down:** about 3 index entries, against about 7,200 rows and a temporary
  table without the index

## Transactions and concurrency

- The isolation level is **`REPEATABLE READ`** (`src/db.py`), so the report's counts and case
  list read the same snapshot and agree. `SERIALIZABLE` would make searches lock rows and hold
  up people saving.
- A case and its review are inserted or updated in **one transaction**. If something fails
  before the commit, neither is saved.
- **Lost updates** are prevented with a version number: an edit saves only if the case still has
  the version the editor opened. Otherwise nothing changes and the editor is asked to reload.
- A login guess is counted and limited in a single statement, so two guesses at once cannot
  both get past the limit.

## Deployment

The app runs on App Engine (`app.base.yaml`) with a Cloud SQL MySQL database reached through a
private socket, with no authorized networks. `deploy.sh` reads secrets from a `.env.cloud` file
that is not in Git, deploys, and removes the temporary config. It assumes the Google Cloud
project and database already exist.

## Limits

- L2M reports cover only the last minutes of close games, so this is not every NBA call.
- Case comparison, planned as a feature, is not built yet.
- There are no automated tests in the repository.

Data source: [atlhawksfanatic/L2M](https://github.com/atlhawksfanatic/L2M) (MIT license).

## AI Usage

**Tools:** Claude Code with the VibeWise learning plugin (database and backend), Codex (front-end
redesign, login flow, deployment checks and debugging) and ChatGPT (early ideas and planning).

**What AI assisted with:** much of the schema, SQL, application code, pages, tests,
documentation (including this README) and explanations of concepts.

**My part:** I set the project direction, reviewed options and made or approved the engineering
choices, including the separate incident type and review tables, linked drop-downs, App Engine
with Cloud SQL, the Purdue-only login, and indexing every drop-down query after re-checking the
course FAQ. I also accepted some AI proposals, such as field rules and `REPEATABLE READ` with a
version check. I identified the lost-update problem.

**How I verified and changed the output:**

- Checked the live email-code login and added, edited and deleted cases on the deployed app
- Caught a sign-in server error, which was then fixed and rechecked
- Compared index use with `EXPLAIN`, and tested two editors saving the same case
- Read the MySQL documentation on foreign keys, prepared statements and isolation levels
- Ran my own queries, checked the loaded data, and asked for interface changes after using the app
