interface ExampleWebsitesProps {
  onSelect: (url: string) => void;
  disabled?: boolean;
}

const EXAMPLES = [
  {
    url: 'https://github.com',
    label: 'High Trust Example',
    description: 'Well-configured HTTPS site',
    color: 'green' as const,
  },
  {
    url: 'https://google.com',
    label: 'Moderate Score Example',
    description: 'Major site, some headers missing',
    color: 'yellow' as const,
  },
  {
    url: 'http://http.badssl.com',
    label: 'Insecure Example',
    description: 'Plain HTTP, no TLS',
    color: 'red' as const,
  },
];

const COLOR_STYLES = {
  green: {
    card: 'border-green-200 dark:border-green-800 hover:border-green-400 dark:hover:border-green-600 hover:bg-green-50 dark:hover:bg-green-950/40',
    dot: 'bg-green-500',
    label: 'text-green-700 dark:text-green-400',
  },
  yellow: {
    card: 'border-yellow-200 dark:border-yellow-800 hover:border-yellow-400 dark:hover:border-yellow-600 hover:bg-yellow-50 dark:hover:bg-yellow-950/40',
    dot: 'bg-yellow-500',
    label: 'text-yellow-700 dark:text-yellow-400',
  },
  red: {
    card: 'border-red-200 dark:border-red-800 hover:border-red-400 dark:hover:border-red-600 hover:bg-red-50 dark:hover:bg-red-950/40',
    dot: 'bg-red-500',
    label: 'text-red-700 dark:text-red-400',
  },
};

export default function ExampleWebsites({ onSelect, disabled }: ExampleWebsitesProps) {
  return (
    <div className="mt-5">
      <p className="text-xs text-gray-500 dark:text-gray-400 mb-3">
        Don't have a website? Try one of these examples:
      </p>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {EXAMPLES.map((ex) => {
          const s = COLOR_STYLES[ex.color];
          return (
            <button
              key={ex.url}
              type="button"
              onClick={() => onSelect(ex.url)}
              disabled={disabled}
              className={`text-left rounded-xl border bg-white dark:bg-gray-800 p-3 shadow-sm cursor-pointer transition-all duration-150 disabled:opacity-50 disabled:cursor-not-allowed ${s.card}`}
            >
              <div className="flex items-center gap-2 mb-1">
                <span className={`h-2 w-2 rounded-full shrink-0 ${s.dot}`} aria-hidden="true" />
                <span className={`text-xs font-semibold ${s.label}`}>{ex.label}</span>
              </div>
              <p className="text-xs font-mono text-gray-700 dark:text-gray-300 truncate">{ex.url}</p>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{ex.description}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
}
