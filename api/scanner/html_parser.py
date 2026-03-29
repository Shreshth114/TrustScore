# Privacy policy / cookie consent / ToS link detection

from bs4 import BeautifulSoup


def parse_compliance_signals(html: str) -> dict[str, bool]:
    """Detect compliance-related signals in an HTML document.

    Uses BeautifulSoup4 to parse the HTML and searches for:
      - Privacy policy link: any <a> tag or visible text containing "privacy"
      - Cookie consent notice: any element or visible text containing "cookie"
      - Terms of service link: any <a> tag or visible text containing "terms" or "tos"

    All matching is case-insensitive.

    Returns a dict with keys:
      - has_privacy_policy_link
      - has_cookie_consent
      - has_tos_link
    """
    soup = BeautifulSoup(html, "html.parser")

    # Collect all text content and all link href/text pairs for targeted checks
    full_text = soup.get_text(separator=" ").lower()

    # Helper: check if any <a> tag's text or href contains a keyword
    def _link_contains(keyword: str) -> bool:
        for tag in soup.find_all("a"):
            href = (tag.get("href") or "").lower()
            text = tag.get_text(separator=" ").lower()
            if keyword in href or keyword in text:
                return True
        return False

    # Privacy policy: look in links first, then fall back to any text on the page
    has_privacy = _link_contains("privacy") or "privacy" in full_text

    # Cookie consent: any element/text mentioning "cookie"
    has_cookie = "cookie" in full_text

    # ToS: links or text containing "terms" or "tos"
    has_tos = (
        _link_contains("terms")
        or _link_contains("tos")
        or "terms" in full_text
        or " tos " in full_text
    )

    return {
        "has_privacy_policy_link": has_privacy,
        "has_cookie_consent": has_cookie,
        "has_tos_link": has_tos,
    }
