# SVG badge generation, stable URL assignment

import hashlib
import os

from api.models import Badge

# Color mapping per score band
_BAND_COLORS = {
    "At Risk": "#dc2626",       # red
    "Developing": "#ea580c",    # orange
    "Trusted": "#16a34a",       # green
    "Exemplary": "#15803d",     # dark green
}


def generate_badge_id(normalized_url: str) -> str:
    """Return the first 16 hex characters of the SHA-256 hash of the URL."""
    return hashlib.sha256(normalized_url.encode()).hexdigest()[:16]


def generate_svg(
    trust_score: int,
    score_label: str,
    platform_name: str,
    scan_date: str,
) -> str:
    """Generate a self-contained SVG badge string."""
    color = _BAND_COLORS.get(score_label, "#555")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="60">'
        f'<rect width="100" height="60" fill="#555"/>'
        f'<rect x="100" width="100" height="60" fill="{color}"/>'
        f'<text x="50" y="22" fill="white" font-size="11" text-anchor="middle" font-family="sans-serif">{platform_name}</text>'
        f'<text x="150" y="22" fill="white" font-size="18" font-weight="bold" text-anchor="middle" font-family="sans-serif">{trust_score}</text>'
        f'<text x="150" y="40" fill="white" font-size="11" text-anchor="middle" font-family="sans-serif">{score_label}</text>'
        f'<text x="100" y="55" fill="#ccc" font-size="8" text-anchor="middle" font-family="sans-serif">{scan_date}</text>'
        f'</svg>'
    )


def build_embed_html(public_url: str, badge_id: str) -> str:
    """Return an <a><img></a> HTML snippet for embedding the badge."""
    return (
        f'<a href="https://platform.example.com/verify/{badge_id}">\n'
        f'  <img src="{public_url}" alt="GRC Trust Score Badge" width="200" />\n'
        f'</a>'
    )


def save_badge(badge: Badge, badges_dir: str = "badges") -> str:
    """Write the badge SVG to disk and return the file path."""
    os.makedirs(badges_dir, exist_ok=True)
    file_path = os.path.join(badges_dir, f"{badge.badge_id}.svg")
    svg_content = generate_svg(
        badge.trust_score,
        badge.score_label,
        "GRC Trust Score",
        badge.scan_date,
    )
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(svg_content)
    return file_path
