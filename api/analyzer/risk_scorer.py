# Deduction-based Risk_Score computation
import uuid
from typing import List, Tuple

from api.models import Finding, RawScanData, Severity


def compute_risk_score(data: RawScanData) -> Tuple[float, List[Finding]]:
    """Compute Risk_Score starting at 100 with deductions for missing/misconfigured signals.

    Returns (score, findings) where score is clamped to [0, 100].
    """
    score = 100.0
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

    # TLS missing/invalid: −30 → CRITICAL
    if not data.tls_valid:
        score -= 30
        findings.append(_finding(
            title="TLS Certificate Missing or Invalid",
            description="The site does not have a valid TLS/SSL certificate, exposing users to man-in-the-middle attacks.",
            severity=Severity.CRITICAL,
            signal="TLS Certificate",
            remediation="Obtain and install a valid TLS certificate from a trusted Certificate Authority (e.g., Let's Encrypt).",
        ))

    # HTTP scheme (not HTTPS): −20 → HIGH
    if data.url.startswith("http://"):
        score -= 20
        findings.append(_finding(
            title="Site Served Over HTTP (Not HTTPS)",
            description="The site is accessible over plain HTTP, meaning traffic is unencrypted and can be intercepted.",
            severity=Severity.HIGH,
            signal="HTTPS scheme",
            remediation="Redirect all HTTP traffic to HTTPS and ensure the site is only served over a secure connection.",
        ))

    # CSP missing: −15 → HIGH
    if not data.has_csp:
        score -= 15
        findings.append(_finding(
            title="Content-Security-Policy Header Missing",
            description="No Content-Security-Policy header was found. This increases the risk of cross-site scripting (XSS) attacks.",
            severity=Severity.HIGH,
            signal="Content-Security-Policy header",
            remediation="Add a Content-Security-Policy header to restrict the sources from which scripts, styles, and other resources can be loaded.",
        ))

    # HSTS missing: −10 → MEDIUM
    if not data.has_hsts:
        score -= 10
        findings.append(_finding(
            title="Strict-Transport-Security Header Missing",
            description="The HSTS header is absent, allowing browsers to connect over HTTP before being redirected to HTTPS.",
            severity=Severity.MEDIUM,
            signal="Strict-Transport-Security header",
            remediation="Add the Strict-Transport-Security header (e.g., 'max-age=31536000; includeSubDomains') to enforce HTTPS connections.",
        ))

    # X-Frame-Options missing: −10 → MEDIUM
    if not data.has_x_frame_options:
        score -= 10
        findings.append(_finding(
            title="X-Frame-Options Header Missing",
            description="Without X-Frame-Options, the site can be embedded in iframes, enabling clickjacking attacks.",
            severity=Severity.MEDIUM,
            signal="X-Frame-Options header",
            remediation="Add the X-Frame-Options header set to 'DENY' or 'SAMEORIGIN' to prevent clickjacking.",
        ))

    # X-Content-Type-Options missing: −5 → LOW
    if not data.has_x_content_type_options:
        score -= 5
        findings.append(_finding(
            title="X-Content-Type-Options Header Missing",
            description="The X-Content-Type-Options header is absent, allowing browsers to MIME-sniff responses away from the declared content type.",
            severity=Severity.LOW,
            signal="X-Content-Type-Options header",
            remediation="Add 'X-Content-Type-Options: nosniff' to prevent MIME-type sniffing.",
        ))

    # Referrer-Policy missing: −5 → LOW
    if not data.has_referrer_policy:
        score -= 5
        findings.append(_finding(
            title="Referrer-Policy Header Missing",
            description="No Referrer-Policy header is set, which may leak sensitive URL information to third parties via the Referer header.",
            severity=Severity.LOW,
            signal="Referrer-Policy header",
            remediation="Add a Referrer-Policy header (e.g., 'strict-origin-when-cross-origin') to control referrer information sent with requests.",
        ))

    # HTTP status 4xx/5xx: −5 → MEDIUM
    if data.http_status is not None and data.http_status >= 400:
        score -= 5
        findings.append(_finding(
            title=f"Site Returned HTTP {data.http_status} Status",
            description=f"The root URL returned an HTTP {data.http_status} status code, indicating the site may be unreachable or misconfigured.",
            severity=Severity.MEDIUM,
            signal="HTTP status code",
            remediation="Ensure the root URL returns a 2xx status code. Investigate server configuration or availability issues.",
        ))

    return max(0.0, min(100.0, score)), findings
