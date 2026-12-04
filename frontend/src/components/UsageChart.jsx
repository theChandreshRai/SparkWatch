import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Filler,
} from 'chart.js'
import { Line } from 'react-chartjs-2'
import { Zap, Droplets, BarChart3 } from 'lucide-react'
import { getReadingsSeries } from '../services/dataSource.js'
import { formatISTShort, formatNumber } from '../utils/formatters.js'
import { EmptyState, ErrorState } from './StateFeedback.jsx'
import DailyUsageHeatmap from './DailyUsageHeatmap.jsx'
import { useTheme } from '../context/ThemeContext.jsx'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Filler)

const RANGES = [
  { id: 'daily', label: 'Daily' },
  { id: 'weekly', label: 'Weekly' },
  { id: 'monthly', label: 'Monthly' },
]

export default function UsageChart() {
  const { theme } = useTheme()
  const [meterType, setMeterType] = useState('electricity')
  const [range, setRange] = useState('daily')
  const [series, setSeries] = useState({ points: [], unit: 'kWh' })
  const [dailyPoints, setDailyPoints] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadSeries = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [result, monthly] = await Promise.all([
        getReadingsSeries(range, meterType),
        range === 'monthly' ? Promise.resolve(null) : getReadingsSeries('monthly', meterType),
      ])
      setSeries({
        points: Array.isArray(result?.points) ? result.points : [],
        unit: result?.unit || (meterType === 'water' ? 'litres' : 'kWh'),
      })
      setDailyPoints(Array.isArray((monthly || result)?.points) ? (monthly || result).points : [])
    } catch (err) {
      setError(err?.message || 'Unable to load usage trend.')
    } finally {
      setLoading(false)
    }
  }, [meterType, range])

  useEffect(() => {
    loadSeries()
  }, [loadSeries])

  const isElectricity = meterType === 'electricity'
  const themeColors = getComputedStyle(document.documentElement)
  const lineColor = themeColors.getPropertyValue(isElectricity ? '--color-electricity' : '--color-water').trim()
  const fillColor = `${lineColor}24`
  const axisColor = themeColors.getPropertyValue('--color-text-secondary').trim()
  const gridColor = themeColors.getPropertyValue('--color-border').trim()
  const tooltipBackground = themeColors.getPropertyValue('--color-text-primary').trim()
  const tooltipText = themeColors.getPropertyValue('--color-surface').trim()
  const unit = series.unit || (isElectricity ? 'kWh' : 'litres')

  const chartData = useMemo(() => {
    const points = series?.points || []
    const labelMode = range === 'daily' ? 'time' : 'date'

    return {
      labels: points.map((p) => formatISTShort(p.timestamp_utc, labelMode)),
      datasets: [
        {
          label: `${isElectricity ? 'Electricity' : 'Water'} (${unit})`,
          data: points.map((p) => Number(p.value) || 0),
          borderColor: lineColor,
          backgroundColor: fillColor,
          borderWidth: 2.25,
          pointRadius: range === 'daily' ? 2 : 3.5,
          pointHoverRadius: 5,
          pointBackgroundColor: lineColor,
          fill: true,
          tension: 0.3,
        },
      ],
    }
  }, [series, range, isElectricity, unit, lineColor, fillColor])

  const chartOptions = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false,
      },
      plugins: {
        legend: {
          display: false,
        },
        tooltip: {
          backgroundColor: tooltipBackground,
          titleColor: tooltipText,
          bodyColor: tooltipText,
          padding: 10,
          cornerRadius: 8,
          callbacks: {
            label(context) {
              const val = context.parsed?.y ?? 0
              return ` ${formatNumber(val, isElectricity ? 2 : 0)} ${unit}`
            },
          },
        },
      },
      scales: {
        x: {
          grid: {
            display: false,
          },
          ticks: {
            color: axisColor,
            maxRotation: 0,
            autoSkip: true,
            maxTicksLimit: range === 'daily' ? 8 : 7,
            font: { size: 11 },
          },
          title: {
            display: true,
            text: range === 'daily' ? 'Time (IST)' : 'Date (IST)',
            color: axisColor,
            font: { size: 11, weight: '500' },
          },
        },
        y: {
          beginAtZero: true,
          grid: {
            color: gridColor,
          },
          ticks: {
            color: axisColor,
            font: { size: 11 },
          },
          title: {
            display: true,
            text: unit,
            color: axisColor,
            font: { size: 11, weight: '500' },
          },
        },
      },
    }),
    [unit, range, isElectricity, theme, axisColor, gridColor, tooltipBackground, tooltipText],
  )

  const hasPoints = (series?.points?.length || 0) > 0

  return (
    <section
      aria-label="Campus usage trend chart"
      className="rounded-2xl border border-border bg-surface p-5 shadow-card"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-ink">
            {isElectricity ? `Electricity Usage (${unit})` : `Water Usage (${unit})`}
          </h2>
          <p className="text-xs text-ink-secondary">
            {range === 'daily'
              ? 'Hourly interval consumption over the last 24 hours (IST)'
              : range === 'weekly'
                ? 'Daily totals over the last 7 days (IST)'
                : 'Daily totals over the last 30 days (IST)'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Resource toggle */}
          <div
            role="group"
            aria-label="Select resource type"
            className="inline-flex rounded-xl border border-border bg-bg p-1"
          >
            <button
              type="button"
              onClick={() => setMeterType('electricity')}
              aria-pressed={isElectricity}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors duration-150 ${
                isElectricity
                  ? 'bg-electricity-tint text-[#9A6612] shadow-sm dark:text-electricity'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <Zap className="h-3.5 w-3.5" strokeWidth={1.75} aria-hidden="true" />
              <span>Electricity</span>
            </button>
            <button
              type="button"
              onClick={() => setMeterType('water')}
              aria-pressed={!isElectricity}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors duration-150 ${
                !isElectricity
                  ? 'bg-water-tint text-[#24648B] shadow-sm dark:text-water'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <Droplets className="h-3.5 w-3.5" strokeWidth={1.75} aria-hidden="true" />
              <span>Water</span>
            </button>
          </div>

          {/* Time range selector */}
          <div
            role="group"
            aria-label="Select time range"
            className="inline-flex rounded-xl border border-border bg-bg p-1"
          >
            {RANGES.map((item) => {
              const active = range === item.id
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setRange(item.id)}
                  aria-pressed={active}
                  className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors duration-150 ${
                    active
                      ? 'bg-surface text-ink shadow-sm'
                      : 'text-ink-secondary hover:text-ink'
                  }`}
                >
                  {item.label}
                </button>
              )
            })}
          </div>
        </div>
      </div>

      <div className="mt-5">
        {loading ? (
          <div className="h-72 w-full animate-pulse rounded-xl bg-bg p-4" aria-busy="true">
            <div className="flex h-full flex-col justify-end gap-3">
              <div className="h-2 w-full rounded bg-border" />
              <div className="h-24 w-full rounded bg-border" />
              <div className="h-16 w-full rounded bg-border" />
            </div>
          </div>
        ) : error ? (
          <ErrorState message={error} onRetry={loadSeries} />
        ) : !hasPoints ? (
          <EmptyState
            icon={BarChart3}
            title="No usage readings in this range"
            message="Readings will appear here once meters report interval data for this period."
          />
        ) : (
          <div className="h-72 w-full">
            <Line data={chartData} options={chartOptions} />
          </div>
        )}
      </div>
      {!loading && !error ? <DailyUsageHeatmap points={dailyPoints} meterType={meterType} unit={unit} /> : null}
    </section>
  )
}
