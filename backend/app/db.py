import sqlite3
from pathlib import Path
from typing import Any

from .config import DB_PATH


def ensure_db_parent() -> None:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    ensure_db_parent()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            name TEXT,
            created_at TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS roster (
            event_id TEXT NOT NULL,
            student_id TEXT NOT NULL,
            name TEXT,
            PRIMARY KEY (event_id, student_id),
            FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL,
            student_id TEXT NOT NULL,
            device_id TEXT,
            checked_in_at TEXT NOT NULL,
            UNIQUE(event_id, student_id),
            FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS scans_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL,
            student_id TEXT NOT NULL,
            device_id TEXT,
            status TEXT NOT NULL,
            scanned_at TEXT NOT NULL,
            FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE
        );
        """
    )

    conn.commit()
    conn.close()


def fetch_one(query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
    conn = get_connection()
    row = conn.execute(query, params).fetchone()
    conn.close()
    return row


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    conn = get_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows


def execute(query: str, params: tuple[Any, ...] = ()) -> None:
    conn = get_connection()
    conn.execute(query, params)
    conn.commit()
    conn.close()
