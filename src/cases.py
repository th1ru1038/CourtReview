"""Add, edit and delete officiating cases (Stage 2, requirement 1).

A case is one row in incident_case. Its first review is saved with it.
Every value from the user goes through a %s placeholder in a prepared
statement: MySQL gets the query first and the values separately.
"""
import re
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from auth import check_csrf, templates
from db import connect

# Every form submitted to these pages must carry the session's CSRF token.
router = APIRouter(prefix="/cases", dependencies=[Depends(check_csrf)])

# These match the ENUM columns in db/schema.sql.
ORIGINAL_CALLS = ["Whistle", "No whistle"]
VERDICTS = ["Correct", "Incorrect"]

FIELDS = [
    "game_id", "type_id", "period", "time_remaining", "committing",
    "disadvantaged", "original_call", "reviewer", "verdict", "reason",
    "version",  # edit form only: which version of the case the editor opened
]


async def form_values(request: Request):
    """Read the submitted form as a dict of trimmed text."""
    form = await request.form()
    return {name: str(form.get(name, "")).strip() for name in FIELDS}


def load_choices(cur):
    """Read the game and incident type drop-down choices from the database."""
    cur.execute(
        "SELECT game_id, game_date, away_team, home_team FROM game"
        " ORDER BY game_date DESC, game_id"
    )
    games = cur.fetchall()
    cur.execute(
        "SELECT type_id, call_name, type_name FROM incident_type"
        " ORDER BY call_name, type_name"
    )
    return games, cur.fetchall()


def find_problems(values, games, types):
    """Return a list of messages. An empty list means the form can be saved."""
    problems = []
    if values["game_id"] not in {g["game_id"] for g in games}:
        problems.append("Choose a game.")
    if values["type_id"] not in {str(t["type_id"]) for t in types}:
        problems.append("Choose an incident type.")
    if not re.fullmatch(r"Q([1-9]|10)", values["period"]):
        problems.append("Period must look like Q4 (Q5 is the first overtime).")
    if not re.fullmatch(r"[0-5][0-9]:[0-5][0-9](\.[0-9])?", values["time_remaining"]):
        problems.append("Time must look like 01:23.4 or 01:23.")
    for name in ("committing", "disadvantaged"):
        if len(values[name]) > 80:
            problems.append("Player names can be at most 80 characters.")
    if values["original_call"] not in ["", *ORIGINAL_CALLS]:
        problems.append("Choose a valid original call.")
    if not 1 <= len(values["reviewer"]) <= 80:
        problems.append("Enter a reviewer name (at most 80 characters).")
    if values["verdict"] not in VERDICTS:
        problems.append("Choose a verdict.")
    if len(values["reason"]) > 2000:
        problems.append("The reason can be at most 2000 characters.")
    return problems


def case_values(values):
    """Values for the incident_case columns, in order. Blank becomes NULL."""
    return (
        values["game_id"], int(values["type_id"]), values["period"],
        values["time_remaining"], values["committing"] or None,
        values["disadvantaged"] or None, values["original_call"] or None,
    )


def first_review_id(cur, case_id):
    cur.execute("SELECT MIN(review_id) AS id FROM review WHERE case_id = %s", (case_id,))
    return cur.fetchone()["id"]


def fetch_case(cur, case_id):
    """Return one case with its first review, or raise 'not found'."""
    cur.execute(
        "SELECT c.*, g.game_date, g.away_team, g.home_team, t.call_name, t.type_name,"
        " r.reviewer, r.verdict, r.reason,"
        " (SELECT COUNT(*) FROM review WHERE case_id = c.case_id) AS review_count"
        " FROM incident_case AS c"
        " JOIN game AS g ON g.game_id = c.game_id"
        " JOIN incident_type AS t ON t.type_id = c.type_id"
        " LEFT JOIN review AS r ON r.review_id ="
        "   (SELECT MIN(review_id) FROM review WHERE case_id = c.case_id)"
        " WHERE c.case_id = %s",
        (case_id,),
    )
    case = cur.fetchone()
    if case is None:
        raise HTTPException(404, "That case does not exist.")
    return case


def report_link(cur, case_id):
    """Address of the report filtered to this case's type and game date."""
    case = fetch_case(cur, case_id)
    return "/admin?" + urlencode({
        "type_id": case["type_id"],
        "date_from": case["game_date"],
        "date_to": case["game_date"],
        "saved": case_id,
    })


def show_form(request, case_id, values, games, types, problems):
    return templates.TemplateResponse(
        request,
        "case_form.html",
        {
            "case_id": case_id,
            "values": values,
            "games": games,
            "types": types,
            "original_calls": ORIGINAL_CALLS,
            "verdicts": VERDICTS,
            "problems": problems,
        },
        status_code=400 if problems else 200,
    )


# ---------- Go to a case by number ----------

@router.get("/go")
def go_to_case(case_id: str = ""):
    # Accept only a positive whole number of at most 9 digits.
    if not re.fullmatch(r"[1-9][0-9]{0,8}", case_id):
        return RedirectResponse("/admin?bad_number=1", status_code=303)
    db = connect()
    try:
        cur = db.cursor(prepared=True)
        cur.execute("SELECT 1 FROM incident_case WHERE case_id = %s", (int(case_id),))
        found = cur.fetchone() is not None
    finally:
        db.close()
    address = f"/cases/{case_id}/edit" if found else f"/admin?missing={case_id}"
    return RedirectResponse(address, status_code=303)


# ---------- Add ----------

@router.get("/new")
def new_form(request: Request):
    db = connect()
    try:
        games, types = load_choices(db.cursor(prepared=True, dictionary=True))
    finally:
        db.close()
    return show_form(request, None, dict.fromkeys(FIELDS, ""), games, types, [])


@router.post("/new")
def create(request: Request, values: dict = Depends(form_values)):
    db = connect()
    try:
        cur = db.cursor(prepared=True, dictionary=True)
        games, types = load_choices(cur)
        problems = find_problems(values, games, types)
        if problems:
            return show_form(request, None, values, games, types, problems)

        # One transaction: the case and its review are saved together or not at all.
        cur.execute(
            "INSERT INTO incident_case (game_id, type_id, period, time_remaining,"
            " committing, disadvantaged, original_call)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)",
            case_values(values),
        )
        case_id = cur.lastrowid
        cur.execute(
            "INSERT INTO review (case_id, reviewer, verdict, reason)"
            " VALUES (%s, %s, %s, %s)",
            (case_id, values["reviewer"], values["verdict"], values["reason"] or None),
        )
        db.commit()
        return RedirectResponse(report_link(cur, case_id), status_code=303)
    finally:
        db.close()  # closing without commit() discards unsaved changes


# ---------- Edit ----------

@router.get("/{case_id}/edit")
def edit_form(request: Request, case_id: int):
    db = connect()
    try:
        cur = db.cursor(prepared=True, dictionary=True)
        case = fetch_case(cur, case_id)
        games, types = load_choices(cur)
    finally:
        db.close()
    values = {n: "" if case[n] is None else str(case[n]) for n in FIELDS}
    return show_form(request, case_id, values, games, types, [])


@router.post("/{case_id}/edit")
def update(request: Request, case_id: int, values: dict = Depends(form_values)):
    db = connect()
    try:
        cur = db.cursor(prepared=True, dictionary=True)
        fetch_case(cur, case_id)
        games, types = load_choices(cur)
        problems = find_problems(values, games, types)
        if not values["version"].isdigit():
            problems.append("This form is missing its version. Reload the page.")
        if problems:
            return show_form(request, case_id, values, games, types, problems)

        # Optimistic locking: save only if nobody else saved since this editor
        # opened the page, and move the version on by one.
        # Team codes are not on the form, so they are left unchanged.
        cur.execute(
            "UPDATE incident_case SET game_id = %s, type_id = %s, period = %s,"
            " time_remaining = %s, committing = %s, disadvantaged = %s,"
            " original_call = %s, version = version + 1"
            " WHERE case_id = %s AND version = %s",
            (*case_values(values), case_id, int(values["version"])),
        )
        if cur.rowcount == 0:  # someone else saved first: change nothing
            db.rollback()
            return show_form(request, case_id, values, games, types, [
                "Someone else changed this case while you were editing."
                " Nothing was saved. Reload the page to see their changes."
            ])
        review = (values["reviewer"], values["verdict"], values["reason"] or None)
        review_id = first_review_id(cur, case_id)
        if review_id is None:  # a few imported cases have no review yet
            cur.execute(
                "INSERT INTO review (reviewer, verdict, reason, case_id)"
                " VALUES (%s, %s, %s, %s)",
                (*review, case_id),
            )
        else:
            cur.execute(
                "UPDATE review SET reviewer = %s, verdict = %s, reason = %s"
                " WHERE review_id = %s",
                (*review, review_id),
            )
        db.commit()
        return RedirectResponse(report_link(cur, case_id), status_code=303)
    finally:
        db.close()


# ---------- Delete ----------

@router.get("/{case_id}/delete")
def confirm_delete(request: Request, case_id: int):
    db = connect()
    try:
        case = fetch_case(db.cursor(prepared=True, dictionary=True), case_id)
    finally:
        db.close()
    return templates.TemplateResponse(request, "case_delete.html", {"case": case})


@router.post("/{case_id}/delete")
def delete(case_id: int):
    db = connect()
    try:
        cur = db.cursor(prepared=True, dictionary=True)
        case = fetch_case(cur, case_id)
        # The database removes this case's reviews too (ON DELETE CASCADE).
        cur.execute("DELETE FROM incident_case WHERE case_id = %s", (case_id,))
        db.commit()
    finally:
        db.close()
    query = urlencode({
        "type_id": case["type_id"],
        "date_from": case["game_date"],
        "date_to": case["game_date"],
        "deleted": case_id,
    })
    return RedirectResponse(f"/admin?{query}", status_code=303)
