"""
SQLite persistence layer for scan jobs.

Schema:
    scans(scan_id TEXT PK, url TEXT, status TEXT, report TEXT, error_message TEXT)

All functions are synchronous (sqlite3 is blocking) and called from async
endpoints via run_in_executor where needed, or directly since SQLite ops are
fast enough for this workload.
"""

import json
import sqlite3
import threading
from pathlib import Path

DB_PATH = Path("scans.db")

# One connection per thread (FastAPI/uvicorn uses a thread pool for sync ops)
_local = threading.local()


def _get_conn() -> sqlite3.Connection:
    if not hasattr(_local, "conn"):
        conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")   # safe for concurrent readers
        _local.conn = conn
    return _local.conn


def init_db() -> None:
    """Create the scans table if it doesn't exist. Called once at startup."""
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
    conn = _get_conn()
    conn.execute(
        "INSERT INTO scans(scan_id, url, status) VALUES (?, ?, 'queued')",
        (scan_id, url),
    )
    conn.commit()


def update_status(scan_id: str, status: str, error_message: str | None = None) -> None:
    conn = _get_conn()
    conn.execute(
        "UPDATE scans SET status=?, error_message=? WHERE scan_id=?",
        (status, error_message, scan_id),
    )
    conn.commit()


def update_completed(scan_id: str, report_dict: dict) -> None:
    """Mark a scan as completed and store the serialised report."""
    conn = _get_conn()
    conn.execute(
        "UPDATE scans SET status='completed', report=? WHERE scan_id=?",
        (json.dumps(report_dict), scan_id),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Read helpers
# ---------------------------------------------------------------------------

def get_scan(scan_id: str) -> sqlite3.Row | None:
    conn = _get_conn()
    row = conn.execute(
        "SELECT scan_id, url, status, report, error_message FROM scans WHERE scan_id=?",
        (scan_id,),
    ).fetchone()
    return row


def get_scan_by_url(url: str) -> sqlite3.Row | None:
    """Return the most recent completed scan for a given URL (for 24h cache)."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT scan_id, url, status, report, error_message FROM scans "
        "WHERE url=? AND status='completed' ORDER BY rowid DESC LIMIT 1",
        (url,),
    ).fetchone()
    return row
