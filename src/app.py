"""CourtReview web app: search historical cases.

Run:  .venv/bin/python -m uvicorn app:app --app-dir src --reload
"""
from datetime import date

import secrets

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from pathlib import Path

from auth import ON_APP_ENGINE, PUBLIC_PATHS, SESSION_SECRET, templates
from auth import router as auth_router
from cases import router as case_router
from db import connect

app = FastAPI()
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(auth_router)  # login and logout pages
app.include_router(case_router)  # add, edit and delete pages


@app.middleware("http")
async def require_login(request: Request, call_next):
    """Send anyone who is not logged in to the login page."""
    if "csrf" not in request.session:  # every visitor gets a CSRF token
        request.session["csrf"] = secrets.token_urlsafe(32)
    if (request.url.path not in PUBLIC_PATHS
            and not request.url.path.startswith("/static/")
            and "email" not in request.session):
        return RedirectResponse("/login", status_code=303)
    return await call_next(request)


# Added after require_login, so it runs first and the session is ready.
# The cookie is signed (it cannot be edited), hidden from page scripts,
# HTTPS-only in the cloud, and expires after 8 hours.
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    max_age=8 * 60 * 60,
    same_site="lax",
    https_only=ON_APP_ENGINE,
)

# Shared by the counts and the list, so both always apply the same filters.
# Each case is joined to its first review only, so it is counted once.
FROM_CASES = """
FROM incident_case AS c
JOIN game          AS g ON g.game_id = c.game_id
JOIN incident_type AS t ON t.type_id = c.type_id
JOIN review        AS r ON r.review_id =
    (SELECT MIN(review_id) FROM review WHERE case_id = c.case_id)
"""


def build_filters(category, type_id, verdict, date_from, date_to):
    """Return the WHERE clause and the values for its %s placeholders.

    Only fixed text goes into the SQL. The cursor is prepared, so MySQL receives
    the query with ? slots first and the user's values separately afterwards;
    a value can never run as SQL.
    """
    conditions = ["1 = 1"]  # always true, so WHERE is valid with no filters
    values = []

    if category:
        conditions.append("t.call_name = %s")
        values.append(category)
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


# The story is public; the case report is available after sign-in.
@app.get("/")
def landing(request: Request):
    return templates.TemplateResponse(request, "landing.html")


@app.get("/admin")
@app.get("/search")
def search(
    request: Request,
    category: str = "",
    type_id: str = "",
    verdict: str = "",
    date_from: str = "",
    date_to: str = "",
    saved: int = 0,
    deleted: int = 0,
    missing: int = 0,
    bad_number: int = 0,
):
    db = connect()
    try:
        cur = db.cursor(prepared=True, dictionary=True)  # each row is a dict: row["verdict"]

        # Drop-down choices come from the database.
        cur.execute(
            "SELECT type_id, call_name, type_name FROM incident_type"
            " ORDER BY call_name, type_name"
        )
        types = cur.fetchall()
        cur.execute("SELECT DISTINCT verdict FROM review ORDER BY verdict")
        verdicts = [row["verdict"] for row in cur.fetchall()]

        summary, cases, error = None, [], None
        if request.url.path in {"/admin", "/search"}:
            try:
                where, values = build_filters(
                    category, type_id, verdict, date_from, date_to
                )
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
                    f" r.reviewer, r.verdict, r.reason {FROM_CASES} {where}"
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
                "category": category,
                "type_id": type_id,
                "verdict": verdict,
                "date_from": date_from,
                "date_to": date_to,
            },
            "summary": summary,
            "cases": cases,
            "error": error,
            "saved": saved,
            "deleted": deleted,
            "missing": missing,
            "bad_number": bad_number,
        },
        status_code=400 if error else 200,
    )
