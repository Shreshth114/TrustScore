// Requirements: 4.1–4.7, 6.1, 7.3

import { useEffect, useRef, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ReportDTO } from '../types';
import { useSessionState } from '../hooks/useSessionState';
import TrustScoreGauge from '../components/TrustScoreGauge';
import SubScorePanel from '../components/SubScorePanel';
import FindingsList from '../components/FindingsList';
import BadgePanel from '../components/BadgePanel';
import { API_BASE } from '../config';

function Spinner() {
  return (
    <svg className="animate-spin h-8 w-8 text-blue-600 dark:text-blue-400" fill="none" viewBox="0 0 24 24" aria-hidden="true">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
    </svg>
  );
}

export default function ReportPage() {
  const { scanId } = useParams<{ scanId: string }>();
  const { addScan } = useSessionState();
  const [report, setReport] = useState<ReportDTO | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const addedToHistory = useRef(false);

  useEffect(() => {
    if (!scanId) return;
    const fetchReport = async () => {
      try {
        // Check sessionStorage cache first (populated by URLInputForm after /scan)
        const cached = sessionStorage.getItem(`grc_report_${scanId}`);
        if (cached) {
          const data: ReportDTO = JSON.parse(cached);
          setReport(data);
          if (!addedToHistory.current) {
            addedToHistory.current = true;
            addScan({ scanId: data.scan_id, url: data.url, trustScore: data.trust_score, scoreLabel: data.score_label, scannedAt: data.scanned_at });
          }
          setLoading(false);
          return;
        }
        // Fallback: fetch from API (e.g. direct link or page refresh)
        const res = await fetch(`${API_BASE}/scans/${scanId}/report`);
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          setError(data.detail || `Failed to load report (HTTP ${res.status})`);
          return;
        }
        const data: ReportDTO = await res.json();
        setReport(data);
        if (!addedToHistory.current) {
          addedToHistory.current = true;
          addScan({ scanId: data.scan_id, url: data.url, trustScore: data.trust_score, scoreLabel: data.score_label, scannedAt: data.scanned_at });
        }
      } catch {
        setError('Network error — could not load report.');
      } finally {
        setLoading(false);
      }
    };
    fetchReport();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scanId]);

  if (loading) {
    return (
      <div className="min-h-[calc(100vh-3.5rem)] flex items-center justify-center bg-gray-50 dark:bg-gray-950" aria-busy="true" data-testid="report-loading">
        <div className="flex flex-col items-center gap-3">
          <Spinner />
          <p className="text-sm text-gray-500 dark:text-gray-400">Loading report…</p>
        </div>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="min-h-[calc(100vh-3.5rem)] flex items-center justify-center px-4 bg-gray-50 dark:bg-gray-950" data-testid="report-error">
        <div className="text-center space-y-3">
          <p role="alert" className="text-red-600 dark:text-red-400 font-medium">{error || 'Report not found.'}</p>
          <Link to="/" className="text-sm text-blue-600 dark:text-blue-400 hover:underline">← Back to home</Link>
        </div>
      </div>
    );
  }

  const formattedDate = new Date(report.scanned_at).toLocaleString();
  const criticalCount = report.findings.filter((f) => f.severity === 'Critical').length;
  const highCount     = report.findings.filter((f) => f.severity === 'High').length;

  return (
    <div className="min-h-[calc(100vh-3.5rem)] bg-gray-50 dark:bg-gray-950" data-testid="report-page">
      <div className="max-w-3xl mx-auto px-4 py-8 space-y-6 animate-slide-up">

        {/* Back */}
        <Link to="/" className="inline-flex items-center gap-1 text-sm text-blue-600 dark:text-blue-400 hover:underline">
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 19.5L3 12m0 0l7.5-7.5M3 12h18" />
          </svg>
          Back to home
        </Link>

        {/* Score hero card */}
        <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-lg border border-gray-200 dark:border-gray-700 p-6 flex flex-col items-center gap-2">
          <p className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-widest mb-1">GRC Trust Score</p>
          <TrustScoreGauge score={report.trust_score} label={report.score_label} />

          {/* Quick summary pills */}
          {(criticalCount > 0 || highCount > 0) && (
            <div className="flex gap-2 mt-2">
              {criticalCount > 0 && (
                <span className="text-xs font-semibold bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-400 rounded-full px-2.5 py-0.5">
                  {criticalCount} Critical
                </span>
              )}
              {highCount > 0 && (
                <span className="text-xs font-semibold bg-orange-100 dark:bg-orange-900/40 text-orange-700 dark:text-orange-400 rounded-full px-2.5 py-0.5">
                  {highCount} High
                </span>
              )}
            </div>
          )}
        </div>

        {/* Sub-scores */}
        <section aria-label="Sub-scores">
          <h2 className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-widest mb-3">Sub-Scores</h2>
          <SubScorePanel governanceScore={report.governance_score} riskScore={report.risk_score} complianceScore={report.compliance_score} />
        </section>

        {/* Metadata */}
        <section className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded-2xl p-4 shadow-sm text-sm space-y-2" aria-label="Scan metadata" data-testid="scan-metadata">
          <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400">
            <svg className="h-4 w-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 21a9.004 9.004 0 008.716-6.747M12 21a9.004 9.004 0 01-8.716-6.747M12 21c2.485 0 4.5-4.03 4.5-9S14.485 3 12 3m0 18c-2.485 0-4.5-4.03-4.5-9S9.515 3 12 3m0 0a8.997 8.997 0 017.843 4.582M12 3a8.997 8.997 0 00-7.843 4.582m15.686 0A11.953 11.953 0 0112 10.5c-2.998 0-5.74-1.1-7.843-2.918m15.686 0A8.959 8.959 0 0121 12c0 .778-.099 1.533-.284 2.253m0 0A17.919 17.919 0 0112 16.5c-3.162 0-6.133-.815-8.716-2.247m0 0A9.015 9.015 0 013 12c0-1.605.42-3.113 1.157-4.418" />
            </svg>
            <a href={report.url} target="_blank" rel="noopener noreferrer" className="text-blue-600 dark:text-blue-400 hover:underline break-all font-medium">{report.url}</a>
          </div>
          <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400">
            <svg className="h-4 w-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>{formattedDate}</span>
            <span className="ml-auto text-xs text-gray-400 dark:text-gray-500">v{report.platform_version}</span>
          </div>
        </section>

        {/* Findings */}
        <section aria-label="Findings">
          <h2 className="text-xs font-bold text-gray-500 dark:text-gray-400 uppercase tracking-widest mb-3">
            Findings <span className="text-gray-400 dark:text-gray-500 font-normal normal-case">({report.findings.length})</span>
          </h2>
          <FindingsList findings={report.findings} />
        </section>

        {/* Badge */}
        <BadgePanel scanId={report.scan_id} />
      </div>
    </div>
  );
}
