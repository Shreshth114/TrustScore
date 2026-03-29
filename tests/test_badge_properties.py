"""Property-based tests for badge generation.

Properties tested:
  - Property 14: Badge Content Contains Score, Label, Platform Name, and Scan Date
  - Property 15: Badge Embed HTML Contains an img Tag with the Badge URL
  - Property 16: Badge ID Is Deterministic for a Given Normalized URL
  - Property 17: Rescan Updates Badge Content but Preserves Badge ID

Feature: startup-grc-trust-score

Requirements: 5.2, 5.3, 5.4, 5.6, 5.7
"""

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from api.badge.generator import generate_badge_id, generate_svg, build_embed_html

# ---------------------------------------------------------------------------
# Shared strategies
# ---------------------------------------------------------------------------

score_label_strategy = st.sampled_from(["At Risk", "Developing", "Trusted", "Exemplary"])

printable_text = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters=" .-_/"),
    min_size=1,
    max_size=40,
)

url_strategy = st.from_regex(r"https://[a-z]{3,10}\.[a-z]{2,4}(/[a-z]{0,10})?", fullmatch=True)

badge_id_strategy = st.text(
    alphabet="abcdef0123456789",
    min_size=16,
    max_size=16,
)


# ---------------------------------------------------------------------------
# Property 14: Badge Content Contains Score, Label, Platform Name, and Scan Date
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    trust_score=st.integers(min_value=0, max_value=100),
    score_label=score_label_strategy,
    platform_name=printable_text,
    scan_date=st.dates().map(str),
)
def test_badge_svg_contains_score_label_platform_and_date(
    trust_score, score_label, platform_name, scan_date
):
    # Feature: startup-grc-trust-score, Property 14: Badge Content Contains Score, Label, Platform Name, and Scan Date
    # Validates: Requirements 5.2, 5.7

    svg = generate_svg(trust_score, score_label, platform_name, scan_date)

    assert str(trust_score) in svg, f"SVG missing trust_score {trust_score}"
    assert score_label in svg, f"SVG missing score_label {score_label!r}"
    assert platform_name in svg, f"SVG missing platform_name {platform_name!r}"
    assert scan_date in svg, f"SVG missing scan_date {scan_date!r}"


# ---------------------------------------------------------------------------
# Property 15: Badge Embed HTML Contains an img Tag with the Badge URL
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    public_url=url_strategy,
    badge_id=badge_id_strategy,
)
def test_embed_html_contains_img_and_public_url(public_url, badge_id):
    # Feature: startup-grc-trust-score, Property 15: Badge Embed HTML Contains an img Tag with the Badge URL
    # Validates: Requirements 5.3

    html = build_embed_html(public_url, badge_id)

    assert "<img" in html, "embed_html must contain an <img tag"
    assert public_url in html, f"embed_html must contain the public_url {public_url!r}"


# ---------------------------------------------------------------------------
# Property 16: Badge ID Is Deterministic for a Given Normalized URL
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(url=url_strategy)
def test_badge_id_is_deterministic(url):
    # Feature: startup-grc-trust-score, Property 16: Badge ID Is Deterministic for a Given Normalized URL
    # Validates: Requirements 5.4

    id1 = generate_badge_id(url)
    id2 = generate_badge_id(url)

    assert id1 == id2, f"badge_id must be deterministic for url={url!r}"


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(url_a=url_strategy, url_b=url_strategy)
def test_different_urls_produce_different_badge_ids(url_a, url_b):
    # Feature: startup-grc-trust-score, Property 16: Badge ID Is Deterministic for a Given Normalized URL
    # Validates: Requirements 5.4

    # Only assert collision resistance when URLs are actually different
    if url_a != url_b:
        id_a = generate_badge_id(url_a)
        id_b = generate_badge_id(url_b)
        assert id_a != id_b, (
            f"Different URLs produced the same badge_id: {url_a!r} and {url_b!r} → {id_a!r}"
        )


# ---------------------------------------------------------------------------
# Property 17: Rescan Updates Badge Content but Preserves Badge ID
# ---------------------------------------------------------------------------

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    url=url_strategy,
    score_1=st.integers(min_value=0, max_value=100),
    score_2=st.integers(min_value=0, max_value=100),
    label_1=score_label_strategy,
    label_2=score_label_strategy,
    date_1=st.dates().map(str),
    date_2=st.dates().map(str),
)
def test_rescan_preserves_badge_id_but_updates_content(
    url, score_1, score_2, label_1, label_2, date_1, date_2
):
    # Feature: startup-grc-trust-score, Property 17: Rescan Updates Badge Content but Preserves Badge ID
    # Validates: Requirements 5.6

    badge_id_before = generate_badge_id(url)
    badge_id_after = generate_badge_id(url)

    # Badge ID must be stable across rescans for the same URL
    assert badge_id_before == badge_id_after, (
        f"badge_id changed across rescans for url={url!r}"
    )

    # When scores or dates differ, SVG content must differ
    if score_1 != score_2 or date_1 != date_2:
        svg_before = generate_svg(score_1, label_1, "GRC Trust Score", date_1)
        svg_after = generate_svg(score_2, label_2, "GRC Trust Score", date_2)
        assert svg_before != svg_after, (
            "SVG content must differ when trust_score or scan_date changes"
        )
