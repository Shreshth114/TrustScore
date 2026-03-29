# Security header evaluation


def check_security_headers(headers: dict) -> dict[str, bool]:
    """Check for the presence of key HTTP security headers.

    Header matching is case-insensitive.

    Returns a dict with the following boolean flags:
      - has_csp: Content-Security-Policy present
      - has_hsts: Strict-Transport-Security present
      - has_x_frame_options: X-Frame-Options present
      - has_x_content_type_options: X-Content-Type-Options present
      - has_referrer_policy: Referrer-Policy present
    """
    # Normalise all header names to lowercase for case-insensitive comparison
    normalised = {k.lower(): v for k, v in headers.items()}

    return {
        "has_csp": "content-security-policy" in normalised,
        "has_hsts": "strict-transport-security" in normalised,
        "has_x_frame_options": "x-frame-options" in normalised,
        "has_x_content_type_options": "x-content-type-options" in normalised,
        "has_referrer_policy": "referrer-policy" in normalised,
    }
