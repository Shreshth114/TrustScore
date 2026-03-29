"""Unit tests for URL validation, normalization, and private IP detection.

Tests the functions in api/scanner/fetcher.py:
  - validate_url(url: str) -> tuple[bool, str]
  - normalize_url(url: str) -> str
  - is_private_ip(hostname: str) -> bool

Requirements: 1.2, 1.3, 1.6
"""

import pytest
from api.scanner.fetcher import validate_url, normalize_url, is_private_ip


# ---------------------------------------------------------------------------
# validate_url — known-good URLs
# ---------------------------------------------------------------------------

class TestValidateUrlGood:
    """validate_url accepts well-formed http/https URLs with public hostnames."""

    def test_http_plain(self):
        valid, msg = validate_url("http://example.com")
        assert valid is True
        assert msg == ""

    def test_https_plain(self):
        valid, msg = validate_url("https://example.com")
        assert valid is True
        assert msg == ""

    def test_https_with_path(self):
        valid, msg = validate_url("https://example.com/path")
        assert valid is True
        assert msg == ""

    def test_https_trailing_slash(self):
        valid, msg = validate_url("https://example.com/")
        assert valid is True
        assert msg == ""


# ---------------------------------------------------------------------------
# validate_url — invalid scheme
# ---------------------------------------------------------------------------

class TestValidateUrlInvalidScheme:
    """validate_url rejects URLs with non-http/https schemes."""

    def test_ftp_scheme(self):
        valid, msg = validate_url("ftp://example.com")
        assert valid is False
        assert msg

    def test_ssh_scheme(self):
        valid, msg = validate_url("ssh://example.com")
        assert valid is False
        assert msg


# ---------------------------------------------------------------------------
# validate_url — no scheme
# ---------------------------------------------------------------------------

class TestValidateUrlNoScheme:
    """validate_url rejects URLs that are missing a scheme."""

    def test_bare_domain(self):
        valid, msg = validate_url("example.com")
        assert valid is False
        assert msg

    def test_double_slash_no_scheme(self):
        valid, msg = validate_url("//example.com")
        assert valid is False
        assert msg


# ---------------------------------------------------------------------------
# validate_url — empty / whitespace
# ---------------------------------------------------------------------------

class TestValidateUrlEmpty:
    """validate_url rejects empty strings and whitespace-only inputs."""

    def test_empty_string(self):
        valid, msg = validate_url("")
        assert valid is False
        assert msg

    def test_whitespace_only(self):
        valid, msg = validate_url("   ")
        assert valid is False
        assert msg


# ---------------------------------------------------------------------------
# validate_url — private IP ranges (Requirement 1.6)
# ---------------------------------------------------------------------------

class TestValidateUrlPrivateIp:
    """validate_url rejects URLs whose hostname is a private IP address."""

    def test_class_a_private(self):
        valid, msg = validate_url("http://10.0.0.1")
        assert valid is False
        assert msg

    def test_class_c_private(self):
        valid, msg = validate_url("http://192.168.1.1")
        assert valid is False
        assert msg

    def test_class_b_private(self):
        valid, msg = validate_url("http://172.16.0.1")
        assert valid is False
        assert msg

    def test_loopback(self):
        valid, msg = validate_url("http://127.0.0.1")
        assert valid is False
        assert msg


# ---------------------------------------------------------------------------
# normalize_url — query and fragment stripping (Requirement 2.10, 7.3)
# ---------------------------------------------------------------------------

class TestNormalizeUrl:
    """normalize_url strips query parameters and fragments, preserving scheme/host/path."""

    def test_strips_query(self):
        result = normalize_url("https://example.com/?utm_source=test")
        assert result == "https://example.com/"

    def test_strips_fragment(self):
        result = normalize_url("https://example.com/#section")
        assert result == "https://example.com/"

    def test_strips_query_and_fragment(self):
        result = normalize_url("https://example.com/?q=1#frag")
        assert result == "https://example.com/"

    def test_clean_url_unchanged(self):
        url = "https://example.com/path"
        assert normalize_url(url) == url
