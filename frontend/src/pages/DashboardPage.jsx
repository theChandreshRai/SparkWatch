import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Zap, Droplets, AlertTriangle, Gauge, Bell, ArrowRight } from 'lucide-react'
import StatCard from '../components/StatCard.jsx'
import UsageChart from '../components/UsageChart.jsx'
import { SeverityBadge } from '../components/Badges.jsx'
import { EmptyState, ErrorState } from '../components/StateFeedback.jsx'
import { getDashboardSummary } from '../services/dataSource.js'
import { formatISTDateTime, formatNumber } from '../utils/formatters.js'
import { useAuth } from '../context/AuthContext.jsx'

export default function DashboardPage() {
  const { user } = useAuth()
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadSummary = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await getDashboardSummary()
      setSummary(data || {})
    } catch (err) {
      setError(err?.message || 'Unable to load dashboard summary.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadSummary()
  }, [loadSummary])

  const latestAlerts = Array.isArray(summary?.latestAlerts) ? summary.latestAlerts.slice(0, 3) : []
  const reportingMeters = summary?.reportingMetersCount ?? 0
  const totalMeters = summary?.totalMetersCount ?? 0
  const averageScope = user?.role === 'resident' ? 'Last' : user?.role === 'manager' ? 'Building' : 'Campus'

  return (
    <div className="space-y-6">
      {error ? (
        <ErrorState message={error} onRetry={loadSummary} />
      ) : (
        /* Top KPI row */
        <section
          aria-label="Today summary metrics"
          className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
        >
          <StatCard
            title="Electricity Today"
            value={loading ? null : formatNumber(summary?.electricityTodayKwh ?? 0, 1)}
            unit="kWh"
            comparison={`${averageScope} 14-day avg: ${summary?.electricity14DayAverage == null ? 'no readings' : `${formatNumber(summary.electricity14DayAverage, 1)} kWh/day`}`}
            icon={Zap}
            accent="electricity"
            subtitle="Interval usage since 00:00 IST"
            loading={loading}
          />
          <StatCard
            title="Water Today"
            value={loading ? null : formatNumber(summary?.waterTodayLitres ?? 0, 0)}
            unit="litres"
            comparison={`${averageScope} 14-day avg: ${summary?.water14DayAverage == null ? 'no readings' : `${formatNumber(summary.water14DayAverage, 1)} litres/day`}`}
            icon={Droplets}
            accent="water"
            subtitle="Interval usage since 00:00 IST"
            loading={loading}
          />
          <StatCard
            title="Active Alerts"
            value={loading ? null : summary?.activeAlertsCount ?? 0}
            icon={AlertTriangle}
            accent="danger"
            subtitle="New and acknowledged alerts across visible meters"
            loading={loading}
          />
          <StatCard
            title="Meters Reporting"
            value={loading ? null : `${reportingMeters} / ${totalMeters}`}
            icon={Gauge}
            accent="brand"
            subtitle="Latest reading within 2 hours"
            loading={loading}
          />
        </section>
      )}

      {/* Usage chart + Latest alerts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="min-w-0 lg:col-span-8">
          <UsageChart />
        </div>

        <section
          aria-label="Latest alerts"
          className="flex min-w-0 flex-col rounded-2xl border border-border bg-surface p-5 shadow-card lg:col-span-4"
        >
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-ink">Latest alerts</h2>
              <p className="text-xs text-ink-secondary">Most recent flagged events</p>
            </div>
            <Link
              to="/alerts"
              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-brand-hover transition-colors duration-150 hover:bg-brand-tint dark:text-brand"
            >
              <span>View all</span>
              <ArrowRight className="h-3.5 w-3.5" strokeWidth={1.75} aria-hidden="true" />
            </Link>
          </div>

          <div className="mt-4 flex-1">
            {loading ? (
              <div className="space-y-3" aria-busy="true">
                {[1, 2, 3].map((idx) => (
                  <div key={idx} className="rounded-xl border border-border p-3.5">
                    <div className="h-4 w-20 animate-pulse rounded bg-border" />
                    <div className="mt-2 h-3.5 w-44 animate-pulse rounded bg-border" />
                    <div className="mt-2 h-3 w-full animate-pulse rounded bg-border" />
                  </div>
                ))}
              </div>
            ) : error ? (
              <ErrorState message={error} onRetry={loadSummary} />
            ) : latestAlerts.length === 0 ? (
              <EmptyState
                icon={Bell}
                title="No alerts yet"
                message="Newly reported readings will appear here if an anomaly rule flags them."
              />
            ) : (
              <ul className="space-y-3">
                {latestAlerts.map((alert) => (
                  <li
                    key={alert.id}
                    className="rounded-xl border border-border bg-bg p-3.5 transition-colors duration-150 hover:bg-surface"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <SeverityBadge severity={alert.severity} />
                      <span className="text-[11px] text-ink-secondary">
                        {formatISTDateTime(alert.reading_timestamp_utc || alert.created_at)}
                      </span>
                    </div>
                    <p className="mt-2 text-xs font-medium text-ink">
                      {alert.meter_label || 'Unknown meter'}
                    </p>
                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-ink-secondary">
                      {alert.message || 'Anomaly detected.'}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}
