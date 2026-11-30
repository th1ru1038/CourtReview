# CourtReview schema

Status as of 2026-11-30: the core tables below exist in MySQL and hold the 2024-25
season of NBA Last Two Minute (L2M) data. A web app searches the cases and adds, edits and
deletes them. Table definitions: [`db/schema.sql`](../db/schema.sql).

## Core tables (built)

```
game 1 --< incident_case >-- 1 incident_type
                 1
                 └--< review
```

| Table | One row is | Primary key | Foreign keys |
|---|---|---|---|
| `game` | One game | `game_id` | none |
| `incident_type` | One (call, type) pair | `type_id` (pair is unique) | none |
| `incident_case` | One L2M decision | `case_id` | `game_id`, `type_id` |
| `review` | One verdict on a case | `review_id` | `case_id` |

### Rules

- A case needs a game and an incident type. A review needs a case, reviewer and verdict.
- Players, teams, review reason and original call may be blank. A case may have no reviews.
- A verdict is `Correct` or `Incorrect`. Imported reviews have the reviewer `NBA L2M`.
- Deleting a case deletes its reviews. A game or type in use cannot be deleted.
- There is no final ruling separate from reviews. This will be reconsidered after trying the app.
- The app shows and edits only a case's first review; it cannot add a second one yet.

### Import

| L2M code | Original call | NBA verdict |
|---|---|---|
| CC | Whistle | Correct |
| IC | Whistle | Incorrect |
| CNC | No whistle | Correct |
| INC | No whistle | Incorrect |
| blank | blank | no review |

Loaded: 423 games, 44 incident types, 7,159 cases, 7,157 reviews. Out of 7,165 source
rows, 2 exact copies and 4 rows with no type were skipped.

## Setup

Requires a running local MySQL server.

```
.venv/bin/python -m pip install -r requirements.txt
mkdir -p data
curl -L -o data/L2M_stats_nba.csv https://atlhawksfanatic.github.io/L2M/1-tidy/L2M/L2M_stats_nba.csv
.venv/bin/python db/setup_db.py
.venv/bin/python db/load_l2m.py data/L2M_stats_nba.csv
mysql -u root courtreview --table < db/search.sql
```

To run the app, then open http://127.0.0.1:8000:

```
.venv/bin/python -m uvicorn app:app --app-dir src --reload
```

Data source: [atlhawksfanatic/L2M](https://github.com/atlhawksfanatic/L2M) (MIT license),
compiled from NBA L2M reports. The file used covers games through 2025-05-13.

## Postponed

Player and team tables are not built yet. Player names and team codes are stored as text
on each case. The design confirmed earlier still stands:

- A team table stores each team once.
- A player-team table keyed on (player, team) keeps past teams.
- A player has an optional current team, which must be one of that player's pairs.
- There is no current-team cache. The order and dates of team changes are not stored,
  and the current team must be updated by hand after a trade.

Also postponed: referees, additional indexes, case comparison, login, and cloud deployment.
See the [roadmap](roadmap.md).

## Open

- How foul point of contact is modeled (no column for it was found in the data)
- How cases will link to players and teams
- Whether to add a final ruling
- Whether to archive past players
