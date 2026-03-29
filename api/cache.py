# In-memory TTL cache keyed by normalized URL

from datetime import datetime, timedelta
from typing import Any, Optional


class TTLCache:
    """In-process dictionary-backed cache with per-entry TTL support.

    Each entry is stored as a ``(value, expiry_datetime)`` tuple.
    The default TTL is 86400 seconds (24 hours), matching Requirement 3.8.
    """

    def __init__(self) -> None:
        self._store: dict[str, tuple[Any, datetime]] = {}

    def get(self, key: str) -> Optional[Any]:
        """Return the cached value for *key*, or ``None`` if absent or expired."""
        entry = self._store.get(key)
        if entry is None:
            return None
        value, expiry = entry
        if datetime.now() >= expiry:
            # Lazily evict the expired entry
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: int = 86400) -> None:
        """Store *value* under *key* with an expiry of *ttl_seconds* from now."""
        expiry = datetime.now() + timedelta(seconds=ttl_seconds)
        self._store[key] = (value, expiry)

    def has(self, key: str) -> bool:
        """Return ``True`` if *key* exists in the cache and has not expired."""
        return self.get(key) is not None
