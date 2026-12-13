"""Log in with a one-time code emailed to a Purdue address, and CSRF checks.

Flow: enter a @purdue.edu email -> a 6-digit code is emailed -> enter the code
-> a signed session cookie keeps you logged in for 8 hours.
"""
import hashlib
import hmac
import os
import re
import secrets
import smtplib
import time
from email.message import EmailMessage
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from db import connect, setting

ON_APP_ENGINE = os.environ.get("GAE_ENV", "").startswith("standard")

# Signs the session cookie and keys the code hashes. Locally, a missing secret
# gets a random one (you are logged out on every restart). In the cloud it must
# be set, so a restart never silently changes it.
SESSION_SECRET = setting("SESSION_SECRET")
if not SESSION_SECRET:
    if ON_APP_ENGINE:
        raise RuntimeError("SESSION_SECRET must be set on App Engine.")
    SESSION_SECRET = secrets.token_urlsafe(32)

CODE_MINUTES = 10      # a code works for 10 minutes
MAX_ATTEMPTS = 5       # guesses per code, then it is dead
SENDS_PER_HOUR = 5     # codes per address per hour
RESEND_SECONDS = 60    # wait between codes for one address

# Exactly one @, then exactly purdue.edu at the end (rejects purdue.edu.evil.com).
PURDUE_EMAIL = re.compile(r"[a-z0-9._%+-]+@purdue\.edu")

# Pages anyone may open without logging in.
PUBLIC_PATHS = {"/", "/login", "/login/code", "/login/resend"}


def page_context(request: Request):
    """Values every template can use: the CSRF token and who is logged in."""
    return {
        "csrf_token": request.session.get("csrf", ""),
        "user_email": request.session.get("email"),
    }


templates = Jinja2Templates(
    directory=Path(__file__).parent / "templates", context_processors=[page_context]
)


def hash_code(code):
    return hmac.new(SESSION_SECRET.encode(), code.encode(), hashlib.sha256).hexdigest()


async def check_csrf(request: Request):
    """Refuse any form submission whose hidden token does not match the session.

    Another website can make your browser submit a form here, but it cannot
    read the token, so its submission is refused.
    """
    if request.method != "POST":
        return
    form = await request.form()
    sent = str(form.get("csrf_token", ""))
    expected = request.session.get("csrf", "")
    if not expected or not hmac.compare_digest(sent, expected):
        raise HTTPException(403, "This form expired. Go back, reload the page and try again.")


def send_code(email, code):
    host = setting("MAIL_HOST")
    if not host:
        if ON_APP_ENGINE:
            raise HTTPException(503, "Email is not set up, so codes cannot be sent.")
        # Local testing only: show the code in the terminal instead of emailing it.
        print(f"[local login] code for {email}: {code}", flush=True)
        return
    message = EmailMessage()
    message["From"] = setting("MAIL_FROM")
    message["To"] = email
    message["Subject"] = f"Your CourtReview code: {code}"
    message.set_content(
        f"Your CourtReview login code is {code}.\n"
        f"It works once, for {CODE_MINUTES} minutes.\n"
        "If you did not ask for it, ignore this email."
    )
    with smtplib.SMTP(host, int(setting("MAIL_PORT") or 587), timeout=15) as smtp:
        smtp.starttls()
        smtp.login(setting("MAIL_USER"), setting("MAIL_PASSWORD"))
        smtp.send_message(message)


router = APIRouter(dependencies=[Depends(check_csrf)])


def show(request, page, problem="", status=200, **extra):
    return templates.TemplateResponse(
        request, page, {"problem": problem, **extra}, status_code=status
    )


def code_page(request, problem="", status=200, notice=""):
    """Show the code step with the remaining resend wait for this browser."""
    sent_at = request.session.get("code_sent_at", 0)
    retry_after = min(RESEND_SECONDS, max(0, RESEND_SECONDS - int(time.time() - sent_at)))
    return show(request, "login_code.html", problem, status,
                email=request.session["pending_email"],
                retry_after=retry_after, notice=notice)


def issue_code(request, email):
    """Apply the same database-enforced send limits to first send and resend."""
    db = connect()
    try:
        cur = db.cursor(prepared=True, dictionary=True)
        cur.execute(
            "SELECT COUNT(*) AS sent,"
            " TIMESTAMPDIFF(SECOND, MAX(created_at), NOW()) AS seconds_since_last"
            " FROM login_code WHERE email = %s AND created_at > NOW() - INTERVAL 1 HOUR",
            (email,),
        )
        recent = cur.fetchone()
        # Do the subtraction in Python: MySQL treats a prepared integer as
        # unsigned, so 60 - elapsed_seconds fails after more than 60 seconds.
        elapsed = recent["seconds_since_last"]
        wait_seconds = max(0, RESEND_SECONDS - elapsed) if elapsed is not None else 0
        if wait_seconds > 0:
            # Match the UI timer to the database's authoritative send time.
            request.session["code_sent_at"] = int(time.time()) - (
                RESEND_SECONDS - int(wait_seconds)
            )
            return "A code was just sent. Wait a moment before requesting another."
        if recent["sent"] >= SENDS_PER_HOUR:
            return "Too many codes were sent this hour. Try again later."

        code = f"{secrets.randbelow(10**6):06d}"
        cur.execute(
            "INSERT INTO login_code (email, code_hash, expires_at)"
            " VALUES (%s, %s, NOW() + INTERVAL %s MINUTE)",
            (email, hash_code(code), CODE_MINUTES),
        )
        send_code(email, code)
        db.commit()
    finally:
        db.close()
    request.session["code_sent_at"] = int(time.time())
    return None


# ---------- Step 1: email ----------

@router.get("/login")
def email_form(request: Request):
    return show(request, "login.html")


@router.post("/login")
async def request_code(request: Request):
    email = str((await request.form()).get("email", "")).strip().lower()
    if not PURDUE_EMAIL.fullmatch(email):
        return show(request, "login.html", "Use your @purdue.edu email address.", 400)

    request.session["pending_email"] = email
    problem = issue_code(request, email)
    if problem:
        return code_page(request, problem, 429)
    return RedirectResponse("/login/code", status_code=303)


# ---------- Step 2: code ----------

@router.get("/login/code")
def code_form(request: Request, resent: int = 0):
    if "pending_email" not in request.session:
        return RedirectResponse("/login", status_code=303)
    return code_page(request, notice="A new code is on its way." if resent else "")


@router.post("/login/resend")
def resend_code(request: Request):
    email = request.session.get("pending_email")
    if not email:
        return RedirectResponse("/login", status_code=303)
    problem = issue_code(request, email)
    if problem:
        return code_page(request, problem, 429)
    return RedirectResponse("/login/code?resent=1", status_code=303)


@router.post("/login/code")
async def check_code(request: Request):
    email = request.session.get("pending_email")
    if not email:
        return RedirectResponse("/login", status_code=303)
    code = str((await request.form()).get("code", "")).strip()
    wrong = "That code is wrong or expired. Check it, or ask for a new one."

    db = connect()
    try:
        cur = db.cursor(prepared=True, dictionary=True)
        # Only the newest code counts, found through idx_login_email_time.
        cur.execute(
            "SELECT code_id, code_hash FROM login_code WHERE email = %s"
            " AND used_at IS NULL AND expires_at > NOW()"
            " ORDER BY created_at DESC LIMIT 1",
            (email,),
        )
        row = cur.fetchone()
        if row is None:
            return code_page(request, wrong, 400)

        # Count the guess first, in one statement, so two guesses sent at the
        # same moment cannot both slip under the limit.
        cur.execute(
            "UPDATE login_code SET attempts = attempts + 1"
            " WHERE code_id = %s AND attempts < %s",
            (row["code_id"], MAX_ATTEMPTS),
        )
        if cur.rowcount == 0:
            db.commit()
            return code_page(request, "Too many wrong guesses. Ask for a new code.", 429)
        if not hmac.compare_digest(hash_code(code), row["code_hash"]):
            db.commit()
            return code_page(request, wrong, 400)

        # Mark it used; the WHERE stops the same code logging in twice.
        cur.execute(
            "UPDATE login_code SET used_at = NOW() WHERE code_id = %s AND used_at IS NULL",
            (row["code_id"],),
        )
        if cur.rowcount == 0:
            db.commit()
            return code_page(request, wrong, 400)
        db.commit()
    finally:
        db.close()

    # Start a fresh session, with a new CSRF token, for the logged-in user.
    request.session.clear()
    request.session["email"] = email
    request.session["csrf"] = secrets.token_urlsafe(32)
    return RedirectResponse("/admin", status_code=303)


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)
