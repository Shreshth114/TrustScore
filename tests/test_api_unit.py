"""Unit tests for API routers (scans and badges).

Covers:
  - 400 on private IP submission
  - 202 on valid URL with scan_id in response
  - 429 when session scan count >= 10
  - Cache hit returns existing report reference without new scan
  - 409 when report requested before scan completes

Requirements: 1.2, 1.6, 3.8, 10.4, 11.2
"""

import uuid
from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.models import Report, ScanJob, ScanStatus
from api.routers.scans import router as scans_router
from api.routers.badges import router as badges_router

# ---------------------------------------------------------------------------
# Test app
# ---------------------------------------------------------------------------

test_app = FastAPI()
test_app.include_router(scans_router)
test_app.include_router(badges_router)


# ---------------------------------------------------------------------------
# Autouse fixture: reset all module-level state before each test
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
# Helpers
# ---------------------------------------------------------------------------

def _make_client() -> TestClient:
    return TestClient(test_app, raise_server_exceptions=False)


def _make_report(scan_id: str, url: str = "https://example.com") -> Report:
    return Report(
        report_id=uuid.uuid4().hex,
        scan_id=scan_id,
        url=url,
        scanned_at=datetime.utcnow(),
        platform_version="1.0.0",
        trust_score=75,
        governance_score=80.0,
        risk_score=70.0,
        compliance_score=75.0,
        score_label="Trusted",
        findings=[],
    )


# ---------------------------------------------------------------------------
# Test 1: 400 on private IP submission
# ---------------------------------------------------------------------------

class TestPrivateIpRejection:
    """POST /scans with a private IP URL must return 400."""

    def test_class_c_private_ip_returns_400(self):
        """192.168.x.x is a private IP — must be rejected with 400."""
        client = _make_client()
        resp = client.post("/scans", json={"url": "http://192.168.1.1"})
        assert resp.status_code == 400

    def test_class_a_private_ip_returns_400(self):
        """10.x.x.x is a private IP — must be rejected with 400."""
        client = _make_client()
        resp = client.post("/scans", json={"url": "http://10.0.0.1"})
        assert resp.status_code == 400

    def test_loopback_returns_400(self):
        """127.0.0.1 is loopback — must be rejected with 400."""
        client = _make_client()
        resp = client.post("/scans", json={"url": "http://127.0.0.1"})
        assert resp.status_code == 400

    def test_error_message_is_descriptive(self):
        """400 response must include a descriptive error detail."""
        client = _make_client()
        resp = client.post("/scans", json={"url": "http://192.168.1.1"})
        assert resp.status_code == 400
        body = resp.json()
        assert "detail" in body
        assert body["detail"]  # non-empty message


# ---------------------------------------------------------------------------
# Test 2: 202 on valid URL
# ---------------------------------------------------------------------------

class TestValidUrlAccepted:
    """POST /scans with a valid public URL must return 202 with scan_id."""

    def test_valid_https_url_returns_202(self):
        """https://example.com should be accepted and return 202."""
        client = _make_client()
        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
            resp = client.post("/scans", json={"url": "https://example.com"})
        assert resp.status_code == 202

    def test_response_contains_scan_id(self):
        """202 response must include a non-empty scan_id."""
        client = _make_client()
        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
            resp = client.post("/scans", json={"url": "https://example.com"})
        assert resp.status_code == 202
        body = resp.json()
        assert "scan_id" in body
        assert body["scan_id"]  # non-empty

    def test_scan_id_is_uuid_format(self):
        """scan_id in the 202 response must be a valid UUID."""
        client = _make_client()
        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
            resp = client.post("/scans", json={"url": "https://example.com"})
        body = resp.json()
        # Should not raise
        parsed = uuid.UUID(body["scan_id"])
        assert parsed.version == 4


# ---------------------------------------------------------------------------
# Test 3: 429 when session scan count >= 10
# ---------------------------------------------------------------------------

class TestRateLimiting:
    """POST /scans must return 429 after 10 scans in the same session."""

    def test_11th_scan_returns_429(self):
        """The 11th scan with the same session token must return 429."""
        client = _make_client()
        token = str(uuid.uuid4())

        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
            for i in range(10):
                resp = client.post(
                    "/scans",
                    json={"url": f"https://site{i}.com"},
                    headers={"X-Session-Token": token},
                )
                assert resp.status_code == 202, f"Scan {i + 1} should succeed"

            resp = client.post(
                "/scans",
                json={"url": "https://extra.com"},
                headers={"X-Session-Token": token},
            )
        assert resp.status_code == 429

    def test_429_response_has_detail(self):
        """429 response must include a descriptive detail message."""
        client = _make_client()
        token = str(uuid.uuid4())

        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
            for i in range(10):
                client.post(
                    "/scans",
                    json={"url": f"https://site{i}.com"},
                    headers={"X-Session-Token": token},
                )
            resp = client.post(
                "/scans",
                json={"url": "https://extra.com"},
                headers={"X-Session-Token": token},
            )

        body = resp.json()
        assert "detail" in body
        assert body["detail"]

    def test_different_tokens_have_independent_limits(self):
        """Two different session tokens must have independent rate limits."""
        client = _make_client()
        token_a = str(uuid.uuid4())
        token_b = str(uuid.uuid4())

        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)):
            # Exhaust token_a
            for i in range(10):
                client.post(
                    "/scans",
                    json={"url": f"https://site{i}.com"},
                    headers={"X-Session-Token": token_a},
                )

            # token_b should still work
            resp = client.post(
                "/scans",
                json={"url": "https://other.com"},
                headers={"X-Session-Token": token_b},
            )
        assert resp.status_code == 202


# ---------------------------------------------------------------------------
# Test 4: Cache hit returns existing report reference
# ---------------------------------------------------------------------------

class TestCacheHit:
    """POST /scans for a URL already in the 24h cache must return the cached scan_id."""

    def test_cache_hit_returns_existing_scan_id(self):
        """When the URL is cached, POST /scans returns the existing scan_id without a new scan."""
        from api.routers import scans as scans_module

        existing_scan_id = str(uuid.uuid4())
        report = _make_report(existing_scan_id, url="https://example.com")
        report_id = report.report_id

        # Pre-populate cache and reports
        scans_module._url_cache.set("https://example.com", report_id)
        scans_module._reports[report_id] = report

        # Also register the job so the router can find it
        job = ScanJob(
            scan_id=existing_scan_id,
            url="https://example.com",
            status=ScanStatus.COMPLETED,
            created_at=datetime.utcnow(),
            report_id=report_id,
        )
        scans_module._scan_jobs[existing_scan_id] = job

        client = _make_client()
        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)) as mock_bg:
            resp = client.post("/scans", json={"url": "https://example.com"})

            # Background task must NOT have been called for a cache hit
            mock_bg.assert_not_called()

        assert resp.status_code == 202
        body = resp.json()
        assert body["scan_id"] == existing_scan_id

    def test_cache_hit_does_not_spawn_new_scan(self):
        """Cache hit must not increment the scan count or spawn a background task."""
        from api.routers import scans as scans_module

        existing_scan_id = str(uuid.uuid4())
        report = _make_report(existing_scan_id, url="https://cached.com")
        report_id = report.report_id

        scans_module._url_cache.set("https://cached.com", report_id)
        scans_module._reports[report_id] = report

        job = ScanJob(
            scan_id=existing_scan_id,
            url="https://cached.com",
            status=ScanStatus.COMPLETED,
            created_at=datetime.utcnow(),
            report_id=report_id,
        )
        scans_module._scan_jobs[existing_scan_id] = job

        client = _make_client()
        with patch("api.routers.scans._run_scan_background", new=AsyncMock(return_value=None)) as mock_bg:
            resp = client.post("/scans", json={"url": "https://cached.com"})
            mock_bg.assert_not_called()

        assert resp.status_code == 202


# ---------------------------------------------------------------------------
# Test 5: 409 when report requested before scan completes
# ---------------------------------------------------------------------------

class TestReportNotReady:
    """GET /scans/{id}/report must return 409 when the scan is not yet complete."""

    def test_queued_scan_returns_409(self):
        """A scan in Queued status must return 409 when report is requested."""
        from api.routers import scans as scans_module

        scan_id = str(uuid.uuid4())
        job = ScanJob(
            scan_id=scan_id,
            url="https://example.com",
            status=ScanStatus.QUEUED,
            created_at=datetime.utcnow(),
        )
        scans_module._scan_jobs[scan_id] = job

        client = _make_client()
        resp = client.get(f"/scans/{scan_id}/report")
        assert resp.status_code == 409

    def test_scanning_status_returns_409(self):
        """A scan in Scanning status must return 409 when report is requested."""
        from api.routers import scans as scans_module

        scan_id = str(uuid.uuid4())
        job = ScanJob(
            scan_id=scan_id,
            url="https://example.com",
            status=ScanStatus.SCANNING,
            created_at=datetime.utcnow(),
        )
        scans_module._scan_jobs[scan_id] = job

        client = _make_client()
        resp = client.get(f"/scans/{scan_id}/report")
        assert resp.status_code == 409

    def test_analyzing_status_returns_409(self):
        """A scan in Analyzing status must return 409 when report is requested."""
        from api.routers import scans as scans_module

        scan_id = str(uuid.uuid4())
        job = ScanJob(
            scan_id=scan_id,
            url="https://example.com",
            status=ScanStatus.ANALYZING,
            created_at=datetime.utcnow(),
        )
        scans_module._scan_jobs[scan_id] = job

        client = _make_client()
        resp = client.get(f"/scans/{scan_id}/report")
        assert resp.status_code == 409

    def test_unknown_scan_id_returns_404(self):
        """A non-existent scan_id must return 404."""
        client = _make_client()
        resp = client.get(f"/scans/{uuid.uuid4()}/report")
        assert resp.status_code == 404

    def test_completed_scan_returns_200(self):
        """A completed scan must return 200 with the full report."""
        from api.routers import scans as scans_module

        scan_id = str(uuid.uuid4())
        report = _make_report(scan_id)
        report_id = report.report_id

        job = ScanJob(
            scan_id=scan_id,
            url="https://example.com",
            status=ScanStatus.COMPLETED,
            created_at=datetime.utcnow(),
            report_id=report_id,
        )
        scans_module._scan_jobs[scan_id] = job
        scans_module._reports[report_id] = report

        client = _make_client()
        resp = client.get(f"/scans/{scan_id}/report")
        assert resp.status_code == 200
        body = resp.json()
        assert body["scan_id"] == scan_id
        assert body["trust_score"] == 75
