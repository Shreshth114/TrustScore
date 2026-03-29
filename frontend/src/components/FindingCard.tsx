// Requirements: 4.5, 8.1–8.3

import { FindingDTO } from '../types';

interface FindingCardProps {
  finding: FindingDTO;
}

const SEVERITY_CONFIG: Record<FindingDTO['severity'], {
  card: string; badge: string; icon: React.ReactNode;
}> = {
  Critical: {
    card: 'border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/30',
    badge: 'bg-red-600 text-white',
    icon: (
      <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
      </svg>
    ),
  },
  High: {
    card: 'border-orange-200 dark:border-orange-900 bg-orange-50 dark:bg-orange-950/30',
    badge: 'bg-orange-500 text-white',
    icon: (
      <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
      </svg>
    ),
  },
  Medium: {
    card: 'border-yellow-200 dark:border-yellow-900 bg-yellow-50 dark:bg-yellow-950/30',
    badge: 'bg-yellow-400 text-gray-900',
    icon: (
      <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
      </svg>
    ),
  },
  Low: {
    card: 'border-blue-200 dark:border-blue-900 bg-blue-50 dark:bg-blue-950/30',
    badge: 'bg-blue-500 text-white',
    icon: (
      <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
        <path strokeLinecap="round" strokeLinejoin="round" d="M11.25 11.25l.041-.02a.75.75 0 011.063.852l-.708 2.836a.75.75 0 001.063.853l.041-.021M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9-3.75h.008v.008H12V8.25z" />
      </svg>
    ),
  },
};

export default function FindingCard({ finding }: FindingCardProps) {
  const cfg = SEVERITY_CONFIG[finding.severity];

  return (
    <div
      className={`rounded-2xl border p-4 space-y-3 shadow-sm hover:shadow-md transition-shadow ${cfg.card}`}
      data-testid="finding-card"
      data-severity={finding.severity}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-sm font-semibold text-gray-900 dark:text-gray-100">{finding.title}</h3>
        <span className={`shrink-0 inline-flex items-center gap-1 text-xs font-bold px-2 py-0.5 rounded-full ${cfg.badge}`} aria-label={`Severity: ${finding.severity}`}>
          {cfg.icon}
          {finding.severity}
        </span>
      </div>

      {/* Description */}
      <p className="text-sm text-gray-700 dark:text-gray-300">{finding.description}</p>

      {/* AI Insight */}
      {finding.explanation && finding.explanation !== finding.remediation && (
        <div className="border-l-4 border-blue-400 dark:border-blue-500 bg-blue-50 dark:bg-blue-950/40 rounded-r-xl pl-3 pr-3 py-2.5">
          <div className="flex items-center gap-1.5 mb-1">
            <svg className="h-3.5 w-3.5 text-blue-500 dark:text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
            </svg>
            <span className="text-xs font-semibold text-blue-600 dark:text-blue-400 uppercase tracking-wide">AI Insight</span>
          </div>
          <p className="text-sm text-gray-800 dark:text-gray-200">{finding.explanation}</p>
        </div>
      )}

      {/* Remediation */}
      {finding.remediation && (
        <div className="flex items-start gap-2">
          <svg className="h-4 w-4 mt-0.5 shrink-0 text-gray-400 dark:text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" d="M11.42 15.17L17.25 21A2.652 2.652 0 0021 17.25l-5.877-5.877M11.42 15.17l2.496-3.03c.317-.384.74-.626 1.208-.766M11.42 15.17l-4.655 5.653a2.548 2.548 0 11-3.586-3.586l6.837-5.63m5.108-.233c.55-.164 1.163-.188 1.743-.14a4.5 4.5 0 004.486-6.336l-3.276 3.277a3.004 3.004 0 01-2.25-2.25l3.276-3.276a4.5 4.5 0 00-6.336 4.486c.091 1.076-.071 2.264-.904 2.95l-.102.085m-1.745 1.437L5.909 7.5H4.5L2.25 3.75l1.5-1.5L7.5 4.5v1.409l4.26 4.26m-1.745 1.437l1.745-1.437m6.615 8.206L15.75 15.75M4.867 19.125h.008v.008h-.008v-.008z" />
          </svg>
          <p className="text-sm text-gray-600 dark:text-gray-400">{finding.remediation}</p>
        </div>
      )}
    </div>
  );
}
