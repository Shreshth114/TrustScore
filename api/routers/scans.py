# Scan routes: POST /scans, GET /scans/{id}/status, GET /scans/{id}/report

import dataclasses
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException
from pydantic import BaseModel

from api.models import Report, ScanJob, ScanStatus, Severity
from api.scanner.fetcher import validate_url, normalize_url
from api import state

PLATFORM_VERSION = "1.0.0"

router = APIRouter()

# Severity sort order for findings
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

async def _run_scan_background(scan_id: str) -> None:
    """Run the full scan pipeline for a given scan_id."""
    from api.scanner.runner import run_scan
    from api.analyzer.risk_scorer import compute_risk_score
    from api.analyzer.compliance_scorer import compute_compliance_score
    from api.analyzer.governance_scorer import compute_governance_score
    from api.analyzer.trust_scorer import compute_trust_score, get_score_label
    from api.ai.explainer import enrich_findings

    job = state.scan_jobs.get(scan_id)
    if job is None:
        return

    try:
        job.status = ScanStatus.SCANNING

        raw = await run_scan(job.url)

        job.status = ScanStatus.ANALYZING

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
            url=job.url,
            scanned_at=datetime.utcnow(),
            platform_version=PLATFORM_VERSION,
            trust_score=trust_score,
            governance_score=governance_score,
            risk_score=risk_score,
            compliance_score=compliance_score,
            score_label=score_label,
            findings=all_findings,
        )

        state.reports[report_id] = report
        state.url_cache.set(job.url, report_id)

        job.report_id = report_id
        job.completed_at = datetime.utcnow()
        job.status = ScanStatus.COMPLETED

    except Exception as exc:
        job.status = ScanStatus.FAILED
        job.error_message = str(exc) if str(exc) else type(exc).__name__


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/scans", status_code=202)
async def create_scan(
    body: ScanRequest,
    background_tasks: BackgroundTasks,
    x_session_token: Optional[str] = Header(default=None),
):
    """Submit a URL for scanning. Returns 202 with scan_id, or cached report reference."""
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

    # Check 24h cache
    cached_report_id = state.url_cache.get(normalized)
    if cached_report_id and cached_report_id in state.reports:
        cached_report = state.reports[cached_report_id]
        return {"scan_id": cached_report.scan_id, "status": ScanStatus.COMPLETED}

    # Create new ScanJob
    scan_id = str(uuid.uuid4())
    job = ScanJob(
        scan_id=scan_id,
        url=normalized,
        status=ScanStatus.QUEUED,
        created_at=datetime.utcnow(),
    )
    state.scan_jobs[scan_id] = job

    background_tasks.add_task(_run_scan_background, scan_id)

    return {"scan_id": scan_id, "status": ScanStatus.QUEUED}


@router.get("/scans/{scan_id}/status")
async def get_scan_status(scan_id: str):
    """Return the current ScanStatus for a scan job."""
    job = state.scan_jobs.get(scan_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Scan job '{scan_id}' not found.")
    return {
        "scan_id": scan_id,
        "status": job.status,
        "error_message": job.error_message,
    }


@router.get("/scans/{scan_id}/report")
async def get_scan_report(scan_id: str):
    """Return the full Report for a completed scan. 404 if not found, 409 if not complete."""
    job = state.scan_jobs.get(scan_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Scan job '{scan_id}' not found.")

    if job.status != ScanStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail=f"Report not yet available. Current status: {job.status}",
        )

    report = state.reports.get(job.report_id) if job.report_id else None
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")

    report_dict = dataclasses.asdict(report)
    report_dict["scanned_at"] = report.scanned_at.isoformat()
    return report_dict
