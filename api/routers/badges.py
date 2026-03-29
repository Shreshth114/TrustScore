# Badge routes: POST /scans/{id}/badge, GET /badge/{badge_id}, GET /verify/{badge_id}

import os
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from api.models import Badge
from api.badge.generator import (
    generate_badge_id,
    generate_svg,
    build_embed_html,
    save_badge,
)
from api.routers.scans import PLATFORM_VERSION
from api import state

router = APIRouter()

# Module-level badge store (also moved to state for consistency)
_badges: dict[str, Badge] = state.__dict__.setdefault('_badges', {})

_BASE_URL = "https://platform.example.com"


@router.post("/scans/{scan_id}/badge")
async def create_badge(scan_id: str):
    """Generate (or update) a badge for a completed scan. Returns Badge as dict."""
    job = state.scan_jobs.get(scan_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Scan job '{scan_id}' not found.")

    from api.models import ScanStatus
    if job.status != ScanStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail=f"Badge can only be generated for completed scans. Current status: {job.status}",
        )

    report = state.reports.get(job.report_id) if job.report_id else None
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")

    badge_id = generate_badge_id(report.url)
    public_url = f"{_BASE_URL}/badge/{badge_id}.svg"
    scan_date = report.scanned_at.date().isoformat()
    embed_html = build_embed_html(public_url, badge_id)

    badge = Badge(
        badge_id=badge_id,
        url=report.url,
        scan_id=scan_id,
        trust_score=report.trust_score,
        score_label=report.score_label,
        scan_date=scan_date,
        svg_path="",  # filled in after save
        public_url=public_url,
        embed_html=embed_html,
    )

    # Save SVG to disk (overwrites on rescan)
    svg_path = save_badge(badge)
    badge.svg_path = svg_path

    _badges[badge_id] = badge

    import dataclasses
    return dataclasses.asdict(badge)


@router.get("/badge/{badge_id}")
async def serve_badge(badge_id: str):
    """Serve the SVG badge image."""
    badge = _badges.get(badge_id)
    if badge is None:
        raise HTTPException(status_code=404, detail=f"Badge '{badge_id}' not found.")

    svg_path = badge.svg_path
    if svg_path and os.path.exists(svg_path):
        with open(svg_path, "r", encoding="utf-8") as f:
            svg_content = f.read()
    else:
        # Regenerate SVG on the fly if file is missing
        svg_content = generate_svg(
            badge.trust_score,
            badge.score_label,
            "GRC Trust Score",
            badge.scan_date,
        )

    return Response(content=svg_content, media_type="image/svg+xml")


@router.get("/verify/{badge_id}")
async def verify_badge(badge_id: str):
    """Return verification data for a badge."""
    badge = _badges.get(badge_id)
    if badge is None:
        raise HTTPException(status_code=404, detail=f"Badge '{badge_id}' not found.")

    # Look up the report for findings summary
    job = state.scan_jobs.get(badge.scan_id)
    report = None
    if job and job.report_id:
        report = state.reports.get(job.report_id)

    findings_summary = f"{len(report.findings)} findings" if report else "0 findings"

    return {
        "url": badge.url,
        "trust_score": badge.trust_score,
        "score_label": badge.score_label,
        "scan_date": badge.scan_date,
        "findings_summary": findings_summary,
        "scan_id": badge.scan_id,
    }
