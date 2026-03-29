"""Unit tests for the in-memory TTLCache.

Covers:
  - Cache hit returns the same value within TTL
  - Cache miss after TTL expiry (mocked datetime)
  - has() returns True for a valid key, False for a missing key
  - get() returns None for a missing key

Requirements: 3.8
"""

from datetime import datetime, timedelta
from unittest.mock import patch

from api.cache import TTLCache


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_cache() -> TTLCache:
    return TTLCache()


# ---------------------------------------------------------------------------
# Cache hit within TTL
# ---------------------------------------------------------------------------

def test_cache_hit_returns_same_value():
    """get() returns the stored value when called within the TTL window."""
    cache = _make_cache()
    cache.set("https://example.com", {"score": 85}, ttl_seconds=3600)

    result = cache.get("https://example.com")

    assert result == {"score": 85}


def test_cache_hit_preserves_complex_value():
    """Stored objects are returned by reference (no serialization)."""
    cache = _make_cache()
    payload = {"trust_score": 72, "findings": ["a", "b"]}
    cache.set("key", payload, ttl_seconds=60)

    assert cache.get("key") is payload


# ---------------------------------------------------------------------------
# Cache miss for missing key
# ---------------------------------------------------------------------------

def test_get_returns_none_for_missing_key():
    """get() returns None when the key has never been set."""
    cache = _make_cache()
    assert cache.get("nonexistent") is None


def test_has_returns_false_for_missing_key():
    """has() returns False when the key has never been set."""
    cache = _make_cache()
    assert cache.has("nonexistent") is False


# ---------------------------------------------------------------------------
# has() for valid key
# ---------------------------------------------------------------------------

def test_has_returns_true_for_valid_key():
    """has() returns True immediately after set() within TTL."""
    cache = _make_cache()
    cache.set("url", "report_data", ttl_seconds=3600)
    assert cache.has("url") is True


# ---------------------------------------------------------------------------
# Cache miss after TTL expiry (mocked datetime)
# ---------------------------------------------------------------------------

def test_get_returns_none_after_ttl_expiry():
    """get() returns None once the TTL has elapsed (datetime mocked)."""
    cache = _make_cache()

    # Set the item with a 60-second TTL at a fixed "now"
    fake_now = datetime(2024, 1, 1, 12, 0, 0)
    with patch("api.cache.datetime") as mock_dt:
        mock_dt.now.return_value = fake_now
        # timedelta must still work normally
        mock_dt.side_effect = None
        # Restore timedelta so expiry arithmetic works
        import datetime as _dt_module
        mock_dt.now.return_value = fake_now
        # We need timedelta to work; patch only datetime.now
        cache._store["url"] = ("report", fake_now + timedelta(seconds=60))

    # Advance time past expiry
    future = datetime(2024, 1, 1, 12, 1, 1)  # 61 seconds later
    with patch("api.cache.datetime") as mock_dt:
        mock_dt.now.return_value = future
        result = cache.get("url")

    assert result is None


def test_has_returns_false_after_ttl_expiry():
    """has() returns False once the TTL has elapsed (datetime mocked)."""
    cache = _make_cache()

    fake_now = datetime(2024, 1, 1, 12, 0, 0)
    cache._store["url"] = ("report", fake_now + timedelta(seconds=60))

    future = datetime(2024, 1, 1, 12, 1, 1)
    with patch("api.cache.datetime") as mock_dt:
        mock_dt.now.return_value = future
        result = cache.has("url")

    assert result is False


# ---------------------------------------------------------------------------
# Overwrite / update behaviour
# ---------------------------------------------------------------------------

def test_set_overwrites_existing_key():
    """Calling set() again on the same key replaces the previous value."""
    cache = _make_cache()
    cache.set("key", "first", ttl_seconds=3600)
    cache.set("key", "second", ttl_seconds=3600)

    assert cache.get("key") == "second"
