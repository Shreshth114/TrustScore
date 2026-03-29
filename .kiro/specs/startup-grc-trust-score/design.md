# Design Document: Startup GRC Trust Score Platform

## Overview

The Startup GRC Trust Score Platform is a web application that scans a startup's public-facing website and produces a GRC (Governance, Risk, Compliance) Trust Score from 0–100. It targets founders and developers who want a quick, credible signal of their site's security and compliance posture — especially those who built fast with AI-assisted tooling.

The system accepts a URL, runs a non-invasive passive scan of public signals (HTTP headers, TLS, HTML content, well-known files), feeds the results through a weighted scoring engine, generates plain-language AI explanations per finding, and produces an embeddable SVG badge. All scan history is session-scoped; no user accounts are required.

### Technology Stack (Hackathon MVP)

| Layer | Choice | Rationale |
|---|---|---|
| Frontend | React + Vite + TypeScript | Fast setup, component model fits dashboard UI |
| Styling | Tailwind CSS | Rapid UI without custom CSS overhead |
| Backend API | Python + FastAPI | Async-friendly, fast to write, great for I/O-bound scanning |
| Scanner | httpx (async) | Async HTTP client with TLS inspection support |
| AI Explanations | OpenAI GPT-4o-mini via API | Low cost, sufficient quality for plain-language finding explanations |
| Badge Storage | Filesystem / object store (local for MVP) | SVG files served statically |
| Caching | In-process dict with TTL (24h) | Simple, no Redis dependency for MVP |
| Session State | Browser `sessionStorage` | Requirement 6 — discarded on session end |
| Rate Limiting | `sessionStorage` counter | Requirement 11 — per-session, client-enforced + server-validated |
| Deployment | Single-host (frontend + backend co-located) | Hackathon simplicity |

---

## Architecture

```mermaid
graph TD
    User["Browser (React App)"] -->|HTTPS POST /scans| API["FastAPI Backend"]
    API -->|spawn async task| Scanner["Scanner Service"]
    Scanner -->|HTTP/TLS requests| Target["Target Website"]
    Scanner -->|raw signals| Analyzer["GRC Analyzer"]
    Analyzer -->|findings| AIEngine["AI Explanation Engine"]
    AIEngine -->|OpenAI API| OpenAI["GPT-4o-mini"]
    Analyzer -->|report| Cache["In-Memory Cache (24h TTL)"]
    Cache -->|report| API
    API -->|badge SVG| BadgeStore["Badge File Store"]
    BadgeStore -->|stable URL| PublicBadge["Public Badge Endpoint"]
    User -->|GET /badge/:id| PublicBadge
    User -->|GET /verify/:id| API
```

### Request Flow

1. User submits URL via React frontend
2. Frontend validates format client-side, then POSTs to `POST /scans`
3. Backend validates URL (scheme, hostname resolution, private IP block), normalizes it, checks 24h cache
4. If cache miss: creates a `ScanJob`, returns `scan_id` immediately (202 Accepted)
5. Frontend polls `GET /scans/{scan_id}/status` to track `Scan_Status` state machine
6. Scanner runs async: headers, TLS, HTML, robots.txt, security.txt (≤20 requests, 15s total timeout)
7. Analyzer computes sub-scores and findings; AI engine enriches each finding with explanation
8. Report stored in cache; `Scan_Status` → Completed
9. Frontend fetches `GET /scans/{scan_id}/report` and renders dashboard
10. Badge generated on demand via `POST /scans/{scan_id}/badge`

---

## Components and Interfaces

### Frontend Components

```
App
├── LandingPage
│   ├── URLInputForm          — URL field, submit button, validation errors
│   └── PrivacyNotice         — inline privacy notice (Req 7.4)
├── ScanProgressPage
│   └── StatusTracker         — polls status, shows Queued/Scanning/Analyzing states
├── ReportPage
│   ├── TrustScoreGauge       — SVG/canvas dial showing 0–100 score
│   ├── SubScorePanel         — Governance / Risk / Compliance labeled values
│   ├── ScoreBandLabel        — "At Risk" / "Developing" / "Trusted" / "Exemplary"
│   ├── FindingsList          — grouped by severity (Critical → High → Medium → Low)
│   │   └── FindingCard       — title, description, AI explanation, remediation
│   ├── ScanMetadata          — URL, scan date/time, platform version
│   └── BadgePanel            — "Get Badge" button, embed snippet, copy confirmation
├── VerificationPage          — public page for badge verification (Req 9)
└── SessionHistory            — sidebar/drawer listing session scan history (Req 6)
```

### Backend Modules

```
api/
├── routers/
│   ├── scans.py              — POST /scans, GET /scans/{id}/status, GET /scans/{id}/report
│   └── badges.py             — POST /scans/{id}/badge, GET /badge/{badge_id}
├── scanner/
│   ├── fetcher.py            — async HTTP fetcher (httpx), URL normalization, private IP check
│   ├── header_checker.py     — security header evaluation
│   ├── tls_checker.py        — TLS/SSL certificate validation
│   ├── html_parser.py        — privacy policy / cookie consent / ToS link detection
│   └── wellknown_checker.py  — robots.txt and security.txt presence
├── analyzer/
│   ├── risk_scorer.py        — deduction-based Risk_Score computation
│   ├── compliance_scorer.py  — point-based Compliance_Score computation
│   ├── governance_scorer.py  — point-based Governance_Score computation
│   └── trust_scorer.py       — weighted composite Trust_Score formula
├── ai/
│   └── explainer.py          — OpenAI call per finding, prompt templates
├── badge/
│   └── generator.py          — SVG badge generation, stable URL assignment
└── cache.py                  — in-memory TTL cache keyed by normalized URL
```

### Key API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/scans` | Submit URL, returns `scan_id` (202) or cached report reference |
| `GET` | `/scans/{scan_id}/status` | Returns current `Scan_Status` |
| `GET` | `/scans/{scan_id}/report` | Returns full `Report` (only when Completed) |
| `POST` | `/scans/{scan_id}/badge` | Generates/updates badge, returns badge URL + embed HTML |
| `GET` | `/badge/{badge_id}` | Serves SVG badge image (public, stable URL) |
| `GET` | `/verify/{badge_id}` | Public verification page data |

---

## Data Models

### ScanJob

```python
@dataclass
class ScanJob:
    scan_id: str           # UUID4, non-guessable
    url: str               # normalized URL (no query params/fragments)
    status: ScanStatus     # Queued | Scanning | Analyzing | Completed | Failed
    created_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]
    report_id: Optional[str]
```

### ScanStatus (Enum)

```python
class ScanStatus(str, Enum):
    QUEUED = "Queued"
    SCANNING = "Scanning"
    ANALYZING = "Analyzing"
    COMPLETED = "Completed"
    FAILED = "Failed"
```

### RawScanData

```python
@dataclass
class RawScanData:
    url: str
    http_status: Optional[int]
    response_headers: Dict[str, str]
    tls_valid: bool
    tls_expiry: Optional[datetime]
    has_hsts: bool
    has_csp: bool
    has_x_frame_options: bool
    has_x_content_type_options: bool
    has_referrer_policy: bool
    has_privacy_policy_link: bool
    has_cookie_consent: bool
    has_tos_link: bool
    has_robots_txt: bool
    has_security_txt: bool
    request_count: int
    scan_duration_ms: int
```

### Finding

```python
@dataclass
class Finding:
    finding_id: str
    title: str
    description: str
    severity: Severity       # Critical | High | Medium | Low
    signal: str              # e.g. "Content-Security-Policy header"
    remediation: str
    explanation: str         # AI-generated plain-language explanation
```

### Severity (Enum)

```python
class Severity(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
```

### Report

```python
@dataclass
class Report:
    report_id: str
    scan_id: str
    url: str
    scanned_at: datetime
    platform_version: str
    trust_score: int           # 0–100, rounded
    governance_score: float
    risk_score: float
    compliance_score: float
    score_label: str           # "At Risk" | "Developing" | "Trusted" | "Exemplary"
    findings: List[Finding]    # sorted Critical → High → Medium → Low
```

### Badge

```python
@dataclass
class Badge:
    badge_id: str              # stable, non-guessable ID tied to normalized URL
    url: str                   # normalized URL this badge represents
    scan_id: str               # most recent scan_id
    trust_score: int
    score_label: str
    scan_date: str             # ISO date string
    svg_path: str              # filesystem path to generated SVG
    public_url: str            # stable public URL: /badge/{badge_id}
    embed_html: str            # <img src="..."> snippet
```

### Session State (Browser sessionStorage)

```typescript
interface SessionState {
  scanHistory: ScanHistoryEntry[];  // ordered list of completed scans this session
  scanCount: number;                // total scans initiated this session (rate limit)
}

interface ScanHistoryEntry {
  scanId: string;
  url: string;
  trustScore: number;
  scoreLabel: string;
  scannedAt: string;
}
```

---

## Scoring Logic Design

### Risk Score (starts at 100, deductions applied)

The Risk_Score begins at 100 and deductions are applied for missing or misconfigured signals.

| Signal | Condition | Deduction |
|---|---|---|
| TLS Certificate | Missing or invalid | −30 |
| HTTPS (scheme) | HTTP instead of HTTPS | −20 |
| Content-Security-Policy | Header absent | −15 |
| Strict-Transport-Security | Header absent | −10 |
| X-Frame-Options | Header absent | −10 |
| X-Content-Type-Options | Header absent | −5 |
| Referrer-Policy | Header absent | −5 |
| HTTP Status 4xx/5xx | Root URL unreachable | −5 |

Minimum clamped to 0. Each missing signal also generates a Finding with appropriate Severity (TLS missing → Critical, CSP missing → High, etc.).

### Compliance Score (starts at 0, points awarded)

| Signal | Condition | Points |
|---|---|---|
| Privacy Policy Link | Present in HTML | +40 |
| Cookie Consent Notice | Present in HTML | +30 |
| Terms of Service Link | Present in HTML | +30 |

Maximum clamped to 100.

### Governance Score (starts at 0, points awarded)

| Signal | Condition | Points |
|---|---|---|
| Valid TLS Certificate | Present and not expired | +35 |
| HSTS Header | `Strict-Transport-Security` present | +25 |
| security.txt | Present at `/.well-known/security.txt` | +25 |
| robots.txt | Present at `/robots.txt` | +15 |

Maximum clamped to 100.

### Trust Score Formula

```
Trust_Score = round((Governance_Score × 0.30) + (Risk_Score × 0.40) + (Compliance_Score × 0.30))
```

### Score Band Labels

| Range | Label |
|---|---|
| 0–39 | At Risk |
| 40–69 | Developing |
| 70–89 | Trusted |
| 90–100 | Exemplary |

---

## Badge Generation

### SVG Structure

The badge is a self-contained SVG with:
- Platform name ("GRC Trust Score") on the left
- Numeric score + label on the right
- Color-coded background: red (At Risk), orange (Developing), green (Trusted), dark green (Exemplary)
- Scan date in small text at the bottom

### Stable URL Scheme

Each normalized URL gets a deterministic `badge_id` derived from a SHA-256 hash of the normalized URL, truncated to 16 hex characters. This ensures:
- The same URL always maps to the same badge ID
- The badge URL is stable across rescans
- The ID is not guessable from sequential enumeration

```
badge_id = sha256(normalized_url)[:16]
public_url = /badge/{badge_id}.svg
```

On rescan, the SVG file at the existing path is overwritten with updated score data, so any `<img>` tag already embedded on a startup's site automatically reflects the new score.

### Embed HTML Snippet

```html
<a href="https://platform.example.com/verify/{badge_id}">
  <img src="https://platform.example.com/badge/{badge_id}.svg"
       alt="GRC Trust Score Badge" width="200" />
</a>
```

---

## AI Explanation Engine

### Design

Each `Finding` is enriched with a plain-language explanation generated by GPT-4o-mini. The engine is called after the Analyzer produces all findings, batching calls where possible to minimize latency.

### Prompt Template

```
You are a security and compliance advisor helping a non-technical startup founder understand a website scan result.

Finding: {finding.title}
Signal: {finding.signal}
Severity: {finding.severity}
Technical description: {finding.description}

In 2–3 sentences, explain:
1. What this finding means in plain language (no jargon)
2. Why it matters for security or compliance
3. One concrete step to fix it

Keep the tone helpful and non-alarming. Be specific.
```

### Fallback

If the OpenAI API is unavailable or returns an error, the `explanation` field falls back to the `remediation` field value so the report is never empty.

### Cost Control

- GPT-4o-mini is used (low cost per token)
- Explanations are cached as part of the Report (24h TTL), so the same URL does not re-invoke the AI on cache hit
- Maximum findings per scan is bounded by the fixed signal set (~10 possible findings), capping token usage per scan

---

## Session Storage Approach

### Scan History (Requirement 6)

The frontend stores `ScanHistoryEntry[]` in `sessionStorage` under the key `grc_scan_history`. On each completed scan, the entry is prepended to the array. On session end (tab/browser close), `sessionStorage` is automatically cleared by the browser — no server-side cleanup needed.

### Rate Limiting (Requirement 11)

A counter `grc_scan_count` is stored in `sessionStorage`. Before initiating a scan, the frontend checks this counter. If `grc_scan_count >= 10`, the submit button is disabled and a message is shown. The backend also validates this by accepting a session token in the request header and tracking counts server-side in an in-memory dict keyed by session token (UUID generated client-side on first load, stored in `sessionStorage`).

---

## Error Handling

| Scenario | Behavior |
|---|---|
| Malformed URL | Client-side validation error, no scan initiated |
| Private IP URL | Backend rejects with 400, descriptive message shown |
| Target site timeout (>15s) | Scanner aborts, `Scan_Status` → Failed, error shown |
| Target site 4xx/5xx | Recorded in `RawScanData`, reflected in Risk_Score deduction |
| OpenAI API failure | Explanation falls back to `remediation` text |
| Cache hit (24h) | Cached report returned immediately, no new scan |
| Rate limit reached (10 scans) | Submit disabled client-side, 429 returned server-side |
| Non-resolvable hostname | Backend DNS check fails, 400 returned with message |

---


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: URL Validation Accepts Valid and Rejects Invalid URLs

*For any* string input, the URL validator should accept it if and only if it has a valid scheme (http or https), a syntactically well-formed hostname, and is not a private IP address — and reject all other inputs without initiating a ScanJob.

**Validates: Requirements 1.2, 1.3**

---

### Property 2: Private IP URLs Are Always Rejected

*For any* URL whose hostname resolves to an address in a private IP range (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 127.0.0.0/8), the platform must reject the submission and return an error — never initiating a scan.

**Validates: Requirements 1.6**

---

### Property 3: URL Normalization Strips Query Parameters and Fragments

*For any* URL containing query parameters or URL fragments, the normalized form must not contain those components, and the normalized URL must still be a valid URL with the same scheme, host, and path.

**Validates: Requirements 2.10, 7.3**

---

### Property 4: Scanner Populates All RawScanData Fields

*For any* completed scan (regardless of target site behavior), the resulting `RawScanData` must have all fields populated — including `tls_valid`, all security header booleans, all compliance indicator booleans, `has_robots_txt`, `has_security_txt`, `request_count`, and `scan_duration_ms`. No field may be absent or undefined.

**Validates: Requirements 2.2, 2.4, 2.5**

---

### Property 5: Scanner Never Exceeds 20 Outbound Requests

*For any* Scan_Job, the `request_count` recorded in `RawScanData` must be less than or equal to 20.

**Validates: Requirements 2.9**

---

### Property 6: Scanner Always Sets Platform User-Agent

*For any* outbound HTTP request made by the Scanner, the `User-Agent` header must be set to the platform's identified user-agent string and must not be empty or the default client user-agent.

**Validates: Requirements 2.8**

---

### Property 7: 4xx/5xx HTTP Status Reduces Risk Score

*For any* `RawScanData` where `http_status` is in the 4xx or 5xx range, the computed `Risk_Score` must be strictly less than the `Risk_Score` computed for an otherwise identical `RawScanData` with a 200 status.

**Validates: Requirements 2.7**

---

### Property 8: All Sub-Scores Are Bounded in [0, 100]

*For any* `RawScanData` input, the computed `Governance_Score`, `Risk_Score`, and `Compliance_Score` must each be a value in the closed interval [0, 100].

**Validates: Requirements 3.1**

---

### Property 9: Trust Score Formula Is Always Correct

*For any* triple of sub-scores (g, r, c) each in [0, 100], the computed `Trust_Score` must equal `round(g × 0.30 + r × 0.40 + c × 0.30)` and must itself be in [0, 100].

**Validates: Requirements 3.2**

---

### Property 10: Adding a Positive Signal Never Decreases Its Sub-Score

*For any* `RawScanData`, enabling an additional positive signal (e.g., setting `has_csp = True`, `has_privacy_policy_link = True`, or `tls_valid = True`) must not decrease the corresponding sub-score (Risk_Score, Compliance_Score, or Governance_Score respectively) compared to the same data with that signal absent.

**Validates: Requirements 3.4, 3.5, 3.6**

---

### Property 11: Every Finding Has All Required Fields Populated

*For any* `RawScanData`, every `Finding` in the resulting report must have non-empty `title`, `description`, `severity`, `signal`, `remediation`, and `explanation` fields, and `severity` must be one of the four valid enum values (Critical, High, Medium, Low).

**Validates: Requirements 3.3, 3.7, 8.1**

---

### Property 12: Findings Are Sorted Critical → High → Medium → Low

*For any* list of `Finding` objects, the sorted display order must place all Critical findings before High, all High before Medium, and all Medium before Low — with no finding of lower severity appearing before a finding of higher severity.

**Validates: Requirements 4.4**

---

### Property 13: Score Band Labels Are Correct for All Scores

*For any* integer `trust_score` in [0, 100], the `score_label` function must return exactly "At Risk" for 0–39, "Developing" for 40–69, "Trusted" for 70–89, and "Exemplary" for 90–100.

**Validates: Requirements 4.6**

---

### Property 14: Badge Content Contains Score, Label, Platform Name, and Scan Date

*For any* `Report`, the generated SVG badge string must contain the `trust_score` value, the `score_label` string, the platform name, and the scan date — all as readable text within the SVG markup.

**Validates: Requirements 5.2, 5.7**

---

### Property 15: Badge Embed HTML Contains an img Tag with the Badge URL

*For any* generated `Badge`, the `embed_html` field must contain an `<img>` tag whose `src` attribute matches the badge's `public_url`.

**Validates: Requirements 5.3**

---

### Property 16: Badge ID Is Deterministic for a Given Normalized URL

*For any* normalized URL, computing the `badge_id` twice must produce the same result — and two different normalized URLs must produce different badge IDs (collision resistance within the expected input space).

**Validates: Requirements 5.4**

---

### Property 17: Rescan Updates Badge Content but Preserves Badge ID

*For any* URL that already has a badge, completing a new Scan_Job for that URL must result in the same `badge_id` (stable URL) while the badge's `trust_score` and `scan_date` reflect the new scan's results.

**Validates: Requirements 5.6**

---

### Property 18: Scan History Grows by One After Each Completed Scan

*For any* session state with `n` history entries, completing a new scan must result in exactly `n + 1` entries in the scan history.

**Validates: Requirements 6.1**

---

### Property 19: Scan History Round-Trip Returns Correct Report

*For any* completed scan in the session history, retrieving the report by `scan_id` from history must return a report whose `url`, `trust_score`, and `scanned_at` match the history entry.

**Validates: Requirements 6.2**

---

### Property 20: Scan IDs and Badge IDs Are Non-Sequential and Non-Guessable

*For any* sequence of generated `scan_id` values, no two IDs should be equal, and the IDs must not form an incrementing integer sequence (i.e., they must be UUID4 or hash-derived, not auto-increment integers).

**Validates: Requirements 7.2**

---

### Property 21: Verification Page Returns All Required Fields

*For any* valid `badge_id`, the verification endpoint must return a response containing `url`, `trust_score`, `score_label`, `scan_date`, a non-empty `findings_summary`, and the `scan_id` of the most recent scan for that URL.

**Validates: Requirements 9.2, 9.3**

---

### Property 22: Scan Status Transitions Follow the Defined State Machine

*For any* `ScanJob`, the sequence of `Scan_Status` values observed must be a valid prefix of `[Queued, Scanning, Analyzing, Completed]` or `[Queued, Scanning, Analyzing, Failed]` or `[Queued, Scanning, Failed]` or `[Queued, Failed]` — and no backward or skipped transitions are permitted.

**Validates: Requirements 10.1, 10.2**

---

### Property 23: Failed Scans Always Set Status to Failed

*For any* scan that encounters a timeout or unrecoverable connection error, the final `Scan_Status` must be `Failed` and the `error_message` field must be non-empty.

**Validates: Requirements 10.4**

---

### Property 24: Rate Limit Enforced at 10 Scans Per Session

*For any* session that has already initiated 10 Scan_Jobs, any further scan submission must be rejected (client-side disabled and server-side 429 response) — and the session's scan count must never exceed 10.

**Validates: Requirements 11.1, 11.2, 11.3**

---

## Testing Strategy

### Dual Testing Approach

Both unit tests and property-based tests are required. They are complementary:
- Unit tests catch concrete bugs with specific known inputs and edge cases
- Property tests verify universal correctness across the full input space

### Property-Based Testing

**Library**: `hypothesis` (Python) for backend properties; `fast-check` (TypeScript) for frontend properties.

Each property test must run a minimum of 100 iterations. Tests are tagged with a comment referencing the design property they validate.

Tag format: `# Feature: startup-grc-trust-score, Property {N}: {property_text}`

Each correctness property above must be implemented by exactly one property-based test.

**Backend property tests** (Python + Hypothesis):
- URL validator properties (Properties 1, 2, 3)
- Scanner invariants (Properties 4, 5, 6, 7)
- Scoring engine properties (Properties 8, 9, 10, 11, 12, 13)
- Badge generation properties (Properties 14, 15, 16, 17)
- Cache/history properties (Properties 18, 19, 20)
- Verification endpoint properties (Properties 21)
- State machine properties (Properties 22, 23)
- Rate limiting properties (Property 24)

**Frontend property tests** (TypeScript + fast-check):
- Score band label function (Property 13)
- Findings sort order (Property 12)
- Session history growth (Property 18)

### Unit Tests

Unit tests focus on:
- Specific known-good and known-bad URL examples (valid, malformed, private IP)
- Specific HTTP header combinations and their expected deductions
- Score formula with known inputs and expected outputs
- Timeout scenario (mocked httpx client)
- Cache hit behavior (same URL within 24h returns same report)
- SVG badge rendering with known score values
- OpenAI fallback when API is unavailable
- Verification page with known badge_id

### Integration Tests

- Full scan pipeline with a mocked target site (httpx mock)
- End-to-end: submit URL → poll status → fetch report → generate badge → verify badge

### Test Configuration

```python
# Example Hypothesis settings
from hypothesis import settings, HealthCheck

@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_trust_score_formula(gov, risk, comp):
    # Feature: startup-grc-trust-score, Property 9: Trust Score Formula Is Always Correct
    ...
```

```typescript
// Example fast-check settings
fc.assert(
  fc.property(fc.integer({ min: 0, max: 100 }), (score) => {
    // Feature: startup-grc-trust-score, Property 13: Score Band Labels Are Correct for All Scores
    ...
  }),
  { numRuns: 100 }
);
```
