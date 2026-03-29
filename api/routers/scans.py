# Scan routes: POST /scans, GET /scans/{id}/status, GET /scans/{id}/report

import dataclasses
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException
from pydantic import BaseModel

from api.cache import TTLCache
from api.models import Report, ScanJob, ScanStatus, Severity
from api.scanner.fetcher import validate_url, normalize_url

PLATFORM_VERSION = "1.0.0"

router = APIRouter()

# Module-level state
_scan_jobs: dict[str, ScanJob] = {}
_reports: dict[str, Report] = {}
_session_counts: dict[str, int] = {}
_url_cache: TTLCache = TTLCache()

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
# Background scan task (Task 10.2)
# ---------------------------------------------------------------------------

async def _run_scan_background(scan_id: str) -> None:
    """Run the full scan pipeline for a given scan_id."""
    from api.scanner.runner import run_scan
    from api.analyzer.risk_scorer import compute_risk_score
    from api.analyzer.compliance_scorer import compute_compliance_score
    from api.analyzer.governance_scorer import compute_governance_score
    from api.analyzer.trust_scorer import compute_trust_score, get_score_label
    from api.ai.explainer import enrich_findings

    job = _scan_jobs.get(scan_id)
    if job is None:
        return

    try:
        # Step 1: Scanning
        job.status = ScanStatus.SCANNING

        # Step 2: Run scanner
        raw = await run_scan(job.url)

        # Step 3: Analyzing
        job.status = ScanStatus.ANALYZING

        # Step 4: Compute sub-scores
        risk_score, risk_findings = compute_risk_score(raw)
        compliance_score, compliance_findings = compute_compliance_score(raw)
        governance_score, governance_findings = compute_governance_score(raw)

        # Step 5: Trust score and label
        trust_score = compute_trust_score(governance_score, risk_score, compliance_score)
        score_label = get_score_label(trust_score)

        # Step 6: Enrich findings with AI explanations
        all_findings = risk_findings + compliance_findings + governance_findings
        all_findings = enrich_findings(all_findings)

        # Step 7: Sort findings Critical → High → Medium → Low
        all_findings.sort(key=lambda f: _SEVERITY_ORDER.get(f.severity, 99))

        # Step 8: Build Report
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

        # Step 9: Store in _reports and _url_cache
        _reports[report_id] = report
        _url_cache.set(job.url, report_id)

        # Step 10: Update job
        job.report_id = report_id
        job.completed_at = datetime.utcnow()
        job.status = ScanStatus.COMPLETED

    except Exception as exc:
        # Step 11: Handle failure
        job.status = ScanStatus.FAILED
        job.error_message = str(exc) if str(exc) else type(exc).__name__


# ---------------------------------------------------------------------------
# Endpoints (Task 10.1)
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
        count = _session_counts.get(x_session_token, 0)
        if count >= 10:
            raise HTTPException(status_code=429, detail="Session scan limit reached. Maximum 10 scans per session.")
        _session_counts[x_session_token] = count + 1

    # Validate URL
    valid, error_msg = validate_url(body.url)
    if not valid:
        raise HTTPException(status_code=400, detail=error_msg)

    # Normalize URL
    normalized = normalize_url(body.url)

    # Check 24h cache
    cached_report_id = _url_cache.get(normalized)
    if cached_report_id and cached_report_id in _reports:
        cached_report = _reports[cached_report_id]
        # Return a synthetic completed scan job referencing the cached report
        cached_scan_id = cached_report.scan_id
        return {"scan_id": cached_scan_id, "status": ScanStatus.COMPLETED}

    # Cache miss: create new ScanJob
    scan_id = str(uuid.uuid4())
    job = ScanJob(
        scan_id=scan_id,
        url=normalized,
        status=ScanStatus.QUEUED,
        created_at=datetime.utcnow(),
    )
    _scan_jobs[scan_id] = job

    # Spawn background task
    background_tasks.add_task(_run_scan_background, scan_id)

    return {"scan_id": scan_id, "status": ScanStatus.QUEUED}


@router.get("/scans/{scan_id}/status")
async def get_scan_status(scan_id: str):
    """Return the current ScanStatus for a scan job."""
    job = _scan_jobs.get(scan_id)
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
    job = _scan_jobs.get(scan_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Scan job '{scan_id}' not found.")

    if job.status != ScanStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail=f"Report not yet available. Current status: {job.status}",
        )

    report = _reports.get(job.report_id) if job.report_id else None
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")

    report_dict = dataclasses.asdict(report)
    report_dict["scanned_at"] = report.scanned_at.isoformat()
    return report_dict
