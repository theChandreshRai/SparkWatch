const ACCENT_STYLES = {
  electricity: {
    iconWrap: 'bg-electricity-tint text-[#9A6612] dark:text-electricity',
    badgeDot: 'bg-electricity',
  },
  water: {
    iconWrap: 'bg-water-tint text-[#24648B] dark:text-water',
    badgeDot: 'bg-water',
  },
  brand: {
    iconWrap: 'bg-brand-tint text-brand-hover dark:text-brand',
    badgeDot: 'bg-brand',
  },
  danger: {
    iconWrap: 'bg-danger-tint text-[#A83B3B] dark:text-danger',
    badgeDot: 'bg-danger',
  },
}

/**
 * Reusable KPI summary card for the dashboard and overview headers.
 */
export default function StatCard({
  title,
  value,
  unit,
  comparison,
  icon: Icon,
  accent = 'brand',
  subtitle,
  loading = false,
}) {
  const style = ACCENT_STYLES[accent] || ACCENT_STYLES.brand

  if (loading) {
    return (
      <div
        className="rounded-2xl border border-border bg-surface p-5 shadow-card"
        aria-busy="true"
        aria-label={`Loading ${title || 'statistic'}`}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="h-4 w-28 animate-pulse rounded bg-border" />
          <div className="h-9 w-9 animate-pulse rounded-xl bg-border" />
        </div>
        <div className="mt-4 h-8 w-24 animate-pulse rounded bg-border" />
        <div className="mt-2 h-3.5 w-32 animate-pulse rounded bg-border" />
      </div>
    )
  }

  const displayValue = value === null || value === undefined || value === '' ? '—' : value

  return (
    <div className="rounded-2xl border border-border bg-surface p-5 shadow-card transition-all duration-200 hover:shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-medium text-ink-secondary">{title}</p>
        {Icon ? (
          <div
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${style.iconWrap}`}
            aria-hidden="true"
          >
            <Icon className="h-[18px] w-[18px]" strokeWidth={1.75} />
          </div>
        ) : null}
      </div>

      <div className="mt-3 flex flex-wrap items-baseline gap-x-1.5 gap-y-1">
        <span className="text-2xl font-semibold tracking-tight text-ink tabular-nums">
          {displayValue}
        </span>
        {unit ? (
          <span className="text-sm font-medium text-ink-secondary">{unit}</span>
        ) : null}
        {comparison ? (
          <span className="text-xs text-ink-secondary">({comparison})</span>
        ) : null}
      </div>

      {subtitle ? (
        <p className="mt-1.5 text-xs text-ink-secondary">{subtitle}</p>
      ) : null}
    </div>
  )
}
