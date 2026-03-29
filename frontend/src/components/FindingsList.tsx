// Requirements: 4.4

import { FindingDTO } from '../types';
import FindingCard from './FindingCard';

interface FindingsListProps {
  findings: FindingDTO[];
}

const SEVERITY_ORDER: Record<FindingDTO['severity'], number> = { Critical: 0, High: 1, Medium: 2, Low: 3 };
const SEVERITY_LABELS: FindingDTO['severity'][] = ['Critical', 'High', 'Medium', 'Low'];

const SEVERITY_HEADER: Record<FindingDTO['severity'], string> = {
  Critical: 'text-red-700 dark:text-red-400 bg-red-100 dark:bg-red-900/40',
  High:     'text-orange-700 dark:text-orange-400 bg-orange-100 dark:bg-orange-900/40',
  Medium:   'text-yellow-700 dark:text-yellow-400 bg-yellow-100 dark:bg-yellow-900/40',
  Low:      'text-blue-700 dark:text-blue-400 bg-blue-100 dark:bg-blue-900/40',
};

export default function FindingsList({ findings }: FindingsListProps) {
  const sorted = [...findings].sort((a, b) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity]);

  if (sorted.length === 0) {
    return (
      <div className="flex flex-col items-center py-10 text-center" data-testid="findings-empty">
        <svg className="h-10 w-10 text-green-400 dark:text-green-500 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p className="text-sm font-semibold text-green-700 dark:text-green-400">No findings detected</p>
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">This site passed all checks.</p>
      </div>
    );
  }

  const groups = SEVERITY_LABELS
    .map((s) => ({ severity: s, items: sorted.filter((f) => f.severity === s) }))
    .filter((g) => g.items.length > 0);

  return (
    <div className="space-y-6" data-testid="findings-list">
      {groups.map(({ severity, items }) => (
        <section key={severity} aria-label={`${severity} findings`}>
          <div className="flex items-center gap-2 mb-3">
            <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full ${SEVERITY_HEADER[severity]}`}>
              {severity}
            </span>
            <span className="text-xs text-gray-400 dark:text-gray-500">{items.length} {items.length === 1 ? 'issue' : 'issues'}</span>
          </div>
          <div className="space-y-3">
            {items.map((f) => <FindingCard key={f.finding_id} finding={f} />)}
          </div>
        </section>
      ))}
    </div>
  );
}
