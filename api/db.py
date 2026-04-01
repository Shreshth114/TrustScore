"""
SQLite persistence layer for scan jobs.

Uses a single shared connection protected by a threading.Lock so all
DB operations within the same process see each other's writes immediately.
This is safe because the scan runs synchronously (no concurrent writers).
"""

import json
import sqlite3
import threading
from pathlib import Path

DB_PATH = Path("scans.db")

_lock = threading.Lock()
_conn: sqlite3.Connection | None = None


def _get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute("PRAGMA synchronous=NORMAL")
    return _conn


def init_db() -> None:
    with _lock:
        conn = _get_conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                scan_id       TEXT PRIMARY KEY,
                url           TEXT NOT NULL,
                status        TEXT NOT NULL DEFAULT 'queued',
                report        TEXT,
                error_message TEXT
            )
        """)
        conn.commit()


# ---------------------------------------------------------------------------
# Write helpers
# ---------------------------------------------------------------------------

def insert_scan(scan_id: str, url: str) -> None:
    with _lock:
        _get_conn().execute(
            "INSERT INTO scans(scan_id, url, status) VALUES (?, ?, 'queued')",
            (scan_id, url),
        )
        _get_conn().commit()


def update_status(scan_id: str, status: str, error_message: str | None = None) -> None:
    with _lock:
        _get_conn().execute(
            "UPDATE scans SET status=?, error_message=? WHERE scan_id=?",
            (status, error_message, scan_id),
        )
        _get_conn().commit()


def update_completed(scan_id: str, report_dict: dict) -> None:
    with _lock:
        _get_conn().execute(
            "UPDATE scans SET status='completed', report=? WHERE scan_id=?",
            (json.dumps(report_dict), scan_id),
        )
        _get_conn().commit()


# ---------------------------------------------------------------------------
# Read helpers
# ---------------------------------------------------------------------------

def get_scan(scan_id: str) -> sqlite3.Row | None:
    with _lock:
        return _get_conn().execute(
            "SELECT scan_id, url, status, report, error_message FROM scans WHERE scan_id=?",
            (scan_id,),
        ).fetchone()


def get_scan_by_url(url: str) -> sqlite3.Row | None:
    with _lock:
        return _get_conn().execute(
            "SELECT scan_id, url, status, report, error_message FROM scans "
            "WHERE url=? AND status='completed' ORDER BY rowid DESC LIMIT 1",
            (url,),
        ).fetchone()
