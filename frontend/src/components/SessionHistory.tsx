import { Link } from 'react-router-dom';
import { ScanHistoryEntry } from '../types';

interface SessionHistoryProps {
  history: ScanHistoryEntry[];
}

function scoreColor(score: number) {
  if (score >= 70) return 'bg-green-500';
  if (score >= 40) return 'bg-yellow-500';
  return 'bg-red-500';
}

export default function SessionHistory({ history }: SessionHistoryProps) {
  // Filter out placeholder entries (url is empty while scan is in progress)
  const completed = history.filter((e) => e.url);

  if (completed.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-center">
        <svg className="h-8 w-8 text-gray-300 dark:text-gray-600 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
        </svg>
        <p className="text-xs text-gray-400 dark:text-gray-500">No scans yet this session</p>
      </div>
    );
  }

  return (
    <ul className="space-y-2 max-h-80 overflow-y-auto pr-1">
      {completed.map((entry) => (
        <li key={entry.scanId}>
          <Link
            to={`/report/${entry.scanId}`}
            className="flex items-center gap-3 p-2.5 rounded-xl border border-gray-100 dark:border-gray-700 bg-gray-50 dark:bg-gray-800 hover:bg-blue-50 dark:hover:bg-blue-950/30 hover:border-blue-200 dark:hover:border-blue-800 transition-all duration-150 group"
          >
            {/* Score dot */}
            <span className={`h-2.5 w-2.5 rounded-full shrink-0 ${scoreColor(entry.trustScore)}`} aria-hidden="true" />

            <div className="min-w-0 flex-1">
              <p className="text-xs font-medium text-gray-800 dark:text-gray-200 truncate group-hover:text-blue-700 dark:group-hover:text-blue-300 transition-colors" title={entry.url}>
                {entry.url.replace(/^https?:\/\//, '')}
              </p>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="text-xs font-bold text-gray-700 dark:text-gray-300">{entry.trustScore}</span>
                <span className="text-xs text-gray-400 dark:text-gray-500">{entry.scoreLabel}</span>
              </div>
            </div>

            <span className="text-xs text-gray-400 dark:text-gray-500 shrink-0">
              {new Date(entry.scannedAt).toLocaleDateString()}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
