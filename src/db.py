"""Connect to MySQL with the limited app account.

Settings come from environment variables (how App Engine supplies them).
Any that are missing are read from the .env file (how it works on a laptop).
"""
import os
from pathlib import Path

import mysql.connector

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
SETTINGS = ["DB_HOST", "DB_SOCKET", "DB_NAME", "DB_USER", "DB_PASSWORD"]


def setting(name):
    """One setting: the environment variable, else the .env line, else None."""
    if os.environ.get(name):
        return os.environ[name]
    if ENV_FILE.exists():  # not present in the cloud
        file = dict(line.split("=", 1) for line in ENV_FILE.read_text().splitlines() if line)
        return file.get(name)
    return None


def settings():
    return {name: setting(name) for name in SETTINGS}


def connect():
    s = settings()
    # In the cloud, DB_SOCKET is Cloud SQL's private socket (/cloudsql/<instance>),
    # so the database needs no public address. Locally, DB_HOST is used.
    where = {"unix_socket": s["DB_SOCKET"]} if s["DB_SOCKET"] else {"host": s["DB_HOST"]}
    db = mysql.connector.connect(
        **where,
        database=s["DB_NAME"],
        user=s["DB_USER"],
        password=s["DB_PASSWORD"],
    )
    # REPEATABLE READ: every read in one transaction sees the same snapshot,
    # so the report's summary counts and its case list always agree.
    # SERIALIZABLE would make every search lock rows and block analysts who
    # are saving. Lost updates between two editors are handled separately,
    # by the version check in cases.py.
    db.cursor().execute("SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ")
    return db
