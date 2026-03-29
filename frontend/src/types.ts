// Session state stored in browser sessionStorage (Requirement 6)

export interface ScanHistoryEntry {
  scanId: string;
  url: string;
  trustScore: number;
  scoreLabel: string;
  scannedAt: string;
}

export interface SessionState {
  scanHistory: ScanHistoryEntry[];
  scanCount: number; // total scans initiated this session (rate limit, max 10)
}

// DTOs matching backend API response models

export interface FindingDTO {
  finding_id: string;
  title: string;
  description: string;
  severity: 'Critical' | 'High' | 'Medium' | 'Low';
  signal: string;
  remediation: string;
  explanation: string;
}

export interface ReportDTO {
  report_id: string;
  scan_id: string;
  url: string;
  scanned_at: string;
  platform_version: string;
  trust_score: number;
  governance_score: number;
  risk_score: number;
  compliance_score: number;
  score_label: string;
  findings: FindingDTO[];
}

export interface BadgeDTO {
  badge_id: string;
  url: string;
  scan_id: string;
  trust_score: number;
  score_label: string;
  scan_date: string;
  public_url: string;
  embed_html: string;
}
