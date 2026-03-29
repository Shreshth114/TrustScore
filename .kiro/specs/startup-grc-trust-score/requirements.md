# Requirements Document

## Introduction

The Startup GRC Trust Score Platform is a web application that analyzes a startup's public-facing website and generates a GRC (Governance, Risk, and Compliance) Trust Score between 0 and 100. The platform targets startups that build quickly using AI-assisted or rapid development methods, which can introduce unintentional security and compliance gaps. The system scans a submitted URL, evaluates security signals, compliance indicators, and risk factors, then produces a detailed report and an embeddable Trust Score Badge.

## Glossary

- **Platform**: The Startup GRC Trust Score web application
- **Scanner**: The subsystem responsible for fetching and analyzing a target website's public signals
- **Analyzer**: The subsystem that processes raw scan data and computes sub-scores across GRC dimensions
- **Trust_Score**: A numeric value from 0 to 100 representing the overall GRC posture of a scanned website
- **Report**: The structured output document containing the Trust Score, sub-scores, findings, and remediation guidance
- **Badge**: An embeddable HTML/image artifact displaying the Trust Score that a startup can place on their website
- **User**: A person who submits a URL for analysis via the Platform
- **Target_Site**: The website submitted by the User for analysis
- **Governance_Score**: A sub-score (0–100) reflecting indicators of organizational governance on the Target_Site
- **Risk_Score**: A sub-score (0–100) reflecting technical and operational risk signals on the Target_Site
- **Compliance_Score**: A sub-score (0–100) reflecting regulatory and standards compliance indicators on the Target_Site
- **Finding**: An individual identified issue or positive signal discovered during a scan
- **Severity**: A classification of a Finding as Critical, High, Medium, or Low
- **Scan_Job**: A single end-to-end execution of the Scanner and Analyzer for a given URL

---

## Requirements

### Requirement 1: URL Submission

**User Story:** As a User, I want to submit a website URL for analysis, so that the Platform can evaluate the GRC posture of my startup's site.

#### Acceptance Criteria

1. THE Platform SHALL provide a URL input field on the landing page.
2. WHEN a User submits a URL, THE Platform SHALL validate that the input is a well-formed URL containing a valid scheme (http or https) and a resolvable hostname.
3. IF a User submits a malformed or non-resolvable URL, THEN THE Platform SHALL display a descriptive validation error message without initiating a Scan_Job.
4. WHEN a valid URL is submitted, THE Platform SHALL initiate a Scan_Job and display a progress indicator to the User.
5. THE Platform SHALL accept URLs with or without a trailing path (e.g., `https://example.com` and `https://example.com/home`).
6. IF a User submits a URL pointing to a private IP range (e.g., 10.x.x.x, 192.168.x.x, 127.x.x.x), THEN THE Platform SHALL reject the submission and display a security restriction message.

---

### Requirement 2: Website Scanning

**User Story:** As a User, I want the Platform to scan the submitted website, so that relevant security and compliance signals are collected for analysis.

#### Acceptance Criteria

1. WHEN a Scan_Job is initiated, THE Scanner SHALL retrieve the Target_Site's HTTP response headers within 10 seconds.
2. WHEN a Scan_Job is initiated, THE Scanner SHALL check for the presence and validity of a TLS/SSL certificate on the Target_Site.
3. WHEN a Scan_Job is initiated, THE Scanner SHALL inspect the Target_Site's publicly accessible HTML content for compliance-related indicators including privacy policy links, cookie consent notices, and terms of service links.
4. WHEN a Scan_Job is initiated, THE Scanner SHALL evaluate HTTP security headers including `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options`, `X-Content-Type-Options`, and `Referrer-Policy`.
5. WHEN a Scan_Job is initiated, THE Scanner SHALL check for the presence of a `robots.txt` file and a `security.txt` file at the Target_Site's well-known paths.
6. IF the Target_Site does not respond within 15 seconds, THEN THE Scanner SHALL terminate the Scan_Job and THE Platform SHALL display a timeout error to the User.
7. IF the Target_Site returns an HTTP status code of 4xx or 5xx for the root URL, THEN THE Scanner SHALL record the status and THE Analyzer SHALL reflect the unreachable state in the Risk_Score.
8. THE Scanner SHALL perform all requests using a clearly identified user-agent string that identifies the Platform.
9. THE Scanner SHALL limit outbound requests to the Target_Site to a maximum of 20 HTTP requests per Scan_Job to avoid unintended load on the Target_Site.
10. THE Scanner SHALL normalize the submitted URL by removing query parameters and fragments before scanning. For example, `https://example.com/?utm_source=test#section` SHALL be normalized to `https://example.com/`.

---

### Requirement 3: GRC Analysis and Trust Score Computation

**User Story:** As a User, I want the Platform to analyze the collected signals and compute a Trust Score, so that I can understand my site's GRC posture in a single metric.

#### Acceptance Criteria

1. WHEN a Scan_Job completes data collection, THE Analyzer SHALL compute a Governance_Score, a Risk_Score, and a Compliance_Score each on a scale of 0 to 100.
2. THE Analyzer SHALL compute the Trust_Score as a weighted composite of the three sub-scores using the formula: Trust_Score = (Governance_Score × 0.30) + (Risk_Score × 0.40) + (Compliance_Score × 0.30), rounded to the nearest integer.
3. THE Analyzer SHALL classify each Finding with a Severity of Critical, High, Medium, or Low based on predefined scoring criteria.
4. WHEN computing the Risk_Score, THE Analyzer SHALL deduct points for each missing or misconfigured HTTP security header according to a defined deduction table.
5. WHEN computing the Compliance_Score, THE Analyzer SHALL award points for the presence of a privacy policy link, cookie consent notice, and terms of service link.
6. WHEN computing the Governance_Score, THE Analyzer SHALL award points for the presence of a `security.txt` file, a valid TLS certificate, and HTTPS enforcement via `Strict-Transport-Security`.
7. THE Analyzer SHALL produce a list of Findings, each containing a title, description, Severity, affected signal, and a remediation recommendation.
8. WHEN the same URL is submitted twice within a 24-hour period, THE Platform SHALL return the cached Report from the first Scan_Job rather than initiating a new Scan_Job.

---

### Requirement 4: Report Generation and Display

**User Story:** As a User, I want to receive a detailed report after the scan, so that I can understand specific issues and how to address them.

#### Acceptance Criteria

1. WHEN a Scan_Job analysis is complete, THE Platform SHALL display the Report to the User within the same browser session.
2. THE Platform SHALL display the Trust_Score prominently as a numeric value and as a visual gauge or dial on the Report page.
3. THE Platform SHALL display the Governance_Score, Risk_Score, and Compliance_Score as individual labeled values alongside the Trust_Score.
4. THE Platform SHALL display all Findings grouped by Severity in descending order (Critical first, then High, Medium, Low).
5. THE Platform SHALL display each Finding with its title, description, and remediation recommendation.
6. THE Platform SHALL assign a Trust_Score label according to the following bands: 0–39 = "At Risk", 40–69 = "Developing", 70–89 = "Trusted", 90–100 = "Exemplary".
7. THE Report SHALL include the scanned URL, the date and time of the scan, and the Platform version used.

---

### Requirement 5: Trust Score Badge Generation

**User Story:** As a startup founder, I want to generate an embeddable Trust Score Badge, so that I can display my GRC posture to visitors and customers on my website.

#### Acceptance Criteria

1. WHEN a Report is displayed, THE Platform SHALL provide a "Get Badge" action that generates a Badge for the scanned URL.
2. THE Badge SHALL display the Trust_Score value and the corresponding Trust_Score label.
3. THE Platform SHALL generate the Badge as an embeddable HTML snippet containing an `<img>` tag referencing a hosted badge image URL.
4. THE Platform SHALL generate the Badge as a standalone SVG image accessible via a stable public URL tied to the scanned URL's most recent Scan_Job.
5. WHEN a User copies the Badge embed code, THE Platform SHALL copy the HTML snippet to the clipboard and display a confirmation message.
6. WHEN a new Scan_Job completes for a URL that already has a Badge, THE Platform SHALL update the Badge image at the existing stable URL to reflect the new Trust_Score.
7. THE Badge image SHALL include the Platform name and the scan date.

---

### Requirement 6: Dashboard and History

**User Story:** As a User, I want to view scans completed during my current session, so that I can review and compare results without re-scanning.

#### Acceptance Criteria

1. THE Platform SHALL maintain a scan history displaying all Scan_Jobs completed within the current browser session.
2. WHEN a User selects a past Scan_Job from the session history, THE Platform SHALL display the corresponding Report.
3. WHEN the browser session ends, THE Platform SHALL discard all session scan history.

---

### Requirement 7: Security and Privacy of the Platform Itself

**User Story:** As a User, I want the Platform to handle my submitted URLs securely, so that my data is not exposed or misused.

#### Acceptance Criteria

1. THE Platform SHALL transmit all User submissions and scan results exclusively over HTTPS.
2. THE Platform SHALL store submitted URLs and Reports using identifiers that are not guessable or enumerable by third parties.
3. IF a User's submitted URL contains query parameters or fragments, THEN THE Platform SHALL strip and discard those components before storing the URL in the scan history.
4. THE Platform SHALL include a privacy notice on the landing page describing what data is collected and how it is used.
5. THE Platform SHALL not share or sell submitted URLs or scan results to third parties.

---

### Requirement 8: AI Explanation Engine

**User Story:** As a User, I want clear explanations of detected issues, so that I understand the security or compliance risk and know how to fix it.

#### Acceptance Criteria

1. WHEN the Analyzer identifies a Finding, THE Platform SHALL generate an explanation describing the nature of the issue in plain language.
2. THE explanation SHALL describe the security or compliance risk without requiring prior technical knowledge.
3. THE explanation SHALL include a concrete remediation recommendation specific to the Finding.

---

### Requirement 9: Public Trust Badge Verification Page

**User Story:** As a visitor on a startup website, I want to verify that a displayed trust badge is legitimate, so that I can trust the GRC posture claim being made.

#### Acceptance Criteria

1. WHEN a User clicks a Badge embedded on a website, THE Platform SHALL open a public verification page for that Badge.
2. THE verification page SHALL display the scanned URL, Trust_Score, Trust_Score label (At Risk, Developing, Trusted, or Exemplary), scan date, and a summary of key Findings.
3. THE verification page SHALL confirm that the displayed Badge reflects the most recent Scan_Job result for the scanned URL.

---

### Requirement 10: Scan Status and Progress Tracking

**User Story:** As a User, I want to see the progress of the scan so that I know what stage the analysis is currently in.

#### Acceptance Criteria

1. WHEN a Scan_Job is initiated, THE Platform SHALL create a Scan_Status value for that Scan_Job.
2. THE Scan_Status SHALL move through the following ordered states: Queued → Scanning → Analyzing → Completed or Failed.
3. WHEN a scan is running, THE Platform SHALL display the current Scan_Status to the User.
4. IF the scan fails due to a timeout or connection error, THEN THE Platform SHALL set the Scan_Status to Failed and display a descriptive error message to the User.

---

### Requirement 11: Scan Rate Limiting

**User Story:** As a platform operator, I want to prevent excessive automated scanning requests so that the system remains stable and avoids abuse.

#### Acceptance Criteria

1. THE Platform SHALL limit the number of Scan_Jobs initiated within a single browser session.
2. THE Platform SHALL allow a maximum of 10 Scan_Jobs per browser session.
3. IF the scan limit is reached, THEN THE Platform SHALL display a message informing the User that the session scan limit has been reached and no further scans can be initiated.
