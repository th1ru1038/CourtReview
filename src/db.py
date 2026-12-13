"""Connect to MySQL with the limited app account saved in .env."""
from pathlib import Path

import mysql.connector

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def connect():
    env = dict(line.split("=", 1) for line in ENV_FILE.read_text().splitlines() if line)
    db = mysql.connector.connect(
        host=env["DB_HOST"],
        database=env["DB_NAME"],
        user=env["DB_USER"],
        password=env["DB_PASSWORD"],
    )
    # REPEATABLE READ: every read in one transaction sees the same snapshot,
    # so the report's summary counts and its case list always agree.
    # SERIALIZABLE would make every search lock rows and block analysts who
    # are saving. Lost updates between two editors are handled separately,
    # by the version check in cases.py.
    db.cursor().execute("SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ")
    return db
