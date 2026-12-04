import { useMemo, useState } from 'react'
import { getISTDateKey, formatNumber } from '../utils/formatters.js'

const DAY_MS = 24 * 60 * 60 * 1000
const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const LEVELS = ['Lowest', 'Lower', 'Middle', 'Higher', 'Highest']
const PALETTES = {
  electricity: ['#f8e8bb', '#f1cf82', '#deae5d', '#a45a2c', '#7b3441'],
  water: ['#d8eff2', '#a6d9e5', '#72b3ce', '#2d719b', '#314f82'],
}

export default function DailyUsageHeatmap({ points, meterType, unit }) {
  const [selectedKey, setSelectedKey] = useState(null)
  const { cells, cutoffs, uniformUsage } = useMemo(() => {
    const totals = new Map(points.map((point) => [
      getISTDateKey(point.timestamp_utc), Number(point.value) || 0,
    ]))
    const today = Date.now()
    const days = Array.from({ length: 30 }, (_, index) => {
      const key = getISTDateKey(new Date(today - (29 - index) * DAY_MS).toISOString())
      return { key, usage: totals.get(key), hasReading: totals.has(key) }
    })
    const positive = days.filter((day) => day.hasReading && day.usage > 0)
      .map((day) => day.usage).sort((a, b) => a - b)
    const cutoffs = [0.2, 0.4, 0.6, 0.8].map((fraction) => (
      positive[Math.max(0, Math.ceil(positive.length * fraction) - 1)] ?? 0
    ))
    return {
      cutoffs,
      uniformUsage: positive.length > 0 && positive[0] === positive[positive.length - 1],
      cells: days.map((day) => {
        if (!day.hasReading) return { ...day, level: null }
        if (day.usage === 0 || !positive.length) return { ...day, level: 0 }
        if (positive[0] === positive[positive.length - 1]) return { ...day, level: 2 }
        const bucket = cutoffs.findIndex((limit) => day.usage <= limit)
        return { ...day, level: bucket < 0 ? 4 : bucket }
      }),
    }
  }, [points])

  const recordedDays = cells.filter((day) => day.hasReading).length
  const firstWeekday = (new Date(`${cells[0].key}T12:00:00+05:30`).getUTCDay() + 6) % 7 + 1
  const palette = PALETTES[meterType] || PALETTES.electricity
  const selectedDay = cells.find((day) => day.key === selectedKey)

  return (
    <div className="mt-6 border-t border-border pt-5" aria-label="Daily usage heatmap for the last 30 days">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-sm font-semibold text-ink">Daily usage heatmap</h3>
        <p className="text-xs text-ink-secondary">Last 30 days (IST) · colors compare recorded days</p>
      </div>
      <div className="mt-4 grid grid-cols-7 gap-1.5 text-center text-[10px] text-ink-secondary sm:gap-2">
        {WEEKDAYS.map((day) => <span key={day}>{day}</span>)}
        {cells.map((day, index) => (
          <button
            key={day.key}
            type="button"
            onClick={() => setSelectedKey(day.key)}
            aria-pressed={selectedKey === day.key}
            className={`flex h-9 items-center justify-center rounded-md text-xs font-medium tabular-nums sm:h-11 ${selectedKey === day.key ? 'ring-2 ring-brand ring-offset-2 ring-offset-surface' : ''} ${day.hasReading ? (day.level >= 3 ? 'text-white' : 'text-[#173544]') : 'border border-dashed border-border bg-bg text-ink-secondary'}`}
            style={{
              ...(index === 0 ? { gridColumnStart: firstWeekday } : {}),
              ...(day.hasReading ? { backgroundColor: palette[day.level] } : {}),
            }}
            title={`${day.key}: ${day.hasReading ? `${formatNumber(day.usage, 2)} ${unit} · ${LEVELS[day.level]} relative usage` : 'No readings'}`}
            aria-label={`${day.key}: ${day.hasReading ? `${formatNumber(day.usage, 2)} ${unit}, ${LEVELS[day.level]} relative usage` : 'No readings'}`}
          >
            {Number(day.key.slice(-2))}
          </button>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap gap-x-4 gap-y-2" aria-label="Heatmap color legend">
        <div className="flex items-center gap-1.5 text-xs text-ink-secondary">
          <span className="h-4 w-4 rounded border border-dashed border-border bg-bg" aria-hidden="true" />
          No data
        </div>
        {LEVELS.map((label, index) => (
          <div key={label} className="flex items-center gap-1.5 text-xs text-ink-secondary">
            <span className="h-4 w-4 rounded" style={{ backgroundColor: palette[index] }} aria-hidden="true" />
            <span>{label}</span>
            {!uniformUsage ? positiveLimit(cutoffs, index, unit) : null}
          </div>
        ))}
      </div>
      {selectedDay ? (
        <p className="mt-3 rounded-lg bg-bg px-3 py-2 text-xs text-ink" role="status">
          {selectedDay.key}: {selectedDay.hasReading
            ? `${formatNumber(selectedDay.usage, 2)} ${unit} · ${LEVELS[selectedDay.level]} relative usage`
            : 'No readings'}
        </p>
      ) : null}
      <p className="mt-3 text-xs text-ink-secondary">
        {recordedDays} of 30 days have readings. Select a day for its exact usage. No data is different from zero usage.
        {uniformUsage ? ' All nonzero days have the same usage.' : ''}
      </p>
    </div>
  )
}

function positiveLimit(cutoffs, index, unit) {
  if (!cutoffs[3]) return null
  const limit = index < 4 ? `≤ ${formatNumber(cutoffs[index], 1)}` : `> ${formatNumber(cutoffs[3], 1)}`
  return <span className="text-[10px]">({limit} {unit})</span>
}
