# Orchestrates the full scan pipeline into a RawScanData result

import time
from datetime import datetime
from typing import Optional

import httpx

from api.models import RawScanData
from api.scanner.fetcher import (
    PLATFORM_USER_AGENT,
    MAX_REQUESTS_PER_SCAN,
    ScanTimeoutError,
    fetch_url,
)
from api.scanner.header_checker import check_security_headers
from api.scanner.tls_checker import check_tls
from api.scanner.html_parser import parse_compliance_signals
from api.scanner.wellknown_checker import check_wellknown


async def run_scan(url: str) -> RawScanData:
    """Run a full passive scan of the given URL and return a populated RawScanData.

    Steps:
      1. Check TLS validity and expiry.
      2. Fetch the root URL to capture HTTP status, response headers, and body.
      3. Evaluate security headers from the response.
      4. Parse compliance signals from the response body.
      5. Check for robots.txt and security.txt (subject to request budget).

    The total number of outbound requests is capped at MAX_REQUESTS_PER_SCAN (20).
    ScanTimeoutError is re-raised to the caller; all other exceptions are caught
    and result in safe default values for the affected fields.
    """
    start_time = time.time()

    # Shared request counter — each fetch_url call appends 1 to this list
    request_counter: list[int] = []

    # Safe defaults for all fields
    http_status: Optional[int] = None
    response_headers: dict[str, str] = {}
    tls_valid: bool = False
    tls_expiry: Optional[datetime] = None
    has_hsts: bool = False
    has_csp: bool = False
    has_x_frame_options: bool = False
    has_x_content_type_options: bool = False
    has_referrer_policy: bool = False
    has_privacy_policy_link: bool = False
    has_cookie_consent: bool = False
    has_tos_link: bool = False
    has_robots_txt: bool = False
    has_security_txt: bool = False

    try:
        # Step 1: TLS check (uses stdlib ssl — does not consume request budget)
        tls_valid, tls_expiry = check_tls(url)

        async with httpx.AsyncClient(
            headers={"User-Agent": PLATFORM_USER_AGENT},
            follow_redirects=True,
        ) as client:
            # Step 2: Fetch root URL
            if len(request_counter) < MAX_REQUESTS_PER_SCAN:
                try:
                    response = await fetch_url(url, client, request_counter)
                    http_status = response.status_code
                    response_headers = dict(response.headers)

                    # If the URL is HTTPS and the fetch succeeded, TLS is
                    # definitely working — override any false-negative from
                    # the socket-level check (e.g. CDN blocking direct port 443).
                    from urllib.parse import urlparse as _urlparse
                    if _urlparse(url).scheme == "https" and not tls_valid:
                        tls_valid = True

                    # Step 3: Security headers
                    header_flags = check_security_headers(response_headers)
                    has_hsts = header_flags["has_hsts"]
                    has_csp = header_flags["has_csp"]
                    has_x_frame_options = header_flags["has_x_frame_options"]
                    has_x_content_type_options = header_flags["has_x_content_type_options"]
                    has_referrer_policy = header_flags["has_referrer_policy"]

                    # Step 4: Compliance signals from HTML body
                    compliance_flags = parse_compliance_signals(response.text)
                    has_privacy_policy_link = compliance_flags["has_privacy_policy_link"]
                    has_cookie_consent = compliance_flags["has_cookie_consent"]
                    has_tos_link = compliance_flags["has_tos_link"]

                except ScanTimeoutError:
                    raise
                except Exception:
                    # Connection error, DNS failure, etc. — keep safe defaults
                    pass

            # Step 5: Well-known files (robots.txt + security.txt)
            if len(request_counter) < MAX_REQUESTS_PER_SCAN:
                try:
                    wellknown_flags = await check_wellknown(url, client, request_counter)
                    has_robots_txt = wellknown_flags["has_robots_txt"]
                    has_security_txt = wellknown_flags["has_security_txt"]
                except ScanTimeoutError:
                    raise
                except Exception:
                    pass

    except ScanTimeoutError:
        raise
    except Exception:
        # Unexpected top-level error — all fields remain at safe defaults
        pass

    elapsed_ms = int((time.time() - start_time) * 1000)

    return RawScanData(
        url=url,
        http_status=http_status,
        response_headers=response_headers,
        tls_valid=tls_valid,
        tls_expiry=tls_expiry,
        has_hsts=has_hsts,
        has_csp=has_csp,
        has_x_frame_options=has_x_frame_options,
        has_x_content_type_options=has_x_content_type_options,
        has_referrer_policy=has_referrer_policy,
        has_privacy_policy_link=has_privacy_policy_link,
        has_cookie_consent=has_cookie_consent,
        has_tos_link=has_tos_link,
        has_robots_txt=has_robots_txt,
        has_security_txt=has_security_txt,
        request_count=len(request_counter),
        scan_duration_ms=elapsed_ms,
    )
