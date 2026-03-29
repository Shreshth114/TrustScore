"""Property-based tests for scanner invariants.

Properties tested:
  - Property 4: Scanner Populates All RawScanData Fields
  - Property 5: Scanner Never Exceeds 20 Outbound Requests
  - Property 6: Scanner Always Sets Platform User-Agent

Feature: startup-grc-trust-score

Requirements: 2.2, 2.4, 2.5, 2.8, 2.9
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from api.scanner.runner import run_scan
from api.scanner.fetcher import PLATFORM_USER_AGENT


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_mock_client(status_code=200, headers=None, text="<html></html>"):
    """Build a mock async context manager that simulates httpx.AsyncClient."""
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.headers = headers or {}
    mock_response.text = text

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_client)
    mock_cm.__aexit__ = AsyncMock(return_value=False)

    return mock_cm, mock_client, mock_response


# Hypothesis strategies
status_codes = st.integers(min_value=100, max_value=599)

response_headers = st.dictionaries(
    st.sampled_from([
        "content-security-policy",
        "strict-transport-security",
        "x-frame-options",
        "x-content-type-options",
        "referrer-policy",
        "content-type",
    ]),
    st.text(min_size=1, max_size=50),
)

html_bodies = st.text(max_size=200)


# ---------------------------------------------------------------------------
# Property 4: Scanner Populates All RawScanData Fields
# ---------------------------------------------------------------------------

@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
@given(
    status_code=status_codes,
    headers=response_headers,
    body=html_bodies,
)
def test_scanner_populates_all_rawscandata_fields(status_code, headers, body):
    # Feature: startup-grc-trust-score, Property 4: Scanner Populates All RawScanData Fields
    # Validates: Requirements 2.2, 2.4, 2.5

    mock_cm, mock_client, _ = make_mock_client(
        status_code=status_code,
        headers=headers,
        text=body,
    )

    with patch("api.scanner.runner.check_tls", return_value=(False, None)):
        with patch("api.scanner.runner.httpx.AsyncClient", return_value=mock_cm):
            result = asyncio.run(run_scan("https://example.com"))

    # url must be a string
    assert isinstance(result.url, str)

    # request_count must be a non-negative int
    assert isinstance(result.request_count, int)
    assert result.request_count >= 0

    # scan_duration_ms must be a non-negative int
    assert isinstance(result.scan_duration_ms, int)
    assert result.scan_duration_ms >= 0

    # tls_valid must be a bool
    assert isinstance(result.tls_valid, bool)

    # security header flags must be bools
    assert isinstance(result.has_hsts, bool)
    assert isinstance(result.has_csp, bool)
    assert isinstance(result.has_x_frame_options, bool)
    assert isinstance(result.has_x_content_type_options, bool)
    assert isinstance(result.has_referrer_policy, bool)

    # compliance flags must be bools
    assert isinstance(result.has_privacy_policy_link, bool)
    assert isinstance(result.has_cookie_consent, bool)
    assert isinstance(result.has_tos_link, bool)

    # well-known flags must be bools
    assert isinstance(result.has_robots_txt, bool)
    assert isinstance(result.has_security_txt, bool)

    # response_headers must be a dict
    assert isinstance(result.response_headers, dict)


# ---------------------------------------------------------------------------
# Property 5: Scanner Never Exceeds 20 Outbound Requests
# ---------------------------------------------------------------------------

@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
@given(
    status_code=status_codes,
    headers=response_headers,
    body=html_bodies,
)
def test_scanner_never_exceeds_20_outbound_requests(status_code, headers, body):
    # Feature: startup-grc-trust-score, Property 5: Scanner Never Exceeds 20 Outbound Requests
    # Validates: Requirements 2.9

    mock_cm, mock_client, _ = make_mock_client(
        status_code=status_code,
        headers=headers,
        text=body,
    )

    with patch("api.scanner.runner.check_tls", return_value=(False, None)):
        with patch("api.scanner.runner.httpx.AsyncClient", return_value=mock_cm):
            result = asyncio.run(run_scan("https://example.com"))

    assert result.request_count <= 20


# ---------------------------------------------------------------------------
# Property 6: Scanner Always Sets Platform User-Agent
# ---------------------------------------------------------------------------

@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
@given(
    status_code=status_codes,
    headers=response_headers,
    body=html_bodies,
)
def test_scanner_always_sets_platform_user_agent(status_code, headers, body):
    # Feature: startup-grc-trust-score, Property 6: Scanner Always Sets Platform User-Agent
    # Validates: Requirements 2.8

    mock_cm, mock_client, _ = make_mock_client(
        status_code=status_code,
        headers=headers,
        text=body,
    )

    with patch("api.scanner.runner.check_tls", return_value=(False, None)):
        with patch("api.scanner.runner.httpx.AsyncClient", return_value=mock_cm):
            result = asyncio.run(run_scan("https://example.com"))

    # Every call to mock_client.get must have included the platform User-Agent
    for call in mock_client.get.call_args_list:
        call_headers = call.kwargs.get("headers", {})
        assert "User-Agent" in call_headers, (
            f"A get() call was made without a User-Agent header: {call}"
        )
        assert call_headers["User-Agent"] == PLATFORM_USER_AGENT, (
            f"Expected User-Agent {PLATFORM_USER_AGENT!r}, "
            f"got {call_headers['User-Agent']!r}"
        )
