import { useCallback, useEffect, useMemo, useState } from 'react'
import { Bell, FilterX } from 'lucide-react'
import { getAlerts, updateAlertStatus } from '../services/dataSource.js'
import { useAuth } from '../context/AuthContext.jsx'
import { formatISTDateTime } from '../utils/formatters.js'
import { AlertStatusBadge, SeverityBadge } from '../components/Badges.jsx'
import { EmptyState, ErrorState } from '../components/StateFeedback.jsx'

const RULE_LABELS = {
  threshold_exceeded: 'High usage',
  rolling_zscore: 'Unusual change',
  night_usage: 'Night usage',
  possible_water_leak: 'Possible water leak',
}

function formatRule(rule) {
  return RULE_LABELS[rule] || rule || 'Rule'
}

export default function AlertsPage() {
  const { user } = useAuth()
  const isStaff = user?.role === 'admin' || user?.role === 'manager'
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [severityFilter, setSeverityFilter] = useState('all')
  const [updatingId, setUpdatingId] = useState(null)
  const [actionError, setActionError] = useState('')

  const loadAlerts = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const list = await getAlerts()
      setAlerts(Array.isArray(list) ? list : [])
    } catch (err) {
      setError(err?.message || 'Unable to load alerts.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAlerts()
  }, [loadAlerts])

  const filteredAlerts = useMemo(() => {
    return alerts.filter((alert) => {
      if (statusFilter !== 'all' && alert?.status !== statusFilter) return false
      if (severityFilter !== 'all' && alert?.severity !== severityFilter) return false
      return true
    })
  }, [alerts, statusFilter, severityFilter])

  const hasFilters = statusFilter !== 'all' || severityFilter !== 'all'

  async function changeStatus(alert) {
    const nextStatus = alert.status === 'new' ? 'acknowledged' : 'resolved'
    setUpdatingId(alert.id)
    setActionError('')
    try {
      const updated = await updateAlertStatus(alert.id, nextStatus)
      setAlerts((current) => current.map((item) => (
        item.id === alert.id ? { ...item, ...updated } : item
      )))
    } catch (err) {
      setActionError(err?.message || 'Unable to update alert.')
    } finally {
      setUpdatingId(null)
    }
  }

  function actionButton(alert) {
    if (!isStaff || alert.status === 'resolved') return null
    return (
      <button
        type="button"
        onClick={() => changeStatus(alert)}
        disabled={updatingId === alert.id}
        className="rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-medium text-brand-hover hover:bg-brand-tint disabled:opacity-50"
      >
        {updatingId === alert.id ? 'Saving...' : alert.status === 'new' ? 'Acknowledge' : 'Resolve'}
      </button>
    )
  }

  return (
    <div className="space-y-6">
      {/* Filters Bar */}
      <section
        aria-label="Filter alerts"
        className="rounded-2xl border border-border bg-surface p-5 shadow-card"
      >
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-4">
            <div>
              <label htmlFor="filter-status" className="block text-xs font-medium text-ink">
                Status
              </label>
              <select
                id="filter-status"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="mt-1.5 w-full min-w-[160px] rounded-xl border border-border bg-bg px-3 py-2 text-sm text-ink transition-colors duration-150 focus:border-brand focus:bg-surface"
              >
                <option value="all">All statuses</option>
                <option value="new">New</option>
                <option value="acknowledged">Acknowledged</option>
                <option value="resolved">Resolved</option>
              </select>
            </div>

            <div>
              <label htmlFor="filter-severity" className="block text-xs font-medium text-ink">
                Severity
              </label>
              <select
                id="filter-severity"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                className="mt-1.5 w-full min-w-[160px] rounded-xl border border-border bg-bg px-3 py-2 text-sm text-ink transition-colors duration-150 focus:border-brand focus:bg-surface"
              >
                <option value="all">All severities</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
          </div>

          <div className="flex items-center justify-between gap-3 sm:justify-end">
            <p className="text-xs text-ink-secondary">
              Showing {filteredAlerts.length} of {alerts.length} alerts
            </p>
            {hasFilters ? (
              <button
                type="button"
                onClick={() => {
                  setStatusFilter('all')
                  setSeverityFilter('all')
                }}
                className="inline-flex items-center gap-1.5 rounded-xl border border-border bg-bg px-3 py-1.5 text-xs font-medium text-ink transition-colors duration-150 hover:bg-surface"
              >
                <FilterX className="h-3.5 w-3.5" strokeWidth={1.75} aria-hidden="true" />
                <span>Clear</span>
              </button>
            ) : null}
          </div>
        </div>
      </section>

      {/* Alerts List / Table */}
      <section
        aria-label="Campus alerts list"
        className="rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6"
      >
        {actionError ? <p role="alert" className="mb-4 text-sm text-danger">{actionError}</p> : null}
        {loading ? (
          <div className="space-y-3" aria-busy="true">
            {[1, 2, 3, 4].map((row) => (
              <div key={row} className="h-14 animate-pulse rounded-xl bg-bg" />
            ))}
          </div>
        ) : error ? (
          <ErrorState message={error} onRetry={loadAlerts} />
        ) : filteredAlerts.length === 0 ? (
          <EmptyState
            icon={Bell}
            title={hasFilters ? 'No alerts match your filters' : 'No alerts found'}
            message={
              hasFilters
                ? 'Try clearing the status or severity filters to view all alerts.'
                : 'Your campus meters have not triggered any anomaly alerts.'
            }
          />
        ) : (
          <>
            {/* Mobile stacked cards */}
            <div className="space-y-3 md:hidden">
              {filteredAlerts.map((alert) => (
                <article
                  key={alert.id}
                  className="rounded-xl border border-border bg-bg p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <SeverityBadge severity={alert.severity} />
                    <AlertStatusBadge status={alert.status} />
                  </div>

                  <p className="mt-2.5 text-sm font-medium text-ink">
                    {alert.meter_label || 'Unknown meter'}
                  </p>

                  <p className="mt-1 text-xs leading-relaxed text-ink-secondary">
                    {alert.message || 'No details provided.'}
                  </p>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-2.5 text-[11px] text-ink-secondary">
                    <span className="rounded-md bg-surface px-2 py-0.5 font-medium text-ink">
                      {formatRule(alert.rule)}
                    </span>
                    <span title={`Saved ${formatISTDateTime(alert.created_at)}`}>{formatISTDateTime(alert.reading_timestamp_utc || alert.created_at)}</span>
                  </div>
                  {isStaff && alert.status !== 'resolved' ? <div className="mt-3">{actionButton(alert)}</div> : null}
                </article>
              ))}
            </div>

            {/* Tablet / Desktop table */}
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-border text-xs font-medium text-ink-secondary">
                    <th className="py-3 pr-4">Severity</th>
                    <th className="py-3 pr-4">Rule</th>
                    <th className="py-3 pr-4">Meter</th>
                    <th className="py-3 pr-4">Message</th>
                    <th className="py-3 pr-4">Reading time (IST)</th>
                    <th className="py-3">Status</th>
                    {isStaff ? <th className="py-3">Action</th> : null}
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {filteredAlerts.map((alert) => (
                    <tr key={alert.id} className="align-top transition-colors duration-150 hover:bg-bg">
                      <td className="py-3.5 pr-4 whitespace-nowrap">
                        <SeverityBadge severity={alert.severity} />
                      </td>
                      <td className="py-3.5 pr-4 whitespace-nowrap">
                        <span className="rounded-md bg-bg px-2 py-1 text-xs font-medium text-ink">
                          {formatRule(alert.rule)}
                        </span>
                      </td>
                      <td className="py-3.5 pr-4 font-medium text-ink">
                        {alert.meter_label || 'Unknown meter'}
                      </td>
                      <td className="py-3.5 pr-4 max-w-md text-xs leading-relaxed text-ink-secondary">
                        {alert.message || '—'}
                      </td>
                      <td className="py-3.5 pr-4 whitespace-nowrap text-xs text-ink-secondary">
                        <span title={`Saved ${formatISTDateTime(alert.created_at)}`}>{formatISTDateTime(alert.reading_timestamp_utc || alert.created_at)}</span>
                      </td>
                      <td className="py-3.5 whitespace-nowrap">
                        <AlertStatusBadge status={alert.status} />
                      </td>
                      {isStaff ? <td className="py-3.5 whitespace-nowrap">{actionButton(alert)}</td> : null}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>
    </div>
  )
}
