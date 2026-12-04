import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bell, RefreshCw } from 'lucide-react'
import { getActiveAlerts } from '../services/dataSource.js'
import { formatISTDateTime } from '../utils/formatters.js'
import { SeverityBadge } from './Badges.jsx'

const SEVERITY_ORDER = { high: 3, medium: 2, low: 1 }

function groupByReading(alerts) {
  const groups = new Map()
  for (const alert of alerts) {
    const key = alert.reading_id == null ? `alert-${alert.id}` : `reading-${alert.reading_id}`
    const group = groups.get(key)
    if (group) {
      group.rules.push(alert.rule.replaceAll('_', ' '))
      if (SEVERITY_ORDER[alert.severity] > SEVERITY_ORDER[group.severity]) group.severity = alert.severity
      if (alert.status === 'new') group.status = 'new'
    } else {
      groups.set(key, {
        id: key,
        meter: alert.meter_label,
        message: alert.message,
        time: alert.reading_timestamp_utc || alert.created_at,
        severity: alert.severity,
        status: alert.status,
        rules: [alert.rule.replaceAll('_', ' ')],
      })
    }
  }
  return [...groups.values()]
}

export default function NotificationBell() {
  const wrapper = useRef(null)
  const [open, setOpen] = useState(false)
  const [alerts, setAlerts] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    try {
      const items = await getActiveAlerts()
      setAlerts(items)
      setError('')
    } catch (err) {
      setError(err?.message || 'Could not load notifications.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
    const interval = window.setInterval(load, 60_000)
    return () => window.clearInterval(interval)
  }, [load])

  useEffect(() => {
    if (!open) return undefined
    function closeOnOutside(event) {
      if (!wrapper.current?.contains(event.target)) setOpen(false)
    }
    function closeOnEscape(event) {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', closeOnOutside)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOnOutside)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [open])

  const notifications = useMemo(() => groupByReading(alerts), [alerts])
  const hasNew = notifications.some((item) => item.status === 'new')

  return (
    <div className="relative shrink-0" ref={wrapper}>
      <button
        type="button"
        onClick={() => { if (!open) load(); setOpen((current) => !current) }}
        aria-label={hasNew ? 'Notifications, new alerts available' : 'Notifications'}
        aria-expanded={open}
        aria-haspopup="dialog"
        className="relative inline-flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface text-ink-secondary hover:bg-bg hover:text-ink"
      >
        <Bell className="h-5 w-5" strokeWidth={1.75} aria-hidden="true" />
        {notifications.length ? <span className="absolute right-1 top-1 h-2 w-2 rounded-full bg-danger" aria-hidden="true" /> : null}
      </button>
      {open ? (
        <div role="dialog" aria-label="Notifications" className="absolute left-0 top-11 z-50 w-80 max-w-[calc(100vw-5rem)] overflow-hidden rounded-2xl border border-border bg-surface shadow-lg sm:w-96">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <div>
              <h2 className="text-sm font-semibold text-ink">Notifications</h2>
              <p className="text-xs text-ink-secondary">Recent active alert events</p>
            </div>
            <button type="button" onClick={load} aria-label="Refresh notifications" className="rounded-lg p-2 text-ink-secondary hover:bg-bg hover:text-ink"><RefreshCw className="h-4 w-4" /></button>
          </div>
          <div className="max-h-96 overflow-y-auto">
            {error ? <p role="alert" className="p-4 text-xs text-danger">{error}</p> : null}
            {loading ? <p className="p-4 text-xs text-ink-secondary">Loading notifications...</p> : null}
            {!loading && !error && !notifications.length ? <p className="p-4 text-xs text-ink-secondary">No active notifications.</p> : null}
            {!loading && notifications.slice(0, 6).map((item) => (
              <div key={item.id} className="border-b border-border px-4 py-3 last:border-0">
                <div className="flex items-center justify-between gap-2"><p className="truncate text-xs font-semibold text-ink">{item.meter}</p><SeverityBadge severity={item.severity} /></div>
                <p className="mt-1 text-xs text-ink-secondary">{item.rules.join(' + ')}</p>
                <p className="mt-1 line-clamp-2 text-xs text-ink-secondary">{item.message}</p>
                <p className="mt-1 text-[11px] text-ink-secondary">{formatISTDateTime(item.time)} · {item.status}</p>
              </div>
            ))}
          </div>
          <Link to="/alerts" onClick={() => setOpen(false)} className="block border-t border-border px-4 py-3 text-center text-xs font-medium text-brand-hover hover:bg-bg">View all alerts</Link>
        </div>
      ) : null}
    </div>
  )
}
