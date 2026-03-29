// Requirements: 9.1–9.3

import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { API_BASE } from '../config';

interface VerificationData {
  url: string;
  trust_score: number;
  score_label: string;
  scan_date: string;
  findings_summary: string;
  scan_id: string;
}

function scoreStyle(score: number) {
  if (score >= 70) return { text: 'text-green-600 dark:text-green-400', bg: 'bg-green-50 dark:bg-green-950/40 border-green-200 dark:border-green-800' };
  if (score >= 40) return { text: 'text-yellow-600 dark:text-yellow-400', bg: 'bg-yellow-50 dark:bg-yellow-950/40 border-yellow-200 dark:border-yellow-800' };
  return { text: 'text-red-600 dark:text-red-400', bg: 'bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800' };
}

export default function VerificationPage() {
  const { badgeId } = useParams<{ badgeId: string }>();
  const [data, setData] = useState<VerificationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!badgeId) return;
    const fetch_ = async () => {
      try {
        const res = await fetch(`${API_BASE}/verify/${badgeId}`);
        if (!res.ok) { const b = await res.json().catch(() => ({})); setError(b.detail || `Badge not found (HTTP ${res.status})`); return; }
        setData(await res.json());
      } catch { setError('Network error — could not load verification data.'); }
      finally { setLoading(false); }
    };
    fetch_();
  }, [badgeId]);

  if (loading) {
    return (
      <div className="min-h-[calc(100vh-3.5rem)] flex items-center justify-center bg-gray-50 dark:bg-gray-950" aria-busy="true" data-testid="verification-loading">
        <div className="flex flex-col items-center gap-3">
          <svg className="animate-spin h-8 w-8 text-blue-600 dark:text-blue-400" fill="none" viewBox="0 0 24 24" aria-hidden="true">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
          </svg>
          <p className="text-sm text-gray-500 dark:text-gray-400">Verifying badge…</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="min-h-[calc(100vh-3.5rem)] flex items-center justify-center px-4 bg-gray-50 dark:bg-gray-950" data-testid="verification-error">
        <div className="text-center space-y-3">
          <p role="alert" className="text-red-600 dark:text-red-400 font-medium">{error || 'Badge not found.'}</p>
          <Link to="/" className="text-sm text-blue-600 dark:text-blue-400 hover:underline">← Back to home</Link>
        </div>
      </div>
    );
  }

  const { text, bg } = scoreStyle(data.trust_score);

  return (
    <div className="min-h-[calc(100vh-3.5rem)] bg-gray-50 dark:bg-gray-950" data-testid="verification-page">
      <div className="max-w-lg mx-auto px-4 py-10 space-y-5 animate-slide-up">

        {/* Verified header */}
        <div className="flex items-center gap-2">
          <svg className="h-6 w-6 text-green-500 dark:text-green-400 shrink-0" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path fillRule="evenodd" d="M8.603 3.799A4.49 4.49 0 0112 2.25c1.357 0 2.573.6 3.397 1.549a4.49 4.49 0 013.498 1.307 4.491 4.491 0 011.307 3.497A4.49 4.49 0 0121.75 12a4.49 4.49 0 01-1.549 3.397 4.491 4.491 0 01-1.307 3.497 4.491 4.491 0 01-3.497 1.307A4.49 4.49 0 0112 21.75a4.49 4.49 0 01-3.397-1.549 4.491 4.491 0 01-3.497-1.307 4.491 4.491 0 01-1.307-3.497A4.49 4.49 0 012.25 12c0-1.357.6-2.573 1.549-3.397a4.49 4.49 0 011.307-3.497 4.49 4.49 0 013.497-1.307zm7.007 6.387a.75.75 0 10-1.22-.872l-3.236 4.53L9.53 12.22a.75.75 0 00-1.06 1.06l2.25 2.25a.75.75 0 001.14-.094l3.75-5.25z" clipRule="evenodd" />
          </svg>
          <h1 className="text-lg font-bold text-gray-900 dark:text-white">Verified GRC Trust Badge</h1>
        </div>
        <p className="text-sm text-gray-500 dark:text-gray-400">This badge is legitimate and reflects the most recent scan result for the URL below.</p>

        {/* Score card */}
        <div className={`border rounded-2xl p-6 flex flex-col items-center gap-1 shadow-sm ${bg}`} data-testid="verification-score-card">
          <span className={`text-6xl font-extrabold ${text}`}>{data.trust_score}</span>
          <span className={`text-base font-bold ${text}`}>{data.score_label}</span>
          <span className="text-xs text-gray-500 dark:text-gray-400 mt-1">GRC Trust Score</span>
        </div>

        {/* Details */}
        <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded-2xl p-5 space-y-3 text-sm shadow-sm" data-testid="verification-details">
          {[
            { label: 'Scanned URL', value: <a href={data.url} target="_blank" rel="noopener noreferrer" className="text-blue-600 dark:text-blue-400 hover:underline break-all">{data.url}</a> },
            { label: 'Scan Date', value: <span className="text-gray-600 dark:text-gray-400">{new Date(data.scan_date).toLocaleString()}</span> },
            { label: 'Findings', value: <span className="text-gray-600 dark:text-gray-400">{data.findings_summary}</span> },
            { label: 'Scan ID', value: <span className="font-mono text-xs text-gray-400 dark:text-gray-500 break-all">{data.scan_id}</span> },
          ].map(({ label, value }) => (
            <div key={label}>
              <p className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-0.5">{label}</p>
              {value}
            </div>
          ))}
        </div>

        <div className="text-center">
          <Link to="/" className="inline-flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 dark:bg-blue-500 dark:hover:bg-blue-600 text-white text-sm font-semibold rounded-xl shadow-sm transition-colors">
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 19.5L3 12m0 0l7.5-7.5M3 12h18" />
            </svg>
            Back to GRC Trust Score Platform
          </Link>
        </div>
      </div>
    </div>
  );
}
