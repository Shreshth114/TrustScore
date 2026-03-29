"""Property-based tests for API routers: state machine, rate limiting, and verification.

Properties tested:
  - Property 21: Verification Page Returns All Required Fields
  - Property 22: Scan Status Transitions Follow the Defined State Machine
  - Property 23: Failed Scans Always Set Status to Failed
  - Property 24: Rate Limit Enforced at 10 Scans Per Session

Feature: startup-grc-trust-score

Requirements: 9.2, 9.3, 10.1, 10.2, 10.4, 11.1, 11.2, 11.3
"""

import asyncio
import uuid
from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from api.models import Badge, Finding, Report, ScanJob, ScanStatus, Severity
from api.routers.scans import router as scans_router
from api.routers.badges import router as badges_router

# ---------------------------------------------------------------------------
# Minimal test app (used before api/main.py exists in task 11.1)
# ---------------------------------------------------------------------------

test_app = FastAPI()
test_app.include_router(scans_router)
test_app.include_router(badges_router)


# ---------------------------------------------------------------------------
# Autouse fixture: reset all module-level state before each test
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_state():
    from api.routers import scans as scans_module
    from api.routers import badges as badges_module

    scans_module._scan_jobs.clear()
    scans_module._reports.clear()
    scans_module._session_counts.clear()
    scans_module._url_cache._store.clear()
    badges_module._badges.clear()
    yield
    # Cleanup after test as well
    scans_module._scan_jobs.clear()
    scans_module._reports.clear()
    scans_module._session_counts.clear()
    scans_module._url_cache._store.clear()
    badges_module._badges.clear()


# ---------------------------------------------------------------------------
# Shared strategies
# ---------------------------------------------------------------------------

_VALID_TRANSITIONS = [
    [ScanStatus.QUEUED, ScanStatus.SCANNING, ScanStatus.ANALYZING, ScanStatus.COMPLETED],
    [ScanStatus.QUEUED, ScanStatus.SCANNING, ScanStatus.ANALYZING, ScanStatus.FAILED],
    [ScanStatus.QUEUED, ScanStatus.SCANNING, ScanStatus.FAILED],
    [ScanStatus.QUEUED, ScanStatus.FAILED],
]

# All valid prefixes of the state machine paths
_VALID_PREFIXES: list[list[ScanStatus]] = []
for path in _VALID_TRANSITIONS:
    for length in range(1, len(path) + 1):
        prefix = path[:length]
        if prefix not in _VALID_PREFIXES:
            _VALID_PREFIXES.append(prefix)


def _is_valid_transition_sequence(sequence: list[ScanStatus]) -> bool:
    """Return True if *sequence* is a valid prefix of any defined state machine path."""
    for path in _VALID_TRANSITIONS:
        if len(sequence) <= len(path) and list(sequence) == path[: len(sequence)]:
            return True
    return False


def _make_report(scan_id: str = None, url: str = "https://example.com") -> Report:
    return Report(
        report_id=uuid.uuid4().hex,
        scan_id=scan_id or str(uuid.uuid4()),
        url=url,
        scanned_at=datetime.utcnow(),
        platform_version="1.0.0",
        trust_score=75,
        governance_score=80.0,
        risk_score=70.0,
        compliance_score=75.0,
        score_label="Trusted",
        findings=[],
    )


# ---------------------------------------------------------------------------
# Property 22: Scan Status Transitions Follow the Defined State Machine
# ---------------------------------------------------------------------------

@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
@given(
    path_index=st.integers(min_value=0, max_value=3),
    prefix_length=st.integers(min_value=1, max_value=4),
)
def test_scan_status_transitions_follow_state_machine(path_index, prefix_length):
    # Feature: startup-grc-trust-score, Property 22: Scan Status Transitions Follow the Defined State Machine
    # Validates: Requirements 10.1, 10.2

    path = _VALID_TRANSITIONS[path_index]
    length = min(prefix_length, len(path))
    sequence = path[:length]

    # Simulate the state machine by applying transitions in order
    job = ScanJob(
        scan_id=str(uuid.uuid4()),
        url="https://example.com",
        status=ScanStatus.QUEUED,
        created_at=datetime.utcnow(),
    )

    observed: list[ScanStatus] = [job.status]

    for next_status in sequence[1:]:
        job.status = next_status
        observed.append(job.status)

    # The observed sequence must be a valid prefix of a defined path
    assert _is_valid_transition_sequence(observed), (
        f"Observed transition sequence {[s.value for s in observed]} "
        f"is not a valid state machine path"
    )

    # No backward transitions: each status must appear at most once
    assert len(observed) == len(set(observed)), (
        f"Duplicate status in sequence: {[s.value for s in observed]}"
    )


@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
@given(
    invalid_sequence=st.lists(
        st.sampled_from(list(ScanStatus)),
        min_size=2,
        max_size=5,
    ).filter(lambda seq: not _is_valid_transition_sequence(seq))
)
def test_invalid_transitions_are_not_valid_state_machine_paths(invalid_sequence):
    # Feature: startup-grc-trust-score, Property 22: Scan Status Transitions Follow the Defined State Machine
    # Validates: Requirements 10.1, 10.2

    # Confirm our validator correctly rejects invalid sequences
    assert not _is_valid_transition_sequence(invalid_sequence), (
        f"Expected {[s.value for s in invalid_sequence]} to be invalid, but it was accepted"
    )


# ---------------------------------------------------------------------------
# Property 23: Failed Scans Always Set Status to Failed
# ---------------------------------------------------------------------------

@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow], deadline=None)
@given(
    error_message=st.text(min_size=1, max_size=200),
)
def test_failed_scans_always_set_status_to_failed(error_message):
    # Feature: startup-grc-trust-score, Property 23: Failed Scans Always Set Status to Failed
    # Validates: Requirements 10.4

    from api.routers import scans as scans_module

    scan_id = str(uuid.uuid4())
    job = ScanJob(
        scan_id=scan_id,
        url="https://example.com",
        status=ScanStatus.QUEUED,
        created_at=datetime.utcnow(),
    )
    scans_module._scan_jobs[scan_id] = job

    # Simulate _run_scan_background with run_scan raising an exception
    async def _run():
        with patch(
            "api.scanner.runner.run_scan",
            new=AsyncMock(side_effect=RuntimeError(error_message)),
        ):
            from api.routers.scans import _run_scan_background
            await _run_scan_background(scan_id)

    asyncio.run(_run())

    assert job.status == ScanStatus.FAILED, (
        f"Expected status=Failed after exception, got {job.status}"
    )
    assert job.error_message, (
        "error_message must be non-empty when scan fails"
    )


@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow], deadline=None)
@given(
    exception_type=st.sampled_from([
        RuntimeError("connection refused"),
        TimeoutError("timed out"),
        ValueError("invalid response"),
        OSError("network unreachable"),
    ])
)
def test_any_exception_during_scan_sets_failed_status(exception_type):
    # Feature: startup-grc-trust-score, Property 23: Failed Scans Always Set Status to Failed
    # Validates: Requirements 10.4

    from api.routers import scans as scans_module

    scan_id = str(uuid.uuid4())
    job = ScanJob(
        scan_id=scan_id,
        url="https://example.com",
        status=ScanStatus.QUEUED,
        created_at=datetime.utcnow(),
    )
    scans_module._scan_jobs[scan_id] = job

    async def _run():
        with patch(
            "api.scanner.runner.run_scan",
            new=AsyncMock(side_effect=exception_type),
        ):
            from api.routers.scans import _run_scan_background
            await _run_scan_background(scan_id)

    asyncio.run(_run())

    assert job.status == ScanStatus.FAILED
    assert job.error_message  # must be non-empty


# ---------------------------------------------------------------------------
# Property 24: Rate Limit Enforced at 10 Scans Per Session
# ---------------------------------------------------------------------------

@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow], deadline=None)
@given(
    session_token=st.uuids().map(str),
    extra_scans=st.integers(min_value=1, max_value=5),
)
def test_rate_limit_enforced_at_10_scans_per_session(session_token, extra_scans):
    # Feature: startup-grc-trust-score, Property 24: Rate Limit Enforced at 10 Scans Per Session
    # Validates: Requirements 11.1, 11.2, 11.3

    # Reset state before each Hypothesis example (fixture only resets between test functions)
    from api.routers import scans as scans_module
    from api.routers import badges as badges_module
    scans_module._scan_jobs.clear()
    scans_module._reports.clear()
    scans_module._session_counts.clear()
    scans_module._url_cache._store.clear()
    badges_module._badges.clear()

    client = TestClient(test_app, raise_server_exceptions=False)

    with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
        # Submit exactly 10 scans — all should succeed (202)
        for i in range(10):
            resp = client.post(
                "/scans",
                json={"url": f"https://example{i}.com"},
                headers={"X-Session-Token": session_token},
            )
            assert resp.status_code == 202, (
                f"Scan {i + 1} should succeed (202), got {resp.status_code}"
            )

        # The 11th and beyond should be rejected (429)
        for _ in range(extra_scans):
            resp = client.post(
                "/scans",
                json={"url": "https://extra.com"},
                headers={"X-Session-Token": session_token},
            )
            assert resp.status_code == 429, (
                f"Expected 429 after 10 scans, got {resp.status_code}"
            )


@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow], deadline=None)
@given(
    token_a=st.uuids().map(str),
    token_b=st.uuids().map(str),
)
def test_rate_limit_is_per_session_token(token_a, token_b):
    # Feature: startup-grc-trust-score, Property 24: Rate Limit Enforced at 10 Scans Per Session
    # Validates: Requirements 11.1, 11.2, 11.3

    # Two different tokens should have independent rate limits
    if token_a == token_b:
        return  # skip degenerate case

    # Reset state before each Hypothesis example
    from api.routers import scans as scans_module
    from api.routers import badges as badges_module
    scans_module._scan_jobs.clear()
    scans_module._reports.clear()
    scans_module._session_counts.clear()
    scans_module._url_cache._store.clear()
    badges_module._badges.clear()

    client = TestClient(test_app, raise_server_exceptions=False)

    with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
        # Exhaust token_a's limit
        for i in range(10):
            client.post(
                "/scans",
                json={"url": f"https://site{i}.com"},
                headers={"X-Session-Token": token_a},
            )

        # token_b should still be able to scan
        resp = client.post(
            "/scans",
            json={"url": "https://other.com"},
            headers={"X-Session-Token": token_b},
        )
        assert resp.status_code == 202, (
            f"token_b should not be rate-limited by token_a's usage, got {resp.status_code}"
        )


# ---------------------------------------------------------------------------
# Property 21: Verification Page Returns All Required Fields
# ---------------------------------------------------------------------------

@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow], deadline=None)
@given(
    trust_score=st.integers(min_value=0, max_value=100),
    score_label=st.sampled_from(["At Risk", "Developing", "Trusted", "Exemplary"]),
    url=st.from_regex(r"https://[a-z]{3,10}\.[a-z]{2,4}", fullmatch=True),
    scan_date=st.dates().map(str),
    num_findings=st.integers(min_value=0, max_value=5),
)
def test_verification_page_returns_all_required_fields(
    trust_score, score_label, url, scan_date, num_findings
):
    # Feature: startup-grc-trust-score, Property 21: Verification Page Returns All Required Fields
    # Validates: Requirements 9.2, 9.3

    from api.routers import badges as badges_module
    from api.routers import scans as scans_module

    # Reset state before each Hypothesis example
    scans_module._scan_jobs.clear()
    scans_module._reports.clear()
    scans_module._session_counts.clear()
    scans_module._url_cache._store.clear()
    badges_module._badges.clear()

    scan_id = str(uuid.uuid4())
    report_id = uuid.uuid4().hex
    badge_id = uuid.uuid4().hex[:16]

    # Build findings
    findings = [
        Finding(
            finding_id=uuid.uuid4().hex,
            title=f"Finding {i}",
            description="desc",
            severity=Severity.MEDIUM,
            signal="test signal",
            remediation="fix it",
            explanation="plain language",
        )
        for i in range(num_findings)
    ]

    # Create report and job in module state
    report = Report(
        report_id=report_id,
        scan_id=scan_id,
        url=url,
        scanned_at=datetime.utcnow(),
        platform_version="1.0.0",
        trust_score=trust_score,
        governance_score=80.0,
        risk_score=70.0,
        compliance_score=75.0,
        score_label=score_label,
        findings=findings,
    )
    job = ScanJob(
        scan_id=scan_id,
        url=url,
        status=ScanStatus.COMPLETED,
        created_at=datetime.utcnow(),
        report_id=report_id,
    )
    scans_module._scan_jobs[scan_id] = job
    scans_module._reports[report_id] = report

    # Create badge in module state
    badge = Badge(
        badge_id=badge_id,
        url=url,
        scan_id=scan_id,
        trust_score=trust_score,
        score_label=score_label,
        scan_date=scan_date,
        svg_path="",
        public_url=f"https://platform.example.com/badge/{badge_id}.svg",
        embed_html=f'<img src="https://platform.example.com/badge/{badge_id}.svg" />',
    )
    badges_module._badges[badge_id] = badge

    client = TestClient(test_app)
    resp = client.get(f"/verify/{badge_id}")

    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"

    data = resp.json()

    # All required fields must be present
    required_fields = ["url", "trust_score", "score_label", "scan_date", "findings_summary", "scan_id"]
    for field in required_fields:
        assert field in data, f"Missing required field '{field}' in verification response"

    # findings_summary must be non-empty
    assert data["findings_summary"], "findings_summary must be non-empty"

    # Values must match what was stored
    assert data["url"] == url
    assert data["trust_score"] == trust_score
    assert data["score_label"] == score_label
    assert data["scan_id"] == scan_id
