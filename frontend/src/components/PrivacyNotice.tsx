export default function PrivacyNotice() {
  return (
    <div className="mt-4 flex items-start gap-2 text-xs text-gray-500 dark:text-gray-400 border border-gray-200 dark:border-gray-700 rounded-xl px-3 py-2.5 bg-gray-50 dark:bg-gray-800/50">
      <svg className="h-3.5 w-3.5 mt-0.5 shrink-0 text-gray-400 dark:text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
        <path strokeLinecap="round" strokeLinejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 10-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 002.25-2.25v-6.75a2.25 2.25 0 00-2.25-2.25H6.75a2.25 2.25 0 00-2.25 2.25v6.75a2.25 2.25 0 002.25 2.25z" />
      </svg>
      <span>
        <strong className="text-gray-600 dark:text-gray-300">Privacy:</strong> Submitted URLs and scan results are used solely to generate reports. Data is not shared with third parties and is discarded when your session ends.
      </span>
    </div>
  );
}
