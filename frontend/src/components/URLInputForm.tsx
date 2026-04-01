import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import ExampleWebsites from './ExampleWebsites';
import { API_BASE } from '../config';

interface URLInputFormProps {
  scanCount: number;
  sessionToken: string;
  onScanStarted: (scanId: string) => void;
  incrementCount: () => void;
}

function validateURL(url: string): string | null {
  if (!url.trim()) return 'Please enter a URL';
  if (!url.startsWith('http://') && !url.startsWith('https://')) {
    return 'URL must start with http:// or https://';
  }
  const withoutScheme = url.replace(/^https?:\/\//, '');
  const hostname = withoutScheme.split('/')[0].split('?')[0].split('#')[0];
  if (!hostname.includes('.')) return 'Please enter a valid hostname';
  return null;
}

async function submitScan(url: string, sessionToken: string) {
  const response = await fetch(`${API_BASE}/scan`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'x-session-token': sessionToken,
    },
    body: JSON.stringify({ url }),
  });
  return response;
}

export default function URLInputForm({
  scanCount,
  sessionToken,
  onScanStarted,
  incrementCount,
}: URLInputFormProps) {
  const navigate = useNavigate();
  const [url, setUrl] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const rateLimitReached = scanCount >= 10;

  const runScan = async (targetUrl: string) => {
    setServerError(null);
    setValidationError(null);
    if (rateLimitReached) return;

    const error = validateURL(targetUrl);
    if (error) { setValidationError(error); return; }

    setIsLoading(true);
    try {
      const response = await submitScan(targetUrl, sessionToken);
      if (response.ok) {
        const report = await response.json();
        // /scan returns the full report directly — store it and navigate
        const scanId: string = report.scan_id;
        // Cache the report in sessionStorage so ReportPage can read it instantly
        sessionStorage.setItem(`grc_report_${scanId}`, JSON.stringify(report));
        incrementCount();
        onScanStarted(scanId);
        navigate(`/report/${scanId}`);
      } else {
        const data = await response.json().catch(() => ({}));
        setServerError(data.detail || `Request failed with status ${response.status}`);
      }
    } catch {
      setServerError('Network error — please check your connection and try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runScan(url);
  };

  const handleExampleSelect = (exampleUrl: string) => {
    setUrl(exampleUrl);
    setValidationError(null);
    setServerError(null);
    runScan(exampleUrl);
  };

  return (
    <div>
      <form onSubmit={handleSubmit} noValidate>
        <label htmlFor="url-input" className="block text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">
          Website URL
        </label>

        <div className="flex gap-2">
          {/* Input with globe icon */}
          <div className="relative flex-1">
            <span className="absolute inset-y-0 left-3 flex items-center pointer-events-none text-gray-400 dark:text-gray-500">
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 21a9.004 9.004 0 008.716-6.747M12 21a9.004 9.004 0 01-8.716-6.747M12 21c2.485 0 4.5-4.03 4.5-9S14.485 3 12 3m0 18c-2.485 0-4.5-4.03-4.5-9S9.515 3 12 3m0 0a8.997 8.997 0 017.843 4.582M12 3a8.997 8.997 0 00-7.843 4.582m15.686 0A11.953 11.953 0 0112 10.5c-2.998 0-5.74-1.1-7.843-2.918m15.686 0A8.959 8.959 0 0121 12c0 .778-.099 1.533-.284 2.253m0 0A17.919 17.919 0 0112 16.5c-3.162 0-6.133-.815-8.716-2.247m0 0A9.015 9.015 0 013 12c0-1.605.42-3.113 1.157-4.418" />
              </svg>
            </span>
            <input
              id="url-input"
              type="url"
              value={url}
              onChange={(e) => { setUrl(e.target.value); if (validationError) setValidationError(null); }}
              placeholder="https://yourstartup.com"
              disabled={rateLimitReached || isLoading}
              className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-sm text-gray-900 dark:text-gray-100 placeholder-gray-400 dark:placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 dark:focus:ring-blue-400 disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
              aria-describedby={validationError || serverError ? 'url-error' : undefined}
              aria-invalid={!!(validationError || serverError)}
            />
          </div>

          <button
            type="submit"
            disabled={rateLimitReached || isLoading}
            className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 dark:bg-blue-500 dark:hover:bg-blue-600 text-white text-sm font-semibold rounded-xl shadow-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-150 flex items-center gap-2 whitespace-nowrap"
          >
            {isLoading ? (
              <>
                <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24" aria-hidden="true">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
                </svg>
                Scanning…
              </>
            ) : (
              <>
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 5.196a7.5 7.5 0 0010.607 10.607z" />
                </svg>
                Scan
              </>
            )}
          </button>
        </div>

        {(validationError || serverError) && (
          <p id="url-error" role="alert" className="mt-2 text-sm text-red-600 dark:text-red-400 flex items-center gap-1">
            <svg className="h-4 w-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
            </svg>
            {validationError || serverError}
          </p>
        )}

        {rateLimitReached && (
          <p className="mt-2 text-sm text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg px-3 py-2">
            Session scan limit reached (10/10). No further scans can be initiated this session.
          </p>
        )}
      </form>

      <ExampleWebsites onSelect={handleExampleSelect} disabled={rateLimitReached || isLoading} />
    </div>
  );
}
