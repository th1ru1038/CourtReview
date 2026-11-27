"""CourtReview web app: search historical cases.

Run:  .venv/bin/python -m uvicorn app:app --app-dir src --reload
"""
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

from db import connect

app = FastAPI()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

# Shared by the count and the list, so both always apply the same filters.
FROM_CASES = """
FROM incident_case AS c
JOIN game          AS g ON g.game_id = c.game_id
JOIN incident_type AS t ON t.type_id = c.type_id
JOIN review        AS r ON r.case_id = c.case_id
"""


def build_filters(type_id, verdict, date_from, date_to):
    """Return the WHERE clause and the values for its %s placeholders.

    Only fixed text goes into the SQL. What the user chose is sent separately,
    so it can never run as SQL.
    """
    conditions = ["r.reviewer = %s"]
    values = ["NBA L2M"]

    if type_id:
        conditions.append("c.type_id = %s")
        values.append(int(type_id))
    if verdict:
        conditions.append("r.verdict = %s")
        values.append(verdict)
    if date_from:
        conditions.append("g.game_date >= %s")
        values.append(date.fromisoformat(date_from))
    if date_to:
        conditions.append("g.game_date <= %s")
        values.append(date.fromisoformat(date_to))

    return "WHERE " + " AND ".join(conditions), values


# "/" shows the empty form; "/search" shows the form and the results.
@app.get("/")
@app.get("/search")
def search(
    request: Request,
    type_id: str = "",
    verdict: str = "",
    date_from: str = "",
    date_to: str = "",
):
    db = connect()
    try:
        cur = db.cursor(dictionary=True)  # each row is a dict: row["verdict"]

        # Drop-down choices come from the database.
        cur.execute(
            "SELECT type_id, call_name, type_name FROM incident_type"
            " ORDER BY call_name, type_name"
        )
        types = cur.fetchall()
        cur.execute("SELECT DISTINCT verdict FROM review ORDER BY verdict")
        verdicts = [row["verdict"] for row in cur.fetchall()]

        summary, cases, error = None, [], None
        if request.url.path == "/search":
            try:
                where, values = build_filters(type_id, verdict, date_from, date_to)
            except ValueError:
                error = "One of the filters is not a valid number or date."
            else:
                # The three summary cards use the same filters as the list.
                cur.execute(
                    "SELECT COUNT(*) AS total,"
                    " COALESCE(SUM(r.verdict = 'Correct'), 0) AS correct,"
                    " COALESCE(SUM(r.verdict = 'Incorrect'), 0) AS incorrect"
                    f" {FROM_CASES} {where}",
                    values,
                )
                summary = cur.fetchone()
                cur.execute(
                    "SELECT c.case_id, g.game_date, g.away_team, g.home_team,"
                    " t.call_name, t.type_name, c.period, c.time_remaining,"
                    " c.committing, c.disadvantaged, c.original_call,"
                    f" r.verdict, r.reason {FROM_CASES} {where}"
                    " ORDER BY g.game_date DESC, c.case_id LIMIT 50",
                    values,
                )
                cases = cur.fetchall()
    finally:
        db.close()

    return templates.TemplateResponse(
        request,
        "search.html",
        {
            "types": types,
            "verdicts": verdicts,
            "chosen": {
                "type_id": type_id,
                "verdict": verdict,
                "date_from": date_from,
                "date_to": date_to,
            },
            "summary": summary,
            "cases": cases,
            "error": error,
        },
        status_code=400 if error else 200,
    )
