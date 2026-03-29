"""Integration test: full scan pipeline with mocked target site.

Covers the end-to-end flow:
  Submit URL → poll status → fetch report → generate badge → verify badge

Mocks:
  - api.scanner.runner.httpx.AsyncClient  — simulates target site HTTP responses
  - api.scanner.runner.check_tls          — simulates TLS check
  - api.ai.explainer.openai.OpenAI        — simulates AI explanation

Requirements: 2.1–2.10, 3.1–3.8, 5.1–5.7, 9.1–9.3
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from api.main import app


# ---------------------------------------------------------------------------
# Mock factories
# ---------------------------------------------------------------------------

def make_mock_client():
    """Build a mock httpx.AsyncClient context manager simulating a well-configured target site."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.headers = {
        "content-security-policy": "default-src 'self'",
        "strict-transport-security": "max-age=31536000",
        "x-frame-options": "DENY",
        "x-content-type-options": "nosniff",
        "referrer-policy": "no-referrer",
    }
    mock_response.text = """
    <html>
    <body>
        <a href="/privacy">Privacy Policy</a>
        <p>We use cookies</p>
        <a href="/terms">Terms of Service</a>
    </body>
    </html>
    """
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)
    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_client)
    mock_cm.__aexit__ = AsyncMock(return_value=False)
    return mock_cm


def make_mock_openai():
    """Build a mock OpenAI client that returns a plain-language explanation."""
    mock_message = MagicMock()
    mock_message.content = "Plain language explanation."
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response
    return mock_client


# ---------------------------------------------------------------------------
# Fixture: reset all module-level state before each test
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_state():
    from api.routers import scans as scans_module
    from api.routers import badges as badges_module

    scans_module._scan_jobs.clear()
    scans_module._reports.clear()
    scans_module._session_counts.clear()
    scans_module._url_cache._store.clear()
    badges_module._badges.clear()
    yield
    scans_module._scan_jobs.clear()
    scans_module._reports.clear()
    scans_module._session_counts.clear()
    scans_module._url_cache._store.clear()
    badges_module._badges.clear()


# ---------------------------------------------------------------------------
# Integration test
# ---------------------------------------------------------------------------

def test_full_scan_pipeline():
    """End-to-end integration test: submit URL → status → report → badge → verify.

    Requirements: 2.1–2.10, 3.1–3.8, 5.1–5.7, 9.1–9.3
    """
    mock_cm = make_mock_client()
    mock_openai_instance = make_mock_openai()

    with patch("api.scanner.runner.httpx.AsyncClient", return_value=mock_cm), \
         patch("api.scanner.runner.check_tls", return_value=(True, None)), \
         patch("api.ai.explainer.openai.OpenAI", return_value=mock_openai_instance):

        client = TestClient(app, raise_server_exceptions=False)

        # ----------------------------------------------------------------
        # Step 1: POST /scans — submit a valid URL
        # ----------------------------------------------------------------
        resp = client.post("/scans", json={"url": "https://example.com"})
        assert resp.status_code == 202, f"Expected 202, got {resp.status_code}: {resp.text}"

        body = resp.json()
        assert "scan_id" in body, "Response must contain scan_id"
        scan_id = body["scan_id"]
        assert scan_id, "scan_id must be non-empty"

        # ----------------------------------------------------------------
        # Step 2: GET /scans/{scan_id}/status — verify Completed
        # (TestClient runs background tasks synchronously, so scan is done)
        # ----------------------------------------------------------------
        resp = client.get(f"/scans/{scan_id}/status")
        assert resp.status_code == 200, f"Status endpoint returned {resp.status_code}"

        status_body = resp.json()
        assert status_body["status"] == "Completed", (
            f"Expected Completed, got {status_body['status']}"
        )
        assert status_body["scan_id"] == scan_id

        # ----------------------------------------------------------------
        # Step 3: GET /scans/{scan_id}/report — verify all required fields
        # ----------------------------------------------------------------
        resp = client.get(f"/scans/{scan_id}/report")
        assert resp.status_code == 200, f"Report endpoint returned {resp.status_code}: {resp.text}"

        report = resp.json()

        # Core identity fields
        assert report["scan_id"] == scan_id
        assert report["url"] == "https://example.com"
        assert report["platform_version"], "platform_version must be non-empty"
        assert report["scanned_at"], "scanned_at must be non-empty"

        # Score fields — all present and in valid ranges (Requirements 3.1, 3.2)
        assert "trust_score" in report
        assert "governance_score" in report
        assert "risk_score" in report
        assert "compliance_score" in report
        assert 0 <= report["trust_score"] <= 100, "trust_score must be in [0, 100]"
        assert 0 <= report["governance_score"] <= 100
        assert 0 <= report["risk_score"] <= 100
        assert 0 <= report["compliance_score"] <= 100

        # Score label (Requirement 4.6)
        assert report["score_label"] in ("At Risk", "Developing", "Trusted", "Exemplary"), (
            f"Unexpected score_label: {report['score_label']}"
        )

        # Findings list (Requirement 3.3, 3.7)
        assert "findings" in report
        assert isinstance(report["findings"], list)

        # With all security headers + compliance signals present, score should be high
        # (TLS valid, all headers, privacy policy, cookie consent, ToS)
        assert report["trust_score"] >= 70, (
            f"Expected high trust score with all signals present, got {report['trust_score']}"
        )

        # Verify findings have all required fields (Requirement 3.3)
        severity_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        prev_severity_rank = -1
        for finding in report["findings"]:
            assert finding.get("finding_id"), "finding_id must be non-empty"
            assert finding.get("title"), "title must be non-empty"
            assert finding.get("description"), "description must be non-empty"
            assert finding.get("severity") in ("Critical", "High", "Medium", "Low")
            assert finding.get("signal"), "signal must be non-empty"
            assert finding.get("remediation"), "remediation must be non-empty"
            assert finding.get("explanation"), "explanation must be non-empty"

            # Verify sort order: Critical → High → Medium → Low (Requirement 4.4)
            rank = severity_order[finding["severity"]]
            assert rank >= prev_severity_rank, (
                f"Findings out of order: {finding['severity']} after rank {prev_severity_rank}"
            )
            prev_severity_rank = rank

        # ----------------------------------------------------------------
        # Step 4: POST /scans/{scan_id}/badge — verify badge fields
        # ----------------------------------------------------------------
        resp = client.post(f"/scans/{scan_id}/badge")
        assert resp.status_code == 200, f"Badge endpoint returned {resp.status_code}: {resp.text}"

        badge = resp.json()

        # Required badge fields (Requirements 5.1–5.7)
        assert badge.get("badge_id"), "badge_id must be non-empty"
        assert badge.get("public_url"), "public_url must be non-empty"
        assert badge.get("embed_html"), "embed_html must be non-empty"
        assert badge.get("scan_date"), "scan_date must be non-empty"
        assert badge.get("score_label") in ("At Risk", "Developing", "Trusted", "Exemplary")
        assert 0 <= badge["trust_score"] <= 100

        # embed_html must contain an <img> tag (Requirement 5.3)
        assert "<img" in badge["embed_html"], "embed_html must contain an <img> tag"
        assert badge["public_url"] in badge["embed_html"], (
            "embed_html must reference the public_url"
        )

        badge_id = badge["badge_id"]

        # ----------------------------------------------------------------
        # Step 5: GET /verify/{badge_id} — verify all required fields
        # ----------------------------------------------------------------
        resp = client.get(f"/verify/{badge_id}")
        assert resp.status_code == 200, f"Verify endpoint returned {resp.status_code}: {resp.text}"

        verify = resp.json()

        # Required verification fields (Requirements 9.1–9.3)
        assert verify.get("url") == "https://example.com", (
            f"Verification URL mismatch: {verify.get('url')}"
        )
        assert 0 <= verify["trust_score"] <= 100
        assert verify.get("score_label") in ("At Risk", "Developing", "Trusted", "Exemplary")
        assert verify.get("scan_date"), "scan_date must be non-empty"
        assert verify.get("findings_summary"), "findings_summary must be non-empty"
        assert verify.get("scan_id") == scan_id, (
            f"scan_id mismatch in verification: {verify.get('scan_id')}"
        )

        # Verify badge reflects the most recent scan (Requirement 9.3)
        assert verify["trust_score"] == badge["trust_score"], (
            "Verification trust_score must match badge trust_score"
        )
        assert verify["score_label"] == badge["score_label"], (
            "Verification score_label must match badge score_label"
        )
