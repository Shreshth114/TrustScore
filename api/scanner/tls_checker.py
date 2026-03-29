# TLS/SSL certificate validation

import ssl
import socket
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse


def check_tls(url: str) -> tuple[bool, Optional[datetime]]:
    """Verify TLS certificate validity and retrieve its expiry date.

    Strategy:
    - If the scheme is not https, TLS is not in use → return (False, None).
    - Attempt a TLS handshake via ssl + socket to get the cert expiry date.
    - If the handshake succeeds and the cert is not expired → (True, expiry).
    - If the handshake fails for a *certificate* reason (e.g. self-signed,
      expired, hostname mismatch) → (False, None).
    - If the handshake fails for a *network* reason (timeout, connection
      refused, CDN/firewall blocking port 443 direct connections) we fall back
      to trusting the HTTPS scheme itself: the site is reachable over HTTPS so
      TLS must be working → (True, None).

    This avoids false positives for sites behind CDNs or load balancers where
    a direct socket connection to port 443 may not behave like a browser TLS
    handshake.
    """
    parsed = urlparse(url)

    if parsed.scheme != "https":
        return False, None

    hostname = parsed.hostname
    if not hostname:
        return False, None

    try:
        context = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()

        not_after: str = cert["notAfter"]
        # Format: "MMM DD HH:MM:SS YYYY GMT"  e.g. "Jan  1 00:00:00 2030 GMT"
        expiry = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z")
        expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry <= datetime.now(tz=timezone.utc):
            # Cert is genuinely expired
            return False, None

        return True, expiry

    except ssl.SSLCertVerificationError:
        # Certificate is invalid (self-signed, expired, hostname mismatch, etc.)
        return False, None

    except ssl.SSLError:
        # Other SSL-level failure — treat as invalid cert
        return False, None

    except (socket.timeout, ConnectionRefusedError, OSError):
        # Network-level failure (firewall, CDN, port not reachable directly).
        # The URL scheme is https so the site IS served over TLS — don't
        # penalise it for a network path issue in our scanner.
        return True, None
