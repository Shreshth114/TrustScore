import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { API_BASE } from '../config';

interface StatusTrackerProps {
  scanId: string;
}

type ScanStatus = 'Queued' | 'Scanning' | 'Analyzing' | 'Completed' | 'Failed';

interface StatusResponse {
  status: ScanStatus;
  error_message?: string;
}

const STEPS: { key: ScanStatus; label: string; desc: string }[] = [
  { key: 'Queued',    label: 'Queued',    desc: 'Waiting to start…' },
  { key: 'Scanning',  label: 'Scanning',  desc: 'Fetching headers, TLS, and HTML…' },
  { key: 'Analyzing', label: 'Analyzing', desc: 'Computing GRC scores…' },
];

const ORDER: Record<ScanStatus, number> = { Queued: 0, Scanning: 1, Analyzing: 2, Completed: 3, Failed: -1 };

export default function StatusTracker({ scanId }: StatusTrackerProps) {
  const navigate = useNavigate();
  const [status, setStatus] = useState<ScanStatus>('Queued');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    const poll = async () => {
      try {
        const res = await fetch(`${API_BASE}/scans/${scanId}/status`);
        if (!res.ok) { setErrorMessage(`Failed to fetch status (HTTP ${res.status})`); setStatus('Failed'); return; }
        const data: StatusResponse = await res.json();
        setStatus(data.status);
        if (data.status === 'Completed') navigate(`/report/${scanId}`);
        else if (data.status === 'Failed') setErrorMessage(data.error_message || 'Scan failed due to an unknown error.');
      } catch {
        setErrorMessage('Network error while checking scan status.');
        setStatus('Failed');
      }
    };
    poll();
    const id = setInterval(poll, 2000);
    return () => clearInterval(id);
  }, [scanId, navigate]);

  if (status === 'Failed') {
    return (
      <div role="alert" className="flex items-start gap-2 text-sm text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-xl px-4 py-3">
        <svg className="h-4 w-4 mt-0.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
        </svg>
        {errorMessage || 'Scan failed.'}
      </div>
    );
  }

  const currentOrder = ORDER[status];

  return (
    <div className="w-full space-y-4" aria-live="polite" aria-busy="true">
      {/* Spinner */}
      <div className="flex justify-center">
        <svg className="animate-spin h-12 w-12 text-blue-600 dark:text-blue-400" fill="none" viewBox="0 0 24 24" aria-hidden="true">
          <circle className="opacity-20" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-80" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
        </svg>
      </div>

      {/* Step indicators */}
      <div className="space-y-2">
        {STEPS.map((step) => {
          const done = currentOrder > ORDER[step.key];
          const active = status === step.key;
          return (
            <div key={step.key} className={`flex items-center gap-3 text-sm transition-opacity duration-300 ${done || active ? 'opacity-100' : 'opacity-30'}`}>
              <span className={`h-5 w-5 rounded-full flex items-center justify-center shrink-0 ${done ? 'bg-green-500' : active ? 'bg-blue-600 dark:bg-blue-500' : 'bg-gray-200 dark:bg-gray-700'}`}>
                {done ? (
                  <svg className="h-3 w-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3} aria-hidden="true">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
                  </svg>
                ) : (
                  <span className={`h-2 w-2 rounded-full ${active ? 'bg-white animate-pulse' : 'bg-gray-400 dark:bg-gray-500'}`} />
                )}
              </span>
              <div>
                <span className={`font-semibold ${active ? 'text-blue-700 dark:text-blue-300' : done ? 'text-green-700 dark:text-green-400' : 'text-gray-500 dark:text-gray-400'}`}>{step.label}</span>
                {active && <span className="ml-2 text-xs text-gray-500 dark:text-gray-400">{step.desc}</span>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
