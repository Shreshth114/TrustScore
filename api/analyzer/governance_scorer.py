# Point-based Governance_Score computation
import uuid
from typing import List, Tuple

from api.models import Finding, RawScanData, Severity


def compute_governance_score(data: RawScanData) -> Tuple[float, List[Finding]]:
    """Compute Governance_Score starting at 0 with points awarded for present signals.

    Returns (score, findings) where findings are generated for MISSING signals
    and score is clamped to [0, 100].
    """
    score = 0.0
    findings: List[Finding] = []

    def _finding(title: str, description: str, severity: Severity, signal: str, remediation: str) -> Finding:
        return Finding(
            finding_id=uuid.uuid4().hex[:8],
            title=title,
            description=description,
            severity=severity,
            signal=signal,
            remediation=remediation,
            explanation=remediation,
        )

    # Valid TLS certificate: +35
    if data.tls_valid:
        score += 35
    else:
        findings.append(_finding(
            title="Valid TLS Certificate Not Present",
            description="The site does not have a valid TLS certificate. This is a fundamental governance requirement for any public-facing service.",
            severity=Severity.CRITICAL,
            signal="TLS Certificate",
            remediation="Obtain and install a valid TLS certificate from a trusted Certificate Authority (e.g., Let's Encrypt). Ensure it is renewed before expiry.",
        ))

    # HSTS header: +25
    if data.has_hsts:
        score += 25
    else:
        findings.append(_finding(
            title="HSTS Header Not Configured",
            description="The Strict-Transport-Security header is missing. HSTS is a key governance control that enforces secure connections.",
            severity=Severity.MEDIUM,
            signal="Strict-Transport-Security header",
            remediation="Configure the Strict-Transport-Security header on your web server to enforce HTTPS and prevent protocol downgrade attacks.",
        ))

    # security.txt present: +25
    if data.has_security_txt:
        score += 25
    else:
        findings.append(_finding(
            title="security.txt File Not Found",
            description="No security.txt file was found at /.well-known/security.txt. This file helps security researchers report vulnerabilities responsibly.",
            severity=Severity.LOW,
            signal="security.txt",
            remediation="Create a security.txt file at /.well-known/security.txt following the RFC 9116 standard, including a contact email and policy URL.",
        ))

    # robots.txt present: +15
    if data.has_robots_txt:
        score += 15
    else:
        findings.append(_finding(
            title="robots.txt File Not Found",
            description="No robots.txt file was found. This file communicates crawling policies to web robots and is a basic governance best practice.",
            severity=Severity.LOW,
            signal="robots.txt",
            remediation="Create a robots.txt file at /robots.txt to define crawling rules for search engines and other automated agents.",
        ))

    return max(0.0, min(100.0, score)), findings
