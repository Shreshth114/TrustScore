import { useSessionState } from '../hooks/useSessionState';
import URLInputForm from '../components/URLInputForm';
import PrivacyNotice from '../components/PrivacyNotice';
import SessionHistory from '../components/SessionHistory';

export default function LandingPage() {
  const { history, scanCount, sessionToken, addScan, incrementCount } = useSessionState();

  const handleScanStarted = (scanId: string) => {
    addScan({ scanId, url: '', trustScore: 0, scoreLabel: '', scannedAt: new Date().toISOString() });
  };

  return (
    <main className="min-h-[calc(100vh-3.5rem)] bg-gray-50 dark:bg-gray-950">
      {/* Hero gradient band */}
      <div className="bg-gradient-to-br from-blue-600 via-blue-700 to-indigo-800 dark:from-blue-800 dark:via-blue-900 dark:to-indigo-950 px-4 py-14 text-center">
        <div className="max-w-2xl mx-auto animate-slide-up">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-200 bg-blue-500/30 rounded-full px-3 py-1 mb-4">
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75L11.25 15 15 9.75m-3-7.036A11.959 11.959 0 013.598 6 11.99 11.99 0 003 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285z" />
            </svg>
            Free · No account required
          </span>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-white mb-3 tracking-tight">
            Know your GRC posture<br className="hidden sm:block" /> in seconds
          </h1>
          <p className="text-blue-100 text-base sm:text-lg max-w-xl mx-auto">
            Scan any website and get an instant Governance, Risk &amp; Compliance score with actionable findings.
          </p>
        </div>
      </div>

      {/* Main content */}
      <div className="max-w-5xl mx-auto px-4 -mt-6 pb-16">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

          {/* Scan card — spans 2 cols */}
          <div className="lg:col-span-2 animate-slide-up" style={{ animationDelay: '60ms' }}>
            <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-lg border border-gray-200 dark:border-gray-700 p-6">
              <h2 className="text-base font-bold text-gray-900 dark:text-white mb-1">Scan a website</h2>
              <p className="text-sm text-gray-500 dark:text-gray-400 mb-4">Enter any public URL to analyse its security &amp; compliance signals.</p>
              <URLInputForm
                scanCount={scanCount}
                sessionToken={sessionToken}
                onScanStarted={handleScanStarted}
                incrementCount={incrementCount}
              />
            </div>

            {/* Feature pills */}
            <div className="mt-4 flex flex-wrap gap-2">
              {['TLS / HTTPS check', 'Security headers', 'Privacy policy', 'Cookie consent', 'robots.txt', 'AI explanations'].map((f) => (
                <span key={f} className="text-xs text-gray-600 dark:text-gray-400 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-full px-3 py-1 shadow-sm">
                  {f}
                </span>
              ))}
            </div>

            <PrivacyNotice />
          </div>

          {/* Session history sidebar */}
          <aside className="animate-slide-up" style={{ animationDelay: '120ms' }}>
            <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-lg border border-gray-200 dark:border-gray-700 p-5 h-full">
              <div className="flex items-center gap-2 mb-4">
                <svg className="h-4 w-4 text-gray-400 dark:text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <h2 className="text-sm font-bold text-gray-700 dark:text-gray-300">Session History</h2>
              </div>
              <SessionHistory history={history} />
            </div>
          </aside>

        </div>
      </div>
    </main>
  );
}
