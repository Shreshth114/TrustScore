# Implementation Plan: Startup GRC Trust Score Platform

## Overview

Incremental implementation of the full-stack GRC Trust Score Platform: Python/FastAPI backend with async scanner, weighted scoring engine, AI explanation engine, SVG badge generation, and a React/Vite/TypeScript frontend with Tailwind CSS. Each task builds on the previous, ending with full integration.

## Tasks

- [x] 1. Project scaffolding and shared types
  - [x] 1.1 Initialize backend project structure
    - Create `api/` directory tree matching the design module layout
    - Set up `pyproject.toml` or `requirements.txt` with: fastapi, uvicorn, httpx, openai, hypothesis, pytest, pytest-asyncio
    - Create `api/models.py` with all dataclasses and enums: `ScanStatus`, `Severity`, `ScanJob`, `RawScanData`, `Finding`, `Report`, `Badge`
    - _Requirements: 3.1, 3.3, 5.1_

  - [x] 1.2 Initialize frontend project structure
    - Scaffold React + Vite + TypeScript project with Tailwind CSS
    - Install dependencies: react-router-dom, fast-check (for PBT)
    - Create `src/types.ts` with TypeScript interfaces: `ScanHistoryEntry`, `SessionState`, `FindingDTO`, `ReportDTO`, `BadgeDTO`
    - _Requirements: 6.1, 7.1_

- [x] 2. Backend: URL validation, normalization, and private IP check
  - [x] 2.1 Implement `fetcher.py` — URL normalization and validation
    - Write `normalize_url(url: str) -> str` that strips query params and fragments
    - Write `validate_url(url: str) -> tuple[bool, str]` that checks scheme (http/https), hostname syntax, and rejects private IP ranges (10.x, 172.16–31.x, 192.168.x, 127.x)
    - Write `is_private_ip(hostname: str) -> bool` using `ipaddress` stdlib
    - _Requirements: 1.2, 1.3, 1.5, 1.6, 2.10, 7.3_

  - [x] 2.2 Write property tests for URL validation and normalization
    - **Property 1: URL Validation Accepts Valid and Rejects Invalid URLs**
    - **Validates: Requirements 1.2, 1.3**
    - **Property 2: Private IP URLs Are Always Rejected**
    - **Validates: Requirements 1.6**
    - **Property 3: URL Normalization Strips Query Parameters and Fragments**
    - **Validates: Requirements 2.10, 7.3**
    - Tag each test: `# Feature: startup-grc-trust-score, Property {N}: ...`
    - Use `@settings(max_examples=100)`

  - [x] 2.3 Write unit tests for URL validation
    - Test known-good URLs (http, https, with path, with trailing slash)
    - Test known-bad URLs (ftp://, no scheme, empty string, private IPs, non-resolvable hostname)
    - _Requirements: 1.2, 1.3, 1.6_

- [x] 3. Backend: Scanner modules
  - [x] 3.1 Implement `fetcher.py` — async HTTP fetcher
    - Write `fetch_url(url: str, session: httpx.AsyncClient) -> httpx.Response` with 15s timeout
    - Set `User-Agent` header to `GRCTrustScoreBot/1.0 (+https://platform.example.com)`
    - Track and cap outbound request count at 20 per scan job
    - Handle `httpx.TimeoutException` → raise `ScanTimeoutError`
    - _Requirements: 2.1, 2.6, 2.8, 2.9_

  - [x] 3.2 Implement `header_checker.py`
    - Write `check_security_headers(headers: dict) -> dict[str, bool]` returning presence flags for: CSP, HSTS, X-Frame-Options, X-Content-Type-Options, Referrer-Policy
    - _Requirements: 2.4_

  - [x] 3.3 Implement `tls_checker.py`
    - Write `check_tls(url: str) -> tuple[bool, Optional[datetime]]` using `ssl` stdlib to verify certificate validity and expiry
    - _Requirements: 2.2_

  - [x] 3.4 Implement `html_parser.py`
    - Write `parse_compliance_signals(html: str) -> dict[str, bool]` detecting: privacy policy link, cookie consent notice, ToS link using regex/BeautifulSoup
    - _Requirements: 2.3_

  - [x] 3.5 Implement `wellknown_checker.py`
    - Write `check_wellknown(base_url: str, client: httpx.AsyncClient) -> dict[str, bool]` fetching `/robots.txt` and `/.well-known/security.txt`
    - _Requirements: 2.5_

  - [x] 3.6 Assemble `scanner/runner.py` — orchestrate full scan into `RawScanData`
    - Compose all checker modules into `run_scan(url: str) -> RawScanData`
    - Enforce ≤20 request budget across all sub-checkers
    - Populate all `RawScanData` fields; handle 4xx/5xx status recording
    - _Requirements: 2.1–2.10_

  - [x] 3.7 Write property tests for scanner invariants
    - **Property 4: Scanner Populates All RawScanData Fields**
    - **Validates: Requirements 2.2, 2.4, 2.5**
    - **Property 5: Scanner Never Exceeds 20 Outbound Requests**
    - **Validates: Requirements 2.9**
    - **Property 6: Scanner Always Sets Platform User-Agent**
    - **Validates: Requirements 2.8**
    - Use `hypothesis` with mocked `httpx.AsyncClient`

  - [x] 3.8 Write unit tests for scanner modules
    - Test timeout scenario with mocked httpx client raising `TimeoutException`
    - Test 4xx/5xx status recording in `RawScanData`
    - Test header checker with known header combinations
    - _Requirements: 2.1, 2.6, 2.7_

- [x] 4. Checkpoint — Ensure all scanner tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Backend: GRC Analyzer and scoring engine
  - [x] 5.1 Implement `risk_scorer.py`
    - Write `compute_risk_score(data: RawScanData) -> tuple[float, list[Finding]]`
    - Apply deduction table: TLS missing −30, HTTP scheme −20, CSP −15, HSTS −10, X-Frame-Options −10, X-Content-Type-Options −5, Referrer-Policy −5, 4xx/5xx −5
    - Clamp result to [0, 100]; generate a `Finding` per deduction with appropriate `Severity`
    - _Requirements: 3.1, 3.4_

  - [x] 5.2 Implement `compliance_scorer.py`
    - Write `compute_compliance_score(data: RawScanData) -> tuple[float, list[Finding]]`
    - Award points: privacy policy +40, cookie consent +30, ToS +30; clamp to [0, 100]
    - _Requirements: 3.1, 3.5_

  - [x] 5.3 Implement `governance_scorer.py`
    - Write `compute_governance_score(data: RawScanData) -> tuple[float, list[Finding]]`
    - Award points: valid TLS +35, HSTS +25, security.txt +25, robots.txt +15; clamp to [0, 100]
    - _Requirements: 3.1, 3.6_

  - [x] 5.4 Implement `trust_scorer.py`
    - Write `compute_trust_score(gov: float, risk: float, comp: float) -> int` using formula `round(gov*0.30 + risk*0.40 + comp*0.30)`
    - Write `get_score_label(score: int) -> str` returning "At Risk" / "Developing" / "Trusted" / "Exemplary"
    - _Requirements: 3.2, 4.6_

  - [x] 5.5 Write property tests for scoring engine
    - **Property 7: 4xx/5xx HTTP Status Reduces Risk Score**
    - **Validates: Requirements 2.7**
    - **Property 8: All Sub-Scores Are Bounded in [0, 100]**
    - **Validates: Requirements 3.1**
    - **Property 9: Trust Score Formula Is Always Correct**
    - **Validates: Requirements 3.2**
    - **Property 10: Adding a Positive Signal Never Decreases Its Sub-Score**
    - **Validates: Requirements 3.4, 3.5, 3.6**
    - **Property 11: Every Finding Has All Required Fields Populated**
    - **Validates: Requirements 3.3, 3.7, 8.1**
    - **Property 12: Findings Are Sorted Critical → High → Medium → Low**
    - **Validates: Requirements 4.4**
    - **Property 13: Score Band Labels Are Correct for All Scores**
    - **Validates: Requirements 4.6**
    - Use `@settings(max_examples=100)` for each

  - [x] 5.6 Write unit tests for scoring engine
    - Test known header combinations and expected deductions
    - Test score formula with known inputs (e.g., gov=100, risk=100, comp=100 → 100)
    - Test score band boundaries: 39→"At Risk", 40→"Developing", 69→"Developing", 70→"Trusted", 89→"Trusted", 90→"Exemplary"
    - _Requirements: 3.2, 4.6_

- [x] 6. Backend: AI Explanation Engine
  - [x] 6.1 Implement `ai/explainer.py`
    - Write `enrich_findings(findings: list[Finding]) -> list[Finding]` calling GPT-4o-mini per finding using the prompt template from the design
    - Implement fallback: if OpenAI API raises any exception, set `explanation = finding.remediation`
    - _Requirements: 8.1, 8.2, 8.3_

  - [x] 6.2 Write unit tests for AI explainer
    - Test fallback behavior when OpenAI API raises an exception (mock the client)
    - Test that `explanation` is non-empty after enrichment
    - _Requirements: 8.1_

- [x] 7. Backend: Cache module
  - [x] 7.1 Implement `cache.py`
    - Write `TTLCache` class with `get(key: str)`, `set(key: str, value, ttl_seconds: int)`, `has(key: str)` methods
    - Use an in-process dict storing `(value, expiry_datetime)` tuples; TTL default 86400s (24h)
    - _Requirements: 3.8_

  - [x] 7.2 Write property tests for cache and scan IDs
    - **Property 18: Scan History Grows by One After Each Completed Scan**
    - **Validates: Requirements 6.1**
    - **Property 19: Scan History Round-Trip Returns Correct Report**
    - **Validates: Requirements 6.2**
    - **Property 20: Scan IDs and Badge IDs Are Non-Sequential and Non-Guessable**
    - **Validates: Requirements 7.2**

  - [x] 7.3 Write unit tests for cache
    - Test cache hit returns same report within 24h
    - Test cache miss after TTL expiry
    - _Requirements: 3.8_

- [x] 8. Backend: Badge generation
  - [x] 8.1 Implement `badge/generator.py`
    - Write `generate_badge_id(normalized_url: str) -> str` using `sha256(url.encode())[:16]`
    - Write `generate_svg(trust_score: int, score_label: str, platform_name: str, scan_date: str) -> str` producing a self-contained SVG with color-coded background (red/orange/green/dark-green per band)
    - Write `build_embed_html(public_url: str, badge_id: str) -> str` producing the `<a><img></a>` snippet
    - Write `save_badge(badge: Badge) -> str` writing SVG to filesystem; overwrite on rescan
    - _Requirements: 5.1–5.7_

  - [x] 8.2 Write property tests for badge generation
    - **Property 14: Badge Content Contains Score, Label, Platform Name, and Scan Date**
    - **Validates: Requirements 5.2, 5.7**
    - **Property 15: Badge Embed HTML Contains an img Tag with the Badge URL**
    - **Validates: Requirements 5.3**
    - **Property 16: Badge ID Is Deterministic for a Given Normalized URL**
    - **Validates: Requirements 5.4**
    - **Property 17: Rescan Updates Badge Content but Preserves Badge ID**
    - **Validates: Requirements 5.6**

  - [x] 8.3 Write unit tests for badge generation
    - Test SVG output with known score values and expected color codes
    - Test embed HTML contains correct `src` and `href` attributes
    - _Requirements: 5.2, 5.3, 5.7_

- [x] 9. Checkpoint — Ensure all backend unit and property tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 10. Backend: API routers and scan state machine
  - [x] 10.1 Implement `routers/scans.py`
    - `POST /scans`: validate URL, check private IP, normalize, check 24h cache; if hit return cached report reference; if miss create `ScanJob` (UUID4 `scan_id`), spawn background task, return 202
    - `GET /scans/{scan_id}/status`: return current `ScanStatus` and `error_message` if Failed
    - `GET /scans/{scan_id}/report`: return full `Report` only when status is Completed; 404 if not found, 409 if not yet complete
    - Enforce server-side rate limit: accept `X-Session-Token` header, track count in in-memory dict, return 429 if ≥10
    - _Requirements: 1.2, 1.3, 1.6, 3.8, 7.2, 10.1–10.4, 11.1–11.3_

  - [x] 10.2 Implement background scan task
    - Wire `run_scan` → `compute_risk_score` + `compute_compliance_score` + `compute_governance_score` → `compute_trust_score` → `enrich_findings` → build `Report` → store in cache
    - Transition `ScanStatus` through Queued → Scanning → Analyzing → Completed (or Failed on exception)
    - _Requirements: 10.1, 10.2_

  - [x] 10.3 Implement `routers/badges.py`
    - `POST /scans/{scan_id}/badge`: generate badge from completed report, save SVG, return `Badge` with `public_url` and `embed_html`
    - `GET /badge/{badge_id}`: serve SVG file with `Content-Type: image/svg+xml`
    - `GET /verify/{badge_id}`: return `url`, `trust_score`, `score_label`, `scan_date`, `findings_summary`, `scan_id`
    - _Requirements: 5.1–5.7, 9.1–9.3_

  - [x] 10.4 Write property tests for state machine and rate limiting
    - **Property 22: Scan Status Transitions Follow the Defined State Machine**
    - **Validates: Requirements 10.1, 10.2**
    - **Property 23: Failed Scans Always Set Status to Failed**
    - **Validates: Requirements 10.4**
    - **Property 24: Rate Limit Enforced at 10 Scans Per Session**
    - **Validates: Requirements 11.1, 11.2, 11.3**

  - [x] 10.5 Write property tests for verification endpoint
    - **Property 21: Verification Page Returns All Required Fields**
    - **Validates: Requirements 9.2, 9.3**

  - [x] 10.6 Write unit tests for API routers
    - Test 400 on private IP submission
    - Test 202 on valid URL with background task spawned
    - Test 429 when session scan count ≥ 10
    - Test cache hit returns existing report reference without new scan
    - Test 409 when report requested before scan completes
    - _Requirements: 1.2, 1.6, 3.8, 10.4, 11.2_

- [x] 11. Backend: FastAPI app wiring and CORS
  - [x] 11.1 Create `api/main.py`
    - Instantiate FastAPI app, include `scans` and `badges` routers
    - Configure CORS to allow frontend origin
    - Mount static files directory for SVG badge serving
    - Add startup event to initialize in-memory cache and rate-limit store
    - _Requirements: 7.1_

- [x] 12. Checkpoint — Full backend integration test
  - [x] 12.1 Write integration test: full scan pipeline with mocked target site
    - Submit URL → poll status → fetch report → generate badge → verify badge
    - Use `httpx.MockTransport` to simulate target site responses
    - _Requirements: 2.1–2.10, 3.1–3.8, 5.1–5.7, 9.1–9.3_
  - Ensure all tests pass, ask the user if questions arise.

- [x] 13. Frontend: Core routing and session state
  - [x] 13.1 Set up React Router with routes
    - Configure routes: `/` (LandingPage), `/scan/:scanId` (ScanProgressPage), `/report/:scanId` (ReportPage), `/verify/:badgeId` (VerificationPage)
    - Create `src/hooks/useSessionState.ts` — read/write `sessionStorage` for `grc_scan_history` and `grc_scan_count`; generate and persist `grc_session_token` (UUID) on first load
    - _Requirements: 6.1, 6.3, 11.1_

  - [x] 13.2 Implement `SessionHistory` component
    - Read `grc_scan_history` from `sessionStorage` and render a sidebar/drawer list of past scans
    - Each entry links to `/report/:scanId`
    - _Requirements: 6.1, 6.2_

- [x] 14. Frontend: Landing page and URL submission
  - [x] 14.1 Implement `URLInputForm` component
    - URL text input with client-side validation (scheme check, basic hostname check)
    - On submit: check `grc_scan_count < 10`, POST to `/scans` with `X-Session-Token` header, increment counter, navigate to `/scan/:scanId`
    - Display validation error messages inline; disable submit when rate limit reached
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 11.1–11.3_

  - [x] 14.2 Implement `PrivacyNotice` component
    - Inline notice describing data collected and usage; no external links required
    - _Requirements: 7.4_

  - [x] 14.3 Assemble `LandingPage`
    - Compose `URLInputForm`, `PrivacyNotice`, and `SessionHistory`
    - _Requirements: 1.1, 7.4_

- [x] 15. Frontend: Scan progress page
  - [x] 15.1 Implement `StatusTracker` component
    - Poll `GET /scans/{scanId}/status` every 2 seconds
    - Display current status label (Queued / Scanning / Analyzing)
    - On Completed: navigate to `/report/:scanId`; on Failed: display error message
    - _Requirements: 10.1–10.4_

  - [x] 15.2 Assemble `ScanProgressPage`
    - Render `StatusTracker` with scan ID from route params
    - _Requirements: 1.4, 10.3_

- [x] 16. Frontend: Report page components
  - [x] 16.1 Implement `TrustScoreGauge` component
    - SVG/canvas dial rendering a 0–100 score with color-coded arc
    - Accept `score: number` and `label: string` props
    - _Requirements: 4.2_

  - [x] 16.2 Implement `SubScorePanel` component
    - Display Governance, Risk, and Compliance scores as labeled numeric values
    - _Requirements: 4.3_

  - [x] 16.3 Implement `FindingCard` component
    - Display title, severity badge, description, AI explanation, and remediation text
    - _Requirements: 4.5, 8.1–8.3_

  - [x] 16.4 Implement `FindingsList` component
    - Group and render `FindingCard` items sorted Critical → High → Medium → Low
    - _Requirements: 4.4_

  - [x] 16.5 Implement `BadgePanel` component
    - "Get Badge" button: POST to `/scans/{scanId}/badge`, display embed snippet, copy to clipboard on click, show confirmation message
    - _Requirements: 5.1, 5.3, 5.5_

  - [x] 16.6 Assemble `ReportPage`
    - Fetch report from `GET /scans/{scanId}/report`
    - Compose `TrustScoreGauge`, `SubScorePanel`, `FindingsList`, `BadgePanel`, scan metadata (URL, date, platform version)
    - Append completed scan to `grc_scan_history` in `sessionStorage`
    - _Requirements: 4.1–4.7, 6.1, 7.3_

- [x] 17. Frontend: Verification page
  - [x] 17.1 Implement `VerificationPage`
    - Fetch `GET /verify/{badgeId}`, display: scanned URL, Trust Score, score label, scan date, findings summary
    - Confirm badge reflects most recent scan
    - _Requirements: 9.1–9.3_

- [x] 18. Frontend: Property-based tests
  - [x] 18.1 Write property tests for score band label function
    - **Property 13: Score Band Labels Are Correct for All Scores**
    - **Validates: Requirements 4.6**
    - Use `fast-check` with `fc.integer({ min: 0, max: 100 })`, `numRuns: 100`

  - [x] 18.2 Write property tests for findings sort order
    - **Property 12: Findings Are Sorted Critical → High → Medium → Low**
    - **Validates: Requirements 4.4**
    - Use `fast-check` to generate arbitrary arrays of findings with random severities

  - [x] 18.3 Write property tests for session history growth
    - **Property 18: Scan History Grows by One After Each Completed Scan**
    - **Validates: Requirements 6.1**
    - Use `fast-check` to generate arbitrary history arrays and verify append behavior

- [x] 19. Final checkpoint — Ensure all tests pass
  - Ensure all backend and frontend tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- Each task references specific requirements for traceability
- All 24 correctness properties from the design are covered by property-based tests
- Backend PBT uses `hypothesis` with `@settings(max_examples=100)`; frontend PBT uses `fast-check` with `numRuns: 100`
- Each property test must include the tag comment: `# Feature: startup-grc-trust-score, Property {N}: {property_text}`
- The AI explainer always falls back to `remediation` text if OpenAI is unavailable — the report is never empty
- Badge SVG files are overwritten on rescan, keeping the public URL stable
