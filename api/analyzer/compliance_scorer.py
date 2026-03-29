# Point-based Compliance_Score computation
import uuid
from typing import List, Tuple

from api.models import Finding, RawScanData, Severity


def compute_compliance_score(data: RawScanData) -> Tuple[float, List[Finding]]:
    """Compute Compliance_Score starting at 0 with points awarded for present signals.

    Returns (score, findings) where findings are generated for MISSING signals
    and score is clamped to [0, 100].
    """
    score = 0.0
    findings: List[Finding] = []

    def _finding(title: str, description: str, signal: str, remediation: str) -> Finding:
        return Finding(
            finding_id=uuid.uuid4().hex[:8],
            title=title,
            description=description,
            severity=Severity.MEDIUM,
            signal=signal,
            remediation=remediation,
            explanation=remediation,
        )

    # Privacy policy link present: +40
    if data.has_privacy_policy_link:
        score += 40
    else:
        findings.append(_finding(
            title="Privacy Policy Link Not Found",
            description="No privacy policy link was detected on the site. A privacy policy is required by many regulations (GDPR, CCPA) and builds user trust.",
            signal="Privacy policy link",
            remediation="Add a clearly visible link to your privacy policy on your website, ideally in the footer and on any data-collection forms.",
        ))

    # Cookie consent notice present: +30
    if data.has_cookie_consent:
        score += 30
    else:
        findings.append(_finding(
            title="Cookie Consent Notice Not Found",
            description="No cookie consent notice was detected. Many jurisdictions require explicit user consent before setting non-essential cookies.",
            signal="Cookie consent notice",
            remediation="Implement a cookie consent banner or notice that informs users about cookie usage and obtains consent where required by law.",
        ))

    # ToS link present: +30
    if data.has_tos_link:
        score += 30
    else:
        findings.append(_finding(
            title="Terms of Service Link Not Found",
            description="No terms of service link was detected. Terms of service define the rules for using your platform and provide legal protection.",
            signal="Terms of Service link",
            remediation="Add a link to your Terms of Service on your website, ideally in the footer and during user registration or onboarding.",
        ))

    return max(0.0, min(100.0, score)), findings
