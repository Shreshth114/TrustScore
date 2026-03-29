"""
Centralised in-memory state shared across all routers within a single process.

All mutable dicts live here so every import of this module references the
same objects — avoiding the "scan job not found" bug that occurs when state
is scattered across router modules.

NOTE: This is process-local. Run the server with a single worker:
    uvicorn api.main:app --workers 1
"""

from api.cache import TTLCache
from api.models import Report, ScanJob

# Scan jobs keyed by scan_id (UUID4 string)
scan_jobs: dict[str, ScanJob] = {}

# Completed reports keyed by report_id
reports: dict[str, Report] = {}

# Per-session scan counts keyed by session token
session_counts: dict[str, int] = {}

# 24-hour URL → report_id cache
url_cache: TTLCache = TTLCache()
