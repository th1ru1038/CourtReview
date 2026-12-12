"""Load one season of NBA Last Two Minute data into the courtreview database.

Run:  .venv/bin/python db/load_l2m.py data/L2M_stats_nba.csv
"""
import csv
import html
import sys
from pathlib import Path

import mysql.connector

ROOT = Path(__file__).resolve().parent.parent
SEASON = "2025"  # 2024-25

# L2M code -> (original call, NBA verdict). Any other value means unknown.
DECISIONS = {
    "CC": ("Whistle", "Correct"),
    "IC": ("Whistle", "Incorrect"),
    "CNC": ("No whistle", "Correct"),
    "INC": ("No whistle", "Incorrect"),
}


def value(text):
    """Turn the file's blanks into NULL and codes like &apos; into characters."""
    text = html.unescape(text).strip()
    return None if text in ("", "NA") else text


def connect():
    env = dict(
        line.split("=", 1) for line in (ROOT / ".env").read_text().splitlines() if line
    )
    return mysql.connector.connect(
        host=env["DB_HOST"],
        database=env["DB_NAME"],
        user=env["DB_USER"],
        password=env["DB_PASSWORD"],
    )


def main(csv_path):
    with open(csv_path, newline="", encoding="utf-8") as file:
        rows = [row for row in csv.DictReader(file) if row["season"] == SEASON]

    db = connect()
    cur = db.cursor()
    cur.execute("SELECT COUNT(*) FROM game")
    if cur.fetchone()[0]:
        raise SystemExit("The database already has games. Nothing loaded.")

    seen, games, types = set(), set(), {}
    cases = reviews = duplicates = untyped = 0

    # The connector escapes each %s value (a quote becomes \') before
    # filling it in, so a value from the file can never be run as SQL.
    # Nothing is saved until commit(), so a failed load leaves no partial data.
    for row in rows:
        whole_row = tuple(row.values())
        if whole_row in seen:
            duplicates += 1
            continue
        seen.add(whole_row)

        pair = (value(row["call"]), value(row["type"]))
        if None in pair:
            untyped += 1
            continue

        if row["gid"] not in games:
            cur.execute(
                "INSERT INTO game VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    row["gid"], row["date"], row["home"], row["away"],
                    int(row["home_score"]), int(row["away_score"]),
                    int(row["season"]), row["playoff"] == "TRUE",
                ),
            )
            games.add(row["gid"])

        if pair not in types:
            cur.execute(
                "INSERT INTO incident_type (call_name, type_name) VALUES (%s, %s)", pair
            )
            types[pair] = cur.lastrowid

        original_call, verdict = DECISIONS.get(row["decision"], (None, None))
        cur.execute(
            "INSERT INTO incident_case (game_id, type_id, period, time_remaining,"
            " committing, committing_team, disadvantaged, disadvantaged_team,"
            " original_call) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                row["gid"], types[pair], row["period"], row["time"],
                value(row["committing"]), value(row["committing_team"]),
                value(row["disadvantaged"]), value(row["disadvantaged_team"]),
                original_call,
            ),
        )
        cases += 1

        if verdict:
            cur.execute(
                "INSERT INTO review (case_id, reviewer, verdict, reason)"
                " VALUES (%s, %s, %s, %s)",
                (cur.lastrowid, "NBA L2M", verdict, value(row["comments"])),
            )
            reviews += 1

    db.commit()
    db.close()
    print(f"Rows for season {SEASON}: {len(rows)}")
    print(f"Skipped: {duplicates} exact copies, {untyped} with no type")
    print(f"Loaded: {len(games)} games, {len(types)} types, {cases} cases, {reviews} reviews")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: load_l2m.py <path to L2M csv>")
    main(sys.argv[1])
