/**
 * SparkWatch brand mark: a sage-green rounded square with a combined
 * lightning bolt and water drop, paired with the "SparkWatch" wordmark.
 */
export default function Logo({ showTagline = false, inverted = false }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl transition-colors duration-200 ${
          inverted ? 'bg-white/15 text-white ring-1 ring-white/25' : 'bg-brand text-white shadow-sm'
        }`}
        aria-hidden="true"
      >
        <svg
          viewBox="0 0 24 24"
          className="h-5 w-5"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.85"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          {/* Outer water droplet silhouette */}
          <path d="M12 2.75C12 2.75 6.25 9.4 6.25 14a5.75 5.75 0 0 0 11.5 0c0-4.6-5.75-11.25-5.75-11.25Z" />
          {/* Inner lightning bolt */}
          <path d="M12.6 9.5 10.3 13.4h2.4l-.8 3.6 2.8-4.2h-2.3l.2-3.3Z" fill="currentColor" stroke="none" />
        </svg>
      </div>
      <div className="min-w-0">
        <span
          className={`block text-base font-semibold tracking-tight leading-tight ${
            inverted ? 'text-white' : 'text-ink'
          }`}
        >
          SparkWatch
        </span>
        {showTagline ? (
          <span
            className={`block text-xs leading-tight ${
              inverted ? 'text-white/80' : 'text-ink-secondary'
            }`}
          >
            See every unit. Save every drop.
          </span>
        ) : null}
      </div>
    </div>
  )
}
