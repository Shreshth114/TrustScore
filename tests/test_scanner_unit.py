"""Unit tests for scanner modules.

Covers:
  - fetch_url: timeout raises ScanTimeoutError, success returns response
  - check_security_headers: all present, none present, case-insensitive
  - parse_compliance_signals: privacy policy, cookie consent, ToS, empty HTML
  - run_scan: 4xx/5xx status recorded, timeout propagates

Requirements: 2.1, 2.6, 2.7
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from api.scanner.fetcher import fetch_url, ScanTimeoutError
from api.scanner.header_checker import check_security_headers
from api.scanner.html_parser import parse_compliance_signals
from api.scanner.runner import run_scan


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_mock_client(status_code=200, headers=None, text=""):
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

    return mock_cm, mock_client


# ---------------------------------------------------------------------------
# fetch_url tests
# ---------------------------------------------------------------------------

def test_fetch_url_timeout_raises_scan_timeout_error():
    """fetch_url should raise ScanTimeoutError when the client raises TimeoutException."""
    mock_session = AsyncMock()
    mock_session.get = AsyncMock(side_effect=httpx.TimeoutException("timed out"))

    with pytest.raises(ScanTimeoutError):
        asyncio.run(fetch_url("https://example.com", mock_session))


def test_fetch_url_success_returns_response():
    """fetch_url should return the response on a successful 200 request."""
    mock_response = MagicMock()
    mock_response.status_code = 200

    mock_session = AsyncMock()
    mock_session.get = AsyncMock(return_value=mock_response)

    result = asyncio.run(fetch_url("https://example.com", mock_session))

    assert result is mock_response
    assert result.status_code == 200


# ---------------------------------------------------------------------------
# check_security_headers tests
# ---------------------------------------------------------------------------

def test_header_checker_all_present():
    """All five security headers present should return all flags True."""
    headers = {
        "content-security-policy": "default-src 'self'",
        "strict-transport-security": "max-age=31536000",
        "x-frame-options": "DENY",
        "x-content-type-options": "nosniff",
        "referrer-policy": "no-referrer",
    }
    result = check_security_headers(headers)

    assert result["has_csp"] is True
    assert result["has_hsts"] is True
    assert result["has_x_frame_options"] is True
    assert result["has_x_content_type_options"] is True
    assert result["has_referrer_policy"] is True


def test_header_checker_none_present():
    """Empty headers dict should return all flags False."""
    result = check_security_headers({})

    assert result["has_csp"] is False
    assert result["has_hsts"] is False
    assert result["has_x_frame_options"] is False
    assert result["has_x_content_type_options"] is False
    assert result["has_referrer_policy"] is False


def test_header_checker_case_insensitive():
    """Header matching should be case-insensitive (mixed-case keys detected)."""
    headers = {
        "Content-Security-Policy": "default-src 'self'",
        "Strict-Transport-Security": "max-age=31536000",
        "X-Frame-Options": "SAMEORIGIN",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin",
    }
    result = check_security_headers(headers)

    assert result["has_csp"] is True
    assert result["has_hsts"] is True
    assert result["has_x_frame_options"] is True
    assert result["has_x_content_type_options"] is True
    assert result["has_referrer_policy"] is True


# ---------------------------------------------------------------------------
# parse_compliance_signals tests
# ---------------------------------------------------------------------------

def test_html_parser_privacy_policy_link():
    """HTML with a privacy policy link should set has_privacy_policy_link=True."""
    html = '<html><body><a href="/privacy">Privacy Policy</a></body></html>'
    result = parse_compliance_signals(html)

    assert result["has_privacy_policy_link"] is True


def test_html_parser_cookie_consent():
    """HTML with cookie consent text should set has_cookie_consent=True."""
    html = "<html><body><p>We use cookies to improve your experience.</p></body></html>"
    result = parse_compliance_signals(html)

    assert result["has_cookie_consent"] is True


def test_html_parser_tos_link():
    """HTML with a Terms of Service link should set has_tos_link=True."""
    html = '<html><body><a href="/terms">Terms of Service</a></body></html>'
    result = parse_compliance_signals(html)

    assert result["has_tos_link"] is True


def test_html_parser_none_present():
    """Empty HTML should return all compliance flags False."""
    result = parse_compliance_signals("")

    assert result["has_privacy_policy_link"] is False
    assert result["has_cookie_consent"] is False
    assert result["has_tos_link"] is False


# ---------------------------------------------------------------------------
# run_scan tests — 4xx/5xx status recording and timeout propagation
# ---------------------------------------------------------------------------

def test_run_scan_404_status_recorded():
    """run_scan should record http_status=404 in RawScanData for a 404 response."""
    mock_cm, _ = make_mock_client(status_code=404)

    with patch("api.scanner.runner.check_tls", return_value=(False, None)):
        with patch("api.scanner.runner.httpx.AsyncClient", return_value=mock_cm):
            result = asyncio.run(run_scan("https://example.com"))

    assert result.http_status == 404


def test_run_scan_500_status_recorded():
    """run_scan should record http_status=500 in RawScanData for a 500 response."""
    mock_cm, _ = make_mock_client(status_code=500)

    with patch("api.scanner.runner.check_tls", return_value=(False, None)):
        with patch("api.scanner.runner.httpx.AsyncClient", return_value=mock_cm):
            result = asyncio.run(run_scan("https://example.com"))

    assert result.http_status == 500


def test_run_scan_timeout_propagates():
    """run_scan should propagate ScanTimeoutError when fetch_url raises it."""
    with patch("api.scanner.runner.check_tls", return_value=(False, None)):
        with patch(
            "api.scanner.runner.fetch_url",
            new=AsyncMock(side_effect=ScanTimeoutError("timed out")),
        ):
            with pytest.raises(ScanTimeoutError):
                asyncio.run(run_scan("https://example.com"))
