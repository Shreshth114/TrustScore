import { useParams, Link } from 'react-router-dom';
import StatusTracker from '../components/StatusTracker';

export default function ScanProgressPage() {
  const { scanId } = useParams<{ scanId: string }>();

  if (!scanId) {
    return (
      <div className="min-h-[calc(100vh-3.5rem)] flex items-center justify-center">
        <p className="text-red-600 dark:text-red-400">Invalid scan ID.</p>
      </div>
    );
  }

  return (
    <div data-testid="scan-progress-page" className="min-h-[calc(100vh-3.5rem)] flex flex-col items-center justify-center gap-8 px-4 bg-gray-50 dark:bg-gray-950">
      <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-lg border border-gray-200 dark:border-gray-700 p-10 flex flex-col items-center gap-6 w-full max-w-sm animate-slide-up">
        <h1 className="text-xl font-bold text-gray-800 dark:text-white">Scanning in Progress</h1>
        <StatusTracker scanId={scanId} />
        <Link to="/" className="text-sm text-blue-600 dark:text-blue-400 hover:underline">
          ← Cancel &amp; go home
        </Link>
      </div>
    </div>
  );
}
