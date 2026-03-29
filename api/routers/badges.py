# Badge routes: POST /scans/{id}/badge, GET /badge/{badge_id}, GET /verify/{badge_id}

import dataclasses
import json
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from api.models import Badge, ScanStatus
from api.badge.generator import generate_badge_id, generate_svg, build_embed_html, save_badge
from api.routers.scans import PLATFORM_VERSION
from api import db

router = APIRouter()

# In-memory badge store (badges are generated on demand; losing them on restart
# is acceptable — the client can re-request)
_badges: dict[str, Badge] = {}

_BASE_URL = "https://trustscore-ai-1.onrender.com"


@router.post("/scans/{scan_id}/badge")
async def create_badge(scan_id: str):
    """Generate (or update) a badge for a completed scan."""
    row = db.get_scan(scan_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Scan job '{scan_id}' not found.")

    if row["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail=f"Badge can only be generated for completed scans. Current status: {row['status']}",
        )

    if not row["report"]:
        raise HTTPException(status_code=404, detail="Report data not found.")

    report_data = json.loads(row["report"])

    badge_id = generate_badge_id(row["url"])
    public_url = f"{_BASE_URL}/badge/{badge_id}.svg"
    scan_date = report_data.get("scanned_at", "")[:10]  # ISO date portion
    embed_html = build_embed_html(public_url, badge_id)

    badge = Badge(
        badge_id=badge_id,
        url=row["url"],
        scan_id=scan_id,
        trust_score=report_data.get("trust_score", 0),
        score_label=report_data.get("score_label", ""),
        scan_date=scan_date,
        svg_path="",
        public_url=public_url,
        embed_html=embed_html,
    )

    svg_path = save_badge(badge)
    badge.svg_path = svg_path
    _badges[badge_id] = badge

    return dataclasses.asdict(badge)


@router.get("/badge/{badge_id}")
async def serve_badge(badge_id: str):
    """Serve the SVG badge image."""
    badge = _badges.get(badge_id)

    if badge and badge.svg_path and os.path.exists(badge.svg_path):
        with open(badge.svg_path, "r", encoding="utf-8") as f:
            svg_content = f.read()
    elif badge:
        svg_content = generate_svg(badge.trust_score, badge.score_label, "GRC Trust Score", badge.scan_date)
    else:
        raise HTTPException(status_code=404, detail=f"Badge '{badge_id}' not found.")

    return Response(content=svg_content, media_type="image/svg+xml")


@router.get("/verify/{badge_id}")
async def verify_badge(badge_id: str):
    """Return verification data for a badge."""
    badge = _badges.get(badge_id)
    if badge is None:
        raise HTTPException(status_code=404, detail=f"Badge '{badge_id}' not found.")

    row = db.get_scan(badge.scan_id)
    findings_count = 0
    if row and row["report"]:
        report_data = json.loads(row["report"])
        findings_count = len(report_data.get("findings", []))

    return {
        "url": badge.url,
        "trust_score": badge.trust_score,
        "score_label": badge.score_label,
        "scan_date": badge.scan_date,
        "findings_summary": f"{findings_count} findings",
        "scan_id": badge.scan_id,
    }
