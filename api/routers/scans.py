# Scan routes: POST /scans, GET /scans/{id}/status, GET /scans/{id}/report

import asyncio
import dataclasses
import json
import logging
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from api.models import Report, ScanStatus, Severity
from api.scanner.fetcher import validate_url, normalize_url
from api import db
from api import state   # kept for session_counts (rate limiting, in-memory is fine)

logger = logging.getLogger(__name__)

PLATFORM_VERSION = "1.0.0"

router = APIRouter()

_SEVERITY_ORDER = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
}


class ScanRequest(BaseModel):
    url: str


# ---------------------------------------------------------------------------
# Background scan task
# ---------------------------------------------------------------------------

async def _run_scan_background(scan_id: str, url: str) -> None:
    """Run the full scan pipeline and persist results to SQLite."""
    from api.scanner.runner import run_scan
    from api.analyzer.risk_scorer import compute_risk_score
    from api.analyzer.compliance_scorer import compute_compliance_score
    from api.analyzer.governance_scorer import compute_governance_score
    from api.analyzer.trust_scorer import compute_trust_score, get_score_label
    from api.ai.explainer import enrich_findings

    print(f"[scan:{scan_id}] Starting scan for {url}", flush=True)
    logger.info("Starting scan %s for %s", scan_id, url)

    try:
        # Blocking DB write → run in thread so the event loop stays free
        await asyncio.to_thread(db.update_status, scan_id, "scanning")
        print(f"[scan:{scan_id}] Status → scanning", flush=True)

        raw = await run_scan(url)
        print(f"[scan:{scan_id}] Scanner finished", flush=True)

        await asyncio.to_thread(db.update_status, scan_id, "analyzing")
        print(f"[scan:{scan_id}] Status → analyzing", flush=True)

        risk_score, risk_findings = compute_risk_score(raw)
        compliance_score, compliance_findings = compute_compliance_score(raw)
        governance_score, governance_findings = compute_governance_score(raw)

        trust_score = compute_trust_score(governance_score, risk_score, compliance_score)
        score_label = get_score_label(trust_score)

        all_findings = risk_findings + compliance_findings + governance_findings
        all_findings = enrich_findings(all_findings)
        all_findings.sort(key=lambda f: _SEVERITY_ORDER.get(f.severity, 99))

        report_id = uuid.uuid4().hex
        report = Report(
            report_id=report_id,
            scan_id=scan_id,
            url=url,
            scanned_at=datetime.utcnow(),
            platform_version=PLATFORM_VERSION,
            trust_score=trust_score,
            governance_score=governance_score,
            risk_score=risk_score,
            compliance_score=compliance_score,
            score_label=score_label,
            findings=all_findings,
        )

        report_dict = dataclasses.asdict(report)
        report_dict["scanned_at"] = report.scanned_at.isoformat()

        await asyncio.to_thread(db.update_completed, scan_id, report_dict)
        print(f"[scan:{scan_id}] Status → completed (score={trust_score})", flush=True)
        logger.info("Scan %s completed with trust_score=%s", scan_id, trust_score)

    except Exception as exc:
        error_msg = str(exc) if str(exc) else type(exc).__name__
        print(f"[scan:{scan_id}] FAILED: {error_msg}", flush=True)
        logger.exception("Scan %s failed", scan_id)
        await asyncio.to_thread(db.update_status, scan_id, "failed", error_msg)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/scans", status_code=202)
async def create_scan(
    body: ScanRequest,
    x_session_token: Optional[str] = Header(default=None),
):
    """Submit a URL for scanning. Runs the scan synchronously and returns scan_id."""
    # Rate limiting
    if x_session_token:
        count = state.session_counts.get(x_session_token, 0)
        if count >= 10:
            raise HTTPException(
                status_code=429,
                detail="Session scan limit reached. Maximum 10 scans per session.",
            )
        state.session_counts[x_session_token] = count + 1

    # Validate URL
    valid, error_msg = validate_url(body.url)
    if not valid:
        raise HTTPException(status_code=400, detail=error_msg)

    # Normalize URL
    normalized = normalize_url(body.url)

    # Return cached result if a completed scan exists for this URL
    cached = db.get_scan_by_url(normalized)
    if cached:
        return {"scan_id": cached["scan_id"], "status": "Completed"}

    # Create scan job and run it immediately (synchronous — no background task)
    scan_id = str(uuid.uuid4())
    db.insert_scan(scan_id, normalized)
    print(f"[scan:{scan_id}] Created for {normalized}", flush=True)
    logger.info("Created scan %s for %s", scan_id, normalized)

    await _run_scan_background(scan_id, normalized)

    return {"scan_id": scan_id, "status": "Completed"}


@router.post("/scan")
async def scan_direct(
    body: ScanRequest,
    x_session_token: Optional[str] = Header(default=None),
):
    """Direct scan endpoint — runs the full pipeline and returns the report in one request.

    This is the primary endpoint used by the deployed frontend.
    POST /scan  →  { trust_score, governance_score, risk_score, compliance_score, findings, ... }
    """
    # Rate limiting
    if x_session_token:
        count = state.session_counts.get(x_session_token, 0)
        if count >= 10:
            raise HTTPException(
                status_code=429,
                detail="Session scan limit reached. Maximum 10 scans per session.",
            )
        state.session_counts[x_session_token] = count + 1

    # Validate URL
    valid, error_msg = validate_url(body.url)
    if not valid:
        raise HTTPException(status_code=400, detail=error_msg)

    normalized = normalize_url(body.url)

    # Return cached report if available
    cached = db.get_scan_by_url(normalized)
    if cached and cached["report"]:
        return json.loads(cached["report"])

    # Run scan and return full report
    scan_id = str(uuid.uuid4())
    db.insert_scan(scan_id, normalized)
    print(f"[scan:{scan_id}] Direct scan for {normalized}", flush=True)

    await _run_scan_background(scan_id, normalized)

    row = db.get_scan(scan_id)
    if not row or row["status"] != "completed" or not row["report"]:
        raise HTTPException(status_code=500, detail="Scan failed. Check server logs.")

    return json.loads(row["report"])


@router.get("/scans/{scan_id}/status")
async def get_scan_status(scan_id: str):
    """Return the current status for a scan job."""
    row = db.get_scan(scan_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Scan job '{scan_id}' not found.")
    return {
        "scan_id": scan_id,
        "status": row["status"].capitalize(),
        "error_message": row["error_message"],
    }


@router.get("/scans/{scan_id}/report")
async def get_scan_report(scan_id: str):
    """Return the full report for a completed scan."""
    row = db.get_scan(scan_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Scan job '{scan_id}' not found.")

    if row["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail=f"Report not yet available. Current status: {row['status']}",
        )

    if not row["report"]:
        raise HTTPException(status_code=404, detail="Report data not found.")

    return json.loads(row["report"])
