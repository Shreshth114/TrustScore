"""Unit tests for the GRC scoring engine.

Covers:
  - risk_scorer: known deductions, perfect site, all-missing site
  - compliance_scorer: all present, none present
  - governance_scorer: all present, none present
  - trust_scorer: known formula inputs
  - get_score_label: boundary values

Requirements: 3.2, 4.6
"""

from api.models import RawScanData
from api.analyzer.risk_scorer import compute_risk_score
from api.analyzer.compliance_scorer import compute_compliance_score
from api.analyzer.governance_scorer import compute_governance_score
from api.analyzer.trust_scorer import compute_trust_score, get_score_label


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def make_raw_data(**overrides) -> RawScanData:
    """Build a fully-populated RawScanData with all signals present (best case)."""
    defaults = dict(
        url="https://example.com",
        http_status=200,
        response_headers={},
        tls_valid=True,
        tls_expiry=None,
        has_hsts=True,
        has_csp=True,
        has_x_frame_options=True,
        has_x_content_type_options=True,
        has_referrer_policy=True,
        has_privacy_policy_link=True,
        has_cookie_consent=True,
        has_tos_link=True,
        has_robots_txt=True,
        has_security_txt=True,
        request_count=3,
        scan_duration_ms=500,
    )
    defaults.update(overrides)
    return RawScanData(**defaults)


# ---------------------------------------------------------------------------
# risk_scorer tests
# ---------------------------------------------------------------------------

def test_risk_scorer_perfect_site():
    """All signals present, http_status=200 → risk_score=100.0, no findings."""
    data = make_raw_data()
    score, findings = compute_risk_score(data)

    assert score == 100.0
    assert findings == []


def test_risk_scorer_tls_missing():
    """tls_valid=False → deduction of 30 (score=70 from perfect)."""
    data = make_raw_data(tls_valid=False)
    score, findings = compute_risk_score(data)

    assert score == 70.0
    assert len(findings) == 1
    assert findings[0].signal == "TLS Certificate"


def test_risk_scorer_http_scheme():
    """url with http:// scheme → deduction of 20 (score=80 from perfect)."""
    data = make_raw_data(url="http://example.com")
    score, findings = compute_risk_score(data)

    assert score == 80.0
    assert len(findings) == 1
    assert findings[0].signal == "HTTPS scheme"


def test_risk_scorer_csp_missing():
    """has_csp=False → deduction of 15 (score=85 from perfect)."""
    data = make_raw_data(has_csp=False)
    score, findings = compute_risk_score(data)

    assert score == 85.0
    assert len(findings) == 1
    assert findings[0].signal == "Content-Security-Policy header"


def test_risk_scorer_4xx_status():
    """http_status=404 → deduction of 5 (score=95 from perfect)."""
    data = make_raw_data(http_status=404)
    score, findings = compute_risk_score(data)

    assert score == 95.0
    assert len(findings) == 1
    assert findings[0].signal == "HTTP status code"


def test_risk_scorer_all_missing():
    """All signals False/absent, http scheme, 404 → score clamped to 0."""
    data = make_raw_data(
        url="http://example.com",
        http_status=404,
        tls_valid=False,
        has_hsts=False,
        has_csp=False,
        has_x_frame_options=False,
        has_x_content_type_options=False,
        has_referrer_policy=False,
    )
    score, findings = compute_risk_score(data)

    # Deductions: TLS −30, HTTP −20, CSP −15, HSTS −10, X-Frame −10, X-Content −5, Referrer −5, 4xx −5 = −100
    assert score == 0.0
    assert len(findings) == 8


# ---------------------------------------------------------------------------
# compliance_scorer tests
# ---------------------------------------------------------------------------

def test_compliance_scorer_all_present():
    """All compliance signals True → score=100.0, no findings."""
    data = make_raw_data()
    score, findings = compute_compliance_score(data)

    assert score == 100.0
    assert findings == []


def test_compliance_scorer_none_present():
    """All compliance signals False → score=0.0, 3 findings."""
    data = make_raw_data(
        has_privacy_policy_link=False,
        has_cookie_consent=False,
        has_tos_link=False,
    )
    score, findings = compute_compliance_score(data)

    assert score == 0.0
    assert len(findings) == 3


# ---------------------------------------------------------------------------
# governance_scorer tests
# ---------------------------------------------------------------------------

def test_governance_scorer_all_present():
    """All governance signals True → score=100.0, no findings."""
    data = make_raw_data()
    score, findings = compute_governance_score(data)

    assert score == 100.0
    assert findings == []


def test_governance_scorer_none_present():
    """All governance signals False → score=0.0, 4 findings."""
    data = make_raw_data(
        tls_valid=False,
        has_hsts=False,
        has_security_txt=False,
        has_robots_txt=False,
    )
    score, findings = compute_governance_score(data)

    assert score == 0.0
    assert len(findings) == 4


# ---------------------------------------------------------------------------
# trust_scorer — compute_trust_score tests
# ---------------------------------------------------------------------------

def test_trust_scorer_all_100():
    """compute_trust_score(100, 100, 100) → 100."""
    assert compute_trust_score(100, 100, 100) == 100


def test_trust_scorer_all_0():
    """compute_trust_score(0, 0, 0) → 0."""
    assert compute_trust_score(0, 0, 0) == 0


def test_trust_scorer_known_values():
    """compute_trust_score(80, 60, 70) → round(80*0.3 + 60*0.4 + 70*0.3) = round(69) = 69."""
    # 80*0.3=24, 60*0.4=24, 70*0.3=21 → sum=69
    assert compute_trust_score(80, 60, 70) == 69


# ---------------------------------------------------------------------------
# get_score_label — boundary tests
# ---------------------------------------------------------------------------

def test_score_label_39_at_risk():
    assert get_score_label(39) == "At Risk"


def test_score_label_40_developing():
    assert get_score_label(40) == "Developing"


def test_score_label_69_developing():
    assert get_score_label(69) == "Developing"


def test_score_label_70_trusted():
    assert get_score_label(70) == "Trusted"


def test_score_label_89_trusted():
    assert get_score_label(89) == "Trusted"


def test_score_label_90_exemplary():
    assert get_score_label(90) == "Exemplary"
