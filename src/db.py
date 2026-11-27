"""Connect to MySQL with the limited app account saved in .env."""
from pathlib import Path

import mysql.connector

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def connect():
    env = dict(line.split("=", 1) for line in ENV_FILE.read_text().splitlines() if line)
    return mysql.connector.connect(
        host=env["DB_HOST"],
        database=env["DB_NAME"],
        user=env["DB_USER"],
        password=env["DB_PASSWORD"],
    )
