# robots.txt and security.txt presence checks

from urllib.parse import urljoin
from typing import Optional

import httpx

from api.scanner.fetcher import fetch_url


async def check_wellknown(
    base_url: str,
    client: httpx.AsyncClient,
    request_counter: Optional[list] = None,
) -> dict[str, bool]:
    """Check for the presence of robots.txt and security.txt on the target site.

    Fetches:
      - {base_url}/robots.txt
      - {base_url}/.well-known/security.txt

    Uses fetch_url from fetcher.py, passing request_counter so outbound requests
    are tracked against the per-scan budget.

    Returns a dict with keys:
      - has_robots_txt: True if /robots.txt returns HTTP 200
      - has_security_txt: True if /.well-known/security.txt returns HTTP 200

    Any exception (timeout, connection error, etc.) is caught and treated as
    the file being absent (False).
    """
    # Ensure base_url ends without a trailing slash for clean joining
    base = base_url.rstrip("/")

    robots_url = base + "/robots.txt"
    security_txt_url = base + "/.well-known/security.txt"

    has_robots_txt = False
    has_security_txt = False

    try:
        response = await fetch_url(robots_url, client, request_counter)
        has_robots_txt = response.status_code == 200
    except Exception:
        has_robots_txt = False

    try:
        response = await fetch_url(security_txt_url, client, request_counter)
        has_security_txt = response.status_code == 200
    except Exception:
        has_security_txt = False

    return {
        "has_robots_txt": has_robots_txt,
        "has_security_txt": has_security_txt,
    }
