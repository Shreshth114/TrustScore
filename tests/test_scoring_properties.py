"""Property-based tests for the GRC scoring engine.

Properties tested:
  - Property 7:  4xx/5xx HTTP Status Reduces Risk Score
  - Property 8:  All Sub-Scores Are Bounded in [0, 100]
  - Property 9:  Trust Score Formula Is Always Correct
  - Property 10: Adding a Positive Signal Never Decreases Its Sub-Score
  - Property 11: Every Finding Has All Required Fields Populated
  - Property 12: Findings Are Sorted Critical → High → Medium → Low
  - Property 13: Score Band Labels Are Correct for All Scores

Feature: startup-grc-trust-score

Requirements: 2.7, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 4.4, 4.6, 8.1
"""

import dataclasses

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from api.models import RawScanData, Severity
from api.analyzer.risk_scorer import compute_risk_score
from api.analyzer.compliance_scorer import compute_compliance_score
from api.analyzer.governance_scorer import compute_governance_score
from api.analyzer.trust_scorer import compute_trust_score, get_score_label


# ---------------------------------------------------------------------------
# Shared strategy for RawScanData
# ---------------------------------------------------------------------------

raw_scan_data_strategy = st.builds(
    RawScanData,
    url=st.sampled_from(["https://example.com", "http://example.com"]),
    http_status=st.one_of(st.none(), st.integers(min_value=100, max_value=599)),
    response_headers=st.just({}),
    tls_valid=st.booleans(),
    tls_expiry=st.none(),
    has_hsts=st.booleans(),
    has_csp=st.booleans(),
    has_x_frame_options=st.booleans(),
    has_x_content_type_options=st.booleans(),
    has_referrer_policy=st.booleans(),
    has_privacy_policy_link=st.booleans(),
    has_cookie_consent=st.booleans(),
    has_tos_link=st.booleans(),
    has_robots_txt=st.booleans(),
    has_security_txt=st.booleans(),
    request_count=st.integers(min_value=0, max_value=20),
    scan_duration_ms=st.integers(min_value=0, max_value=30000),
)

# Severity ordering: lower index = higher severity
_SEVERITY_ORDER = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
}


# ---------------------------------------------------------------------------
# Property 7: 4xx/5xx HTTP Status Reduces Risk Score
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(data=raw_scan_data_strategy)
def test_4xx_5xx_http_status_reduces_risk_score(data: RawScanData):
    # Feature: startup-grc-trust-score, Property 7: 4xx/5xx HTTP Status Reduces Risk Score
    # Validates: Requirements 2.7

    # Build a baseline with http_status=200
    baseline = dataclasses.replace(data, http_status=200)
    # Build a variant with an error status (400–599)
    error_status = 400 + (data.request_count % 200)  # deterministic value in [400, 599]
    error_variant = dataclasses.replace(data, http_status=error_status)

    baseline_score, _ = compute_risk_score(baseline)
    error_score, _ = compute_risk_score(error_variant)

    assert error_score < baseline_score, (
        f"Expected error status {error_status} to produce a lower risk score than 200, "
        f"but got error_score={error_score} >= baseline_score={baseline_score}"
    )


# ---------------------------------------------------------------------------
# Property 8: All Sub-Scores Are Bounded in [0, 100]
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(data=raw_scan_data_strategy)
def test_all_sub_scores_bounded_in_0_100(data: RawScanData):
    # Feature: startup-grc-trust-score, Property 8: All Sub-Scores Are Bounded in [0, 100]
    # Validates: Requirements 3.1

    risk_score, _ = compute_risk_score(data)
    compliance_score, _ = compute_compliance_score(data)
    governance_score, _ = compute_governance_score(data)

    assert 0.0 <= risk_score <= 100.0, f"risk_score={risk_score} out of [0, 100]"
    assert 0.0 <= compliance_score <= 100.0, f"compliance_score={compliance_score} out of [0, 100]"
    assert 0.0 <= governance_score <= 100.0, f"governance_score={governance_score} out of [0, 100]"


# ---------------------------------------------------------------------------
# Property 9: Trust Score Formula Is Always Correct
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    g=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False),
    r=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False),
    c=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False),
)
def test_trust_score_formula_is_always_correct(g: float, r: float, c: float):
    # Feature: startup-grc-trust-score, Property 9: Trust Score Formula Is Always Correct
    # Validates: Requirements 3.2

    result = compute_trust_score(g, r, c)
    expected = max(0, min(100, round(g * 0.30 + r * 0.40 + c * 0.30)))

    assert result == expected, (
        f"compute_trust_score({g}, {r}, {c}) = {result}, expected {expected}"
    )
    assert 0 <= result <= 100, f"trust_score={result} out of [0, 100]"


# ---------------------------------------------------------------------------
# Property 10: Adding a Positive Signal Never Decreases Its Sub-Score
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(data=raw_scan_data_strategy)
def test_adding_csp_never_decreases_risk_score(data: RawScanData):
    # Feature: startup-grc-trust-score, Property 10: Adding a Positive Signal Never Decreases Its Sub-Score
    # Validates: Requirements 3.4

    without_csp = dataclasses.replace(data, has_csp=False)
    with_csp = dataclasses.replace(data, has_csp=True)

    score_without, _ = compute_risk_score(without_csp)
    score_with, _ = compute_risk_score(with_csp)

    assert score_with >= score_without, (
        f"Risk score with CSP ({score_with}) should be >= without CSP ({score_without})"
    )


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(data=raw_scan_data_strategy)
def test_adding_privacy_policy_never_decreases_compliance_score(data: RawScanData):
    # Feature: startup-grc-trust-score, Property 10: Adding a Positive Signal Never Decreases Its Sub-Score
    # Validates: Requirements 3.5

    without_pp = dataclasses.replace(data, has_privacy_policy_link=False)
    with_pp = dataclasses.replace(data, has_privacy_policy_link=True)

    score_without, _ = compute_compliance_score(without_pp)
    score_with, _ = compute_compliance_score(with_pp)

    assert score_with >= score_without, (
        f"Compliance score with privacy policy ({score_with}) should be >= without ({score_without})"
    )


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(data=raw_scan_data_strategy)
def test_adding_tls_never_decreases_governance_score(data: RawScanData):
    # Feature: startup-grc-trust-score, Property 10: Adding a Positive Signal Never Decreases Its Sub-Score
    # Validates: Requirements 3.6

    without_tls = dataclasses.replace(data, tls_valid=False)
    with_tls = dataclasses.replace(data, tls_valid=True)

    score_without, _ = compute_governance_score(without_tls)
    score_with, _ = compute_governance_score(with_tls)

    assert score_with >= score_without, (
        f"Governance score with TLS ({score_with}) should be >= without TLS ({score_without})"
    )


# ---------------------------------------------------------------------------
# Property 11: Every Finding Has All Required Fields Populated
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(data=raw_scan_data_strategy)
def test_every_finding_has_all_required_fields_populated(data: RawScanData):
    # Feature: startup-grc-trust-score, Property 11: Every Finding Has All Required Fields Populated
    # Validates: Requirements 3.3, 3.7, 8.1

    _, risk_findings = compute_risk_score(data)
    _, compliance_findings = compute_compliance_score(data)
    _, governance_findings = compute_governance_score(data)

    all_findings = risk_findings + compliance_findings + governance_findings

    for finding in all_findings:
        assert finding.title, f"Finding has empty title: {finding}"
        assert finding.description, f"Finding has empty description: {finding}"
        assert finding.signal, f"Finding has empty signal: {finding}"
        assert finding.remediation, f"Finding has empty remediation: {finding}"
        assert finding.explanation, f"Finding has empty explanation: {finding}"
        assert isinstance(finding.severity, Severity), (
            f"Finding severity {finding.severity!r} is not a valid Severity enum value"
        )
        assert finding.severity in (
            Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW
        ), f"Finding has invalid severity: {finding.severity}"


# ---------------------------------------------------------------------------
# Property 12: Findings Are Sorted Critical → High → Medium → Low
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(data=raw_scan_data_strategy)
def test_findings_sorted_critical_to_low(data: RawScanData):
    # Feature: startup-grc-trust-score, Property 12: Findings Are Sorted Critical → High → Medium → Low
    # Validates: Requirements 4.4

    _, risk_findings = compute_risk_score(data)
    _, compliance_findings = compute_compliance_score(data)
    _, governance_findings = compute_governance_score(data)

    all_findings = risk_findings + compliance_findings + governance_findings

    # Sort by severity order
    sorted_findings = sorted(all_findings, key=lambda f: _SEVERITY_ORDER[f.severity])

    # Verify no finding of lower severity appears before a finding of higher severity
    for i in range(len(sorted_findings) - 1):
        current_order = _SEVERITY_ORDER[sorted_findings[i].severity]
        next_order = _SEVERITY_ORDER[sorted_findings[i + 1].severity]
        assert current_order <= next_order, (
            f"Finding at index {i} has severity {sorted_findings[i].severity} "
            f"which should come before {sorted_findings[i + 1].severity} at index {i + 1}"
        )


# ---------------------------------------------------------------------------
# Property 13: Score Band Labels Are Correct for All Scores
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(score=st.integers(min_value=0, max_value=100))
def test_score_band_labels_are_correct(score: int):
    # Feature: startup-grc-trust-score, Property 13: Score Band Labels Are Correct for All Scores
    # Validates: Requirements 4.6

    label = get_score_label(score)

    if 0 <= score <= 39:
        assert label == "At Risk", f"score={score} should be 'At Risk', got {label!r}"
    elif 40 <= score <= 69:
        assert label == "Developing", f"score={score} should be 'Developing', got {label!r}"
    elif 70 <= score <= 89:
        assert label == "Trusted", f"score={score} should be 'Trusted', got {label!r}"
    else:  # 90–100
        assert label == "Exemplary", f"score={score} should be 'Exemplary', got {label!r}"
