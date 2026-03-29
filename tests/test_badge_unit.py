"""Unit tests for badge generation.

Covers:
  - generate_svg: color codes for each score band
  - generate_svg: SVG contains score value, label, platform name, scan date
  - build_embed_html: correct src and href attributes

Requirements: 5.2, 5.3, 5.7
"""

from api.badge.generator import generate_svg, build_embed_html

PLATFORM = "GRC Trust Score"
DATE = "2024-01-01"


# ---------------------------------------------------------------------------
# Color-coding tests
# ---------------------------------------------------------------------------

def test_svg_at_risk_color():
    """Score 25 (At Risk) → SVG contains red #dc2626."""
    svg = generate_svg(25, "At Risk", PLATFORM, DATE)
    assert "#dc2626" in svg


def test_svg_developing_color():
    """Score 55 (Developing) → SVG contains orange #ea580c."""
    svg = generate_svg(55, "Developing", PLATFORM, DATE)
    assert "#ea580c" in svg


def test_svg_trusted_color():
    """Score 75 (Trusted) → SVG contains green #16a34a."""
    svg = generate_svg(75, "Trusted", PLATFORM, DATE)
    assert "#16a34a" in svg


def test_svg_exemplary_color():
    """Score 95 (Exemplary) → SVG contains dark green #15803d."""
    svg = generate_svg(95, "Exemplary", PLATFORM, DATE)
    assert "#15803d" in svg


# ---------------------------------------------------------------------------
# SVG content tests
# ---------------------------------------------------------------------------

def test_svg_contains_score_label_platform_and_date():
    """SVG must contain score value, label, platform name, and scan date."""
    svg = generate_svg(25, "At Risk", PLATFORM, DATE)

    assert "25" in svg
    assert "At Risk" in svg
    assert PLATFORM in svg
    assert DATE in svg


# ---------------------------------------------------------------------------
# build_embed_html tests
# ---------------------------------------------------------------------------

def test_embed_html_src_and_href():
    """embed_html must contain correct src and href attributes."""
    public_url = "https://platform.example.com/badge/abc123.svg"
    badge_id = "abc123"

    html = build_embed_html(public_url, badge_id)

    assert f'src="{public_url}"' in html
    assert f'href="https://platform.example.com/verify/{badge_id}"' in html
