import os
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    emp_id TEXT NOT NULL UNIQUE,
    salary INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id),
    principal INTEGER NOT NULL,
    months INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    paid_count INTEGER NOT NULL DEFAULT 0
);
"""


@contextmanager
def connect():
    conn = sqlite3.connect(os.getenv("DB_PATH", "tracker.db"))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:  # commits on success, rolls back on error
            conn.executescript(SCHEMA)
            yield conn
    finally:
        conn.close()
