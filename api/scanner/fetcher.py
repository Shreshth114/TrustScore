# Async HTTP fetcher, URL normalization, private IP check

import ipaddress
from urllib.parse import urlparse, urlunparse
from typing import Optional

import httpx


# Module-level constants
PLATFORM_USER_AGENT = "GRCTrustScoreBot/1.0 (+https://platform.example.com)"
MAX_REQUESTS_PER_SCAN = 20
FETCH_TIMEOUT = 15.0


class ScanTimeoutError(Exception):
    """Raised when the target site does not respond within the allowed timeout."""
    pass


def normalize_url(url: str) -> str:
    """Strip query parameters and fragments from a URL, returning the clean URL."""
    parsed = urlparse(url)
    # Reconstruct with scheme, netloc, path only — drop query and fragment
    clean = urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))
    return clean


def is_private_ip(hostname: str) -> bool:
    """Return True if hostname is an IP address in a private range, False otherwise.

    Domain names (non-IP hostnames) always return False.
    Private ranges checked: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 127.0.0.0/8.
    """
    try:
        addr = ipaddress.ip_address(hostname)
    except ValueError:
        # Not an IP address — domain names are not private IPs by this check
        return False
    return addr.is_private


def validate_url(url: str) -> tuple[bool, str]:
    """Validate a URL for use in a scan job.

    Returns (True, "") if the URL is valid, or (False, error_message) if not.

    Checks performed:
    - Scheme must be http or https
    - Hostname must be present and syntactically non-empty
    - Hostname must not be a private IP address
    """
    if not url or not url.strip():
        return False, "URL must not be empty."

    try:
        parsed = urlparse(url)
    except Exception:
        return False, "Malformed URL."

    # Scheme check
    if parsed.scheme not in ("http", "https"):
        return False, f"Invalid scheme '{parsed.scheme}'. Only http and https are allowed."

    # Hostname check
    hostname = parsed.hostname
    if not hostname:
        return False, "URL must contain a valid hostname."

    # Private IP check
    if is_private_ip(hostname):
        return False, (
            f"Submissions to private IP ranges are not allowed for security reasons "
            f"(hostname: {hostname})."
        )

    return True, ""


async def fetch_url(
    url: str,
    session: httpx.AsyncClient,
    request_counter: Optional[list[int]] = None,
) -> httpx.Response:
    """Fetch a URL using the provided async HTTP client.

    - Uses a 15-second timeout (FETCH_TIMEOUT).
    - Always sets the User-Agent header to PLATFORM_USER_AGENT.
    - If request_counter is provided, appends 1 to it so the caller can track
      the number of outbound requests (capping at MAX_REQUESTS_PER_SCAN is the
      caller's responsibility).
    - Raises ScanTimeoutError if the request times out.
    """
    if request_counter is not None:
        request_counter.append(1)

    try:
        response = await session.get(
            url,
            headers={"User-Agent": PLATFORM_USER_AGENT},
            timeout=httpx.Timeout(FETCH_TIMEOUT),
            follow_redirects=True,
        )
    except httpx.TimeoutException as exc:
        raise ScanTimeoutError(
            f"Request to {url!r} timed out after {FETCH_TIMEOUT}s."
        ) from exc

    return response
