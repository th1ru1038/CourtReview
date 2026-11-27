"""Create the courtreview database, its tables, and a limited app account.

Run once:  .venv/bin/python db/setup_db.py
Connects as the MySQL admin (root). Set MYSQL_ROOT_PASSWORD if root has one.
"""
import os
import secrets
from pathlib import Path

import mysql.connector

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"

if ENV_FILE.exists():
    raise SystemExit(".env already exists, so setup has probably run. Nothing changed.")

admin = mysql.connector.connect(
    host="127.0.0.1", user="root", password=os.environ.get("MYSQL_ROOT_PASSWORD", "")
)
cur = admin.cursor()

# These fail if the database or account already exists, so nothing is overwritten.
cur.execute("CREATE DATABASE courtreview CHARACTER SET utf8mb4")
cur.execute("USE courtreview")

schema = (ROOT / "db" / "schema.sql").read_text()
lines = [line.split("--")[0] for line in schema.splitlines()]  # drop comments
for statement in "\n".join(lines).split(";"):
    if statement.strip():
        cur.execute(statement)

# The app account can read and change rows, but cannot create or drop tables.
password = secrets.token_urlsafe(24)
cur.execute("CREATE USER 'courtreview_app'@'localhost' IDENTIFIED BY %s", (password,))
cur.execute(
    "GRANT SELECT, INSERT, UPDATE, DELETE ON courtreview.* TO 'courtreview_app'@'localhost'"
)

ENV_FILE.touch(mode=0o600)
ENV_FILE.write_text(
    "DB_HOST=127.0.0.1\nDB_NAME=courtreview\nDB_USER=courtreview_app\n"
    f"DB_PASSWORD={password}\n"
)
admin.close()
print("Created database, tables and app account. Password saved in .env")
