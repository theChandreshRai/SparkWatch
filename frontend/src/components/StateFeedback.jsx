import { AlertCircle, RefreshCw, Inbox } from 'lucide-react'

export function EmptyState({ icon: Icon = Inbox, title, message }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-bg px-4 py-10 text-center">
      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-surface text-ink-secondary shadow-card">
        <Icon className="h-5 w-5" strokeWidth={1.75} aria-hidden="true" />
      </div>
      {title ? <p className="mt-3 text-sm font-medium text-ink">{title}</p> : null}
      <p className="mt-1 max-w-sm text-sm text-ink-secondary">
        {message || 'No records are available yet.'}
      </p>
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center rounded-xl border border-border bg-danger-tint px-4 py-8 text-center"
    >
      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-surface text-danger shadow-card">
        <AlertCircle className="h-5 w-5" strokeWidth={1.75} aria-hidden="true" />
      </div>
      <p className="mt-3 text-sm font-medium text-ink">
        {message || 'Something went wrong while loading this data.'}
      </p>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 inline-flex items-center gap-1.5 rounded-xl border border-border bg-surface px-3.5 py-2 text-sm font-medium text-ink transition-colors duration-150 hover:bg-bg"
        >
          <RefreshCw className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
          <span>Try again</span>
        </button>
      ) : null}
    </div>
  )
}
