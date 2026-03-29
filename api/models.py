from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class ScanStatus(str, Enum):
    QUEUED = "Queued"
    SCANNING = "Scanning"
    ANALYZING = "Analyzing"
    COMPLETED = "Completed"
    FAILED = "Failed"


class Severity(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


@dataclass
class ScanJob:
    scan_id: str                    # UUID4, non-guessable
    url: str                        # normalized URL (no query params/fragments)
    status: ScanStatus              # Queued | Scanning | Analyzing | Completed | Failed
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    report_id: Optional[str] = None


@dataclass
class RawScanData:
    url: str
    http_status: Optional[int]
    response_headers: Dict[str, str]
    tls_valid: bool
    tls_expiry: Optional[datetime]
    has_hsts: bool
    has_csp: bool
    has_x_frame_options: bool
    has_x_content_type_options: bool
    has_referrer_policy: bool
    has_privacy_policy_link: bool
    has_cookie_consent: bool
    has_tos_link: bool
    has_robots_txt: bool
    has_security_txt: bool
    request_count: int
    scan_duration_ms: int


@dataclass
class Finding:
    finding_id: str
    title: str
    description: str
    severity: Severity              # Critical | High | Medium | Low
    signal: str                     # e.g. "Content-Security-Policy header"
    remediation: str
    explanation: str                # AI-generated plain-language explanation


@dataclass
class Report:
    report_id: str
    scan_id: str
    url: str
    scanned_at: datetime
    platform_version: str
    trust_score: int                # 0–100, rounded
    governance_score: float
    risk_score: float
    compliance_score: float
    score_label: str                # "At Risk" | "Developing" | "Trusted" | "Exemplary"
    findings: List[Finding] = field(default_factory=list)  # sorted Critical → High → Medium → Low


@dataclass
class Badge:
    badge_id: str                   # stable, non-guessable ID tied to normalized URL
    url: str                        # normalized URL this badge represents
    scan_id: str                    # most recent scan_id
    trust_score: int
    score_label: str
    scan_date: str                  # ISO date string
    svg_path: str                   # filesystem path to generated SVG
    public_url: str                 # stable public URL: /badge/{badge_id}
    embed_html: str                 # <img src="..."> snippet
