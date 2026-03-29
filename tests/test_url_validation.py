"""Unit tests for URL validation, normalization, and private IP detection.

Requirements: 1.2, 1.3, 1.6
"""

import pytest
from api.scanner.fetcher import validate_url, normalize_url, is_private_ip


# ---------------------------------------------------------------------------
# validate_url — known-good URLs
# ---------------------------------------------------------------------------

class TestValidateUrlGood:
    """validate_url should accept well-formed http/https URLs with public hostnames."""

    @pytest.mark.parametrize("url", [
        "http://example.com",
        "https://example.com",
        "https://example.com/home",
        "https://example.com/",
        "https://sub.domain.example.com/path/to/page",
        "http://example.com:8080/path",
    ])
    def test_valid_url_is_accepted(self, url):
        valid, msg = validate_url(url)
        assert valid is True, f"Expected {url!r} to be valid, got error: {msg}"
        assert msg == ""


# ---------------------------------------------------------------------------
# validate_url — known-bad URLs
# ---------------------------------------------------------------------------

class TestValidateUrlBad:
    """validate_url should reject malformed, unsupported-scheme, and private-IP URLs."""

    def test_empty_string(self):
        valid, msg = validate_url("")
        assert valid is False
        assert msg  # non-empty error message

    def test_ftp_scheme(self):
        valid, msg = validate_url("ftp://example.com")
        assert valid is False
        assert msg

    def test_ssh_scheme(self):
        valid, msg = validate_url("ssh://example.com")
        assert valid is False
        assert msg

    def test_no_scheme(self):
        valid, msg = validate_url("not-a-url")
        assert valid is False
        assert msg

    def test_missing_scheme_with_slashes(self):
        valid, msg = validate_url("://missing-scheme.com")
        assert valid is False
        assert msg

    def test_http_no_hostname(self):
        valid, msg = validate_url("http://")
        assert valid is False
        assert msg

    def test_https_no_hostname(self):
        valid, msg = validate_url("https://")
        assert valid is False
        assert msg

    # Private IP ranges — Requirement 1.6
    @pytest.mark.parametrize("url", [
        "http://10.0.0.1",
        "http://10.255.255.255",
        "http://192.168.1.1",
        "http://172.16.0.1",
        "http://172.31.255.255",
        "http://127.0.0.1",
        "http://127.0.0.1:8080",
    ])
    def test_private_ip_is_rejected(self, url):
        valid, msg = validate_url(url)
        assert valid is False, f"Expected {url!r} to be rejected as private IP"
        assert msg


# ---------------------------------------------------------------------------
# is_private_ip
# ---------------------------------------------------------------------------

class TestIsPrivateIp:
    """is_private_ip should correctly identify private/loopback addresses."""

    @pytest.mark.parametrize("hostname", [
        "10.0.0.1",
        "10.255.255.255",
        "192.168.0.1",
        "192.168.255.255",
        "172.16.0.1",
        "172.31.255.255",
        "127.0.0.1",
        "127.255.255.255",
    ])
    def test_private_addresses_return_true(self, hostname):
        assert is_private_ip(hostname) is True

    @pytest.mark.parametrize("hostname", [
        "example.com",
        "8.8.8.8",
        "1.1.1.1",
        "93.184.216.34",  # example.com IP
    ])
    def test_public_addresses_return_false(self, hostname):
        assert is_private_ip(hostname) is False

    def test_domain_name_returns_false(self):
        # Domain names are not IP addresses — should not be flagged
        assert is_private_ip("example.com") is False

    def test_invalid_ip_string_returns_false(self):
        assert is_private_ip("not-an-ip") is False


# ---------------------------------------------------------------------------
# normalize_url
# ---------------------------------------------------------------------------

class TestNormalizeUrl:
    """normalize_url should strip query parameters and fragments."""

    def test_strips_query_and_fragment(self):
        result = normalize_url("https://example.com/?utm_source=test#section")
        assert result == "https://example.com/"

    def test_strips_query_params_with_path(self):
        result = normalize_url("https://example.com/path?key=value&other=123")
        assert result == "https://example.com/path"

    def test_strips_fragment_only(self):
        result = normalize_url("https://example.com#anchor")
        assert result == "https://example.com"

    def test_clean_url_unchanged(self):
        url = "https://example.com/path"
        assert normalize_url(url) == url

    def test_preserves_scheme_host_path(self):
        result = normalize_url("https://sub.example.com/a/b/c?x=1#y")
        assert result == "https://sub.example.com/a/b/c"
