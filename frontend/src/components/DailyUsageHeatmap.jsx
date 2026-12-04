import { useMemo } from 'react'
import { getISTDateKey, formatNumber } from '../utils/formatters.js'

const DAY_MS = 24 * 60 * 60 * 1000
const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

export default function DailyUsageHeatmap({ points, meterType, unit }) {
  const cells = useMemo(() => {
    const totals = new Map(points.map((point) => [
      getISTDateKey(point.timestamp_utc), Number(point.value) || 0,
    ]))
    const today = Date.now()
    const days = Array.from({ length: 30 }, (_, index) => {
      const key = getISTDateKey(new Date(today - (29 - index) * DAY_MS).toISOString())
      return { key, usage: totals.get(key), hasReading: totals.has(key) }
    })
    const maximum = Math.max(1, ...days.filter((day) => day.hasReading).map((day) => day.usage))
    return days.map((day) => ({ ...day, intensity: day.hasReading ? 0.18 + 0.72 * day.usage / maximum : 0 }))
  }, [points])

  const recordedDays = cells.filter((day) => day.hasReading).length
  const firstWeekday = (new Date(`${cells[0].key}T12:00:00+05:30`).getUTCDay() + 6) % 7 + 1
  const color = meterType === 'electricity' ? '224, 162, 58' : '62, 142, 191'

  return (
    <div className="mt-6 border-t border-border pt-5" aria-label="Daily usage heatmap for the last 30 days">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-sm font-semibold text-ink">Daily usage heatmap</h3>
        <p className="text-xs text-ink-secondary">Last 30 days (IST) · darker means higher usage</p>
      </div>
      <div className="mt-4 grid grid-cols-7 gap-1.5 text-center text-[10px] text-ink-secondary sm:gap-2">
        {WEEKDAYS.map((day) => <span key={day}>{day}</span>)}
        {cells.map((day, index) => (
          <div
            key={day.key}
            className={`flex h-9 items-center justify-center rounded-md text-xs font-medium tabular-nums sm:h-11 ${day.hasReading ? 'text-ink' : 'border border-dashed border-border bg-bg text-ink-secondary'}`}
            style={{
              ...(index === 0 ? { gridColumnStart: firstWeekday } : {}),
              ...(day.hasReading ? { backgroundColor: `rgba(${color}, ${day.intensity})` } : {}),
            }}
            title={`${day.key}: ${day.hasReading ? `${formatNumber(day.usage, 2)} ${unit}` : 'No readings'}`}
            aria-label={`${day.key}: ${day.hasReading ? `${formatNumber(day.usage, 2)} ${unit}` : 'No readings'}`}
          >
            {Number(day.key.slice(-2))}
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-secondary">{recordedDays} of 30 days have readings. Empty tiles mean no data, not zero usage.</p>
    </div>
  )
}
