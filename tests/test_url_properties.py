"""
Property-based tests for URL validation and normalization.
Feature: startup-grc-trust-score
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from urllib.parse import urlparse, urlencode
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from api.scanner.fetcher import validate_url, normalize_url, is_private_ip

# ---------------------------------------------------------------------------
# Helpers / Strategies
# ---------------------------------------------------------------------------

# Valid public hostnames (not IPs, not private)
PUBLIC_HOSTNAMES = st.sampled_from([
    "example.com",
    "google.com",
    "github.com",
    "openai.com",
    "mozilla.org",
    "python.org",
    "fastapi.tiangolo.com",
    "docs.python.org",
    "en.wikipedia.org",
    "stackoverflow.com",
])

VALID_SCHEMES = st.sampled_from(["http", "https"])

INVALID_SCHEMES = st.sampled_from(["ftp", "ssh", "file", "ws", "wss", "mailto", "data"])


def build_url(scheme: str, host: str, path: str = "", query: str = "", fragment: str = "") -> str:
    """Assemble a URL string from parts."""
    url = f"{scheme}://{host}"
    if path:
        url += path if path.startswith("/") else f"/{path}"
    if query:
        url += f"?{query}"
    if fragment:
        url += f"#{fragment}"
    return url


# ---------------------------------------------------------------------------
# Property 1: URL Validation Accepts Valid and Rejects Invalid URLs
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(scheme=VALID_SCHEMES, host=PUBLIC_HOSTNAMES)
def test_valid_http_https_urls_are_accepted(scheme, host):
    # Feature: startup-grc-trust-score, Property 1: URL Validation Accepts Valid and Rejects Invalid URLs
    url = build_url(scheme, host)
    valid, msg = validate_url(url)
    assert valid is True, f"Expected valid URL to be accepted: {url!r}, got error: {msg}"
    assert msg == "", f"Expected empty error message for valid URL, got: {msg!r}"


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(scheme=VALID_SCHEMES, host=PUBLIC_HOSTNAMES, path=st.sampled_from(["/", "/home", "/about", "/path/to/page"]))
def test_valid_urls_with_paths_are_accepted(scheme, host, path):
    # Feature: startup-grc-trust-score, Property 1: URL Validation Accepts Valid and Rejects Invalid URLs
    url = build_url(scheme, host, path)
    valid, msg = validate_url(url)
    assert valid is True, f"Expected URL with path to be accepted: {url!r}, got: {msg}"


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(scheme=INVALID_SCHEMES, host=PUBLIC_HOSTNAMES)
def test_invalid_scheme_urls_are_rejected(scheme, host):
    # Feature: startup-grc-trust-score, Property 1: URL Validation Accepts Valid and Rejects Invalid URLs
    url = build_url(scheme, host)
    valid, msg = validate_url(url)
    assert valid is False, f"Expected URL with invalid scheme to be rejected: {url!r}"
    assert msg != "", "Expected non-empty error message for invalid scheme"


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(text=st.sampled_from([
    "",
    "   ",
    "not-a-url",
    "://missing-scheme.com",
    "http://",
    "https://",
    "just-hostname",
    "ftp://example.com",
    "file:///etc/passwd",
]))
def test_malformed_and_empty_inputs_are_rejected(text):
    # Feature: startup-grc-trust-score, Property 1: URL Validation Accepts Valid and Rejects Invalid URLs
    valid, msg = validate_url(text)
    assert valid is False, f"Expected malformed input to be rejected: {text!r}"
    assert msg != "", f"Expected non-empty error message for: {text!r}"


# ---------------------------------------------------------------------------
# Property 2: Private IP URLs Are Always Rejected
# ---------------------------------------------------------------------------

def _make_private_ip_strategy():
    """Generate IP strings from private ranges."""
    # 10.x.x.x
    ten_block = st.builds(
        lambda a, b, c: f"10.{a}.{b}.{c}",
        st.integers(min_value=0, max_value=255),
        st.integers(min_value=0, max_value=255),
        st.integers(min_value=0, max_value=255),
    )
    # 172.16.x.x – 172.31.x.x
    one_seventy_two_block = st.builds(
        lambda b, c, d: f"172.{b}.{c}.{d}",
        st.integers(min_value=16, max_value=31),
        st.integers(min_value=0, max_value=255),
        st.integers(min_value=0, max_value=255),
    )
    # 192.168.x.x
    one_ninety_two_block = st.builds(
        lambda c, d: f"192.168.{c}.{d}",
        st.integers(min_value=0, max_value=255),
        st.integers(min_value=0, max_value=255),
    )
    # 127.x.x.x
    loopback_block = st.builds(
        lambda b, c, d: f"127.{b}.{c}.{d}",
        st.integers(min_value=0, max_value=255),
        st.integers(min_value=0, max_value=255),
        st.integers(min_value=0, max_value=255),
    )
    return st.one_of(ten_block, one_seventy_two_block, one_ninety_two_block, loopback_block)


PRIVATE_IP_STRATEGY = _make_private_ip_strategy()


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(scheme=VALID_SCHEMES, ip=PRIVATE_IP_STRATEGY)
def test_private_ip_urls_are_always_rejected(scheme, ip):
    # Feature: startup-grc-trust-score, Property 2: Private IP URLs Are Always Rejected
    url = build_url(scheme, ip)
    valid, msg = validate_url(url)
    assert valid is False, f"Expected private IP URL to be rejected: {url!r}"
    assert msg != "", f"Expected non-empty error message for private IP URL: {url!r}"


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(ip=PRIVATE_IP_STRATEGY)
def test_is_private_ip_returns_true_for_private_ranges(ip):
    # Feature: startup-grc-trust-score, Property 2: Private IP URLs Are Always Rejected
    assert is_private_ip(ip) is True, f"Expected {ip!r} to be identified as private IP"


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(host=PUBLIC_HOSTNAMES)
def test_is_private_ip_returns_false_for_public_hostnames(host):
    # Feature: startup-grc-trust-score, Property 2: Private IP URLs Are Always Rejected
    assert is_private_ip(host) is False, f"Expected public hostname {host!r} to not be private IP"


# ---------------------------------------------------------------------------
# Property 3: URL Normalization Strips Query Parameters and Fragments
# ---------------------------------------------------------------------------

QUERY_KEYS = st.text(alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), min_codepoint=65), min_size=1, max_size=10)
QUERY_VALUES = st.text(alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), min_codepoint=65), min_size=0, max_size=20)
FRAGMENT_TEXT = st.text(alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), min_codepoint=65), min_size=1, max_size=20)
PATH_TEXT = st.sampled_from(["", "/", "/path", "/path/to/page", "/about"])


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    scheme=VALID_SCHEMES,
    host=PUBLIC_HOSTNAMES,
    path=PATH_TEXT,
    key=QUERY_KEYS,
    value=QUERY_VALUES,
)
def test_normalize_url_strips_query_parameters(scheme, host, path, key, value):
    # Feature: startup-grc-trust-score, Property 3: URL Normalization Strips Query Parameters and Fragments
    query = f"{key}={value}"
    url = build_url(scheme, host, path, query=query)
    normalized = normalize_url(url)

    parsed = urlparse(normalized)
    assert parsed.query == "", f"Normalized URL should have no query params, got: {normalized!r}"
    assert parsed.fragment == "", f"Normalized URL should have no fragment, got: {normalized!r}"
    # Scheme, host, and path must be preserved
    assert parsed.scheme == scheme, f"Scheme changed after normalization: {normalized!r}"
    assert parsed.netloc == host, f"Host changed after normalization: {normalized!r}"


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    scheme=VALID_SCHEMES,
    host=PUBLIC_HOSTNAMES,
    path=PATH_TEXT,
    fragment=FRAGMENT_TEXT,
)
def test_normalize_url_strips_fragments(scheme, host, path, fragment):
    # Feature: startup-grc-trust-score, Property 3: URL Normalization Strips Query Parameters and Fragments
    url = build_url(scheme, host, path, fragment=fragment)
    normalized = normalize_url(url)

    parsed = urlparse(normalized)
    assert parsed.fragment == "", f"Normalized URL should have no fragment, got: {normalized!r}"
    assert parsed.query == "", f"Normalized URL should have no query, got: {normalized!r}"
    assert parsed.scheme == scheme
    assert parsed.netloc == host


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    scheme=VALID_SCHEMES,
    host=PUBLIC_HOSTNAMES,
    path=PATH_TEXT,
    key=QUERY_KEYS,
    value=QUERY_VALUES,
    fragment=FRAGMENT_TEXT,
)
def test_normalize_url_strips_both_query_and_fragment(scheme, host, path, key, value, fragment):
    # Feature: startup-grc-trust-score, Property 3: URL Normalization Strips Query Parameters and Fragments
    query = f"{key}={value}"
    url = build_url(scheme, host, path, query=query, fragment=fragment)
    normalized = normalize_url(url)

    parsed_original = urlparse(url)
    parsed_normalized = urlparse(normalized)

    assert parsed_normalized.query == "", f"Query not stripped: {normalized!r}"
    assert parsed_normalized.fragment == "", f"Fragment not stripped: {normalized!r}"
    # Core components preserved
    assert parsed_normalized.scheme == parsed_original.scheme
    assert parsed_normalized.netloc == parsed_original.netloc
    assert parsed_normalized.path == parsed_original.path


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(scheme=VALID_SCHEMES, host=PUBLIC_HOSTNAMES, path=PATH_TEXT)
def test_normalize_url_is_idempotent(scheme, host, path):
    # Feature: startup-grc-trust-score, Property 3: URL Normalization Strips Query Parameters and Fragments
    # A URL without query/fragment should be unchanged by normalization
    url = build_url(scheme, host, path)
    normalized_once = normalize_url(url)
    normalized_twice = normalize_url(normalized_once)
    assert normalized_once == normalized_twice, (
        f"normalize_url is not idempotent: first={normalized_once!r}, second={normalized_twice!r}"
    )
