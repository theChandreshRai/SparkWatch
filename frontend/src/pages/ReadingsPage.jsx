import { useCallback, useEffect, useMemo, useState } from 'react'
import { CheckCircle2, AlertCircle, Zap, Droplets, PlusCircle, Gauge } from 'lucide-react'
import { createReading, getMeters, getRecentReadings } from '../services/dataSource.js'
import {
  formatISTDateTime,
  formatNumber,
  getUnitForMeterType,
} from '../utils/formatters.js'
import { EmptyState, ErrorState } from '../components/StateFeedback.jsx'

function getCurrentISTLocalInput() {
  const now = new Date()
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).formatToParts(now)

  const map = Object.fromEntries(parts.map((p) => [p.type, p.value]))
  const hour = map.hour === '24' ? '00' : map.hour
  return `${map.year}-${map.month}-${map.day}T${hour}:${map.minute}`
}

function formatMeterOption(meter) {
  const typeLabel = meter?.meter_type === 'water' ? 'Water' : 'Electricity'
  const unit = getUnitForMeterType(meter?.meter_type)
  const base = `${meter?.building_name || 'Building'} - ${meter?.unit_name || 'Unit'} - ${typeLabel} (${unit})`
  return meter?.active === false ? `${base} (Inactive)` : base
}

export default function ReadingsPage() {
  const [meters, setMeters] = useState([])
  const [readings, setReadings] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')

  const [meterId, setMeterId] = useState('')
  const [value, setValue] = useState('')
  const [recordedAt, setRecordedAt] = useState(() => getCurrentISTLocalInput())
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const loadData = useCallback(async () => {
    setLoading(true)
    setLoadError('')
    try {
      const [meterList, recentList] = await Promise.all([getMeters(), getRecentReadings(20)])
      const safeMeters = Array.isArray(meterList) ? meterList : []
      setMeters(safeMeters)
      setReadings(Array.isArray(recentList) ? recentList : [])

      const activeMeters = safeMeters.filter((meter) => meter.active)
      setMeterId((prev) =>
        activeMeters.some((meter) => String(meter.id) === prev)
          ? prev
          : activeMeters.length > 0 ? String(activeMeters[0].id) : '',
      )
    } catch (err) {
      setLoadError(err?.message || 'Unable to load meters and readings.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const selectedMeter = useMemo(
    () => meters.find((m) => String(m.id) === meterId) || null,
    [meters, meterId],
  )
  const unit = getUnitForMeterType(selectedMeter?.meter_type)

  async function handleSubmit(e) {
    e.preventDefault()
    setFormError('')
    setSuccessMessage('')

    if (!meterId) {
      setFormError('Please select a meter.')
      return
    }

    if (value === '' || value === null || value === undefined) {
      setFormError('Please enter a usage value.')
      return
    }

    const numericValue = Number(value)
    if (Number.isNaN(numericValue) || numericValue < 0) {
      setFormError('Usage value must be a number greater than or equal to 0.')
      return
    }

    if (!recordedAt) {
      setFormError('Please choose a date and time.')
      return
    }

    // Interpret datetime-local input as Asia/Kolkata (+05:30) and store UTC ISO string
    const parsedUtc = new Date(`${recordedAt}:00+05:30`)
    if (Number.isNaN(parsedUtc.getTime())) {
      setFormError('Please enter a valid date and time.')
      return
    }

    if (parsedUtc.getTime() > Date.now()) {
      setFormError('Date and time cannot be in the future.')
      return
    }

    setSubmitting(true)
    try {
      await createReading({
        meter_id: Number(meterId),
        value: numericValue,
        timestamp_utc: parsedUtc.toISOString(),
        source: 'manual',
      })

      const updatedRecent = await getRecentReadings(20)
      setReadings(Array.isArray(updatedRecent) ? updatedRecent : [])
      setValue('')
      setRecordedAt(getCurrentISTLocalInput())
      setSuccessMessage(
        `Saved ${formatNumber(numericValue, 2)} ${unit} for ${selectedMeter?.building_name} - ${selectedMeter?.unit_name}.`,
      )
    } catch (err) {
      setFormError(err?.message || 'Failed to save reading. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  if (loadError) {
    return <ErrorState message={loadError} onRetry={loadData} />
  }

  return (
    <div className="space-y-6">
      {/* Reading Entry Form */}
      <section
        aria-label="Log a meter reading"
        className="rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6"
      >
        <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-semibold text-ink">Log Interval Reading</h2>
            <p className="text-xs text-ink-secondary">
              Enter usage consumed during the interval (not a cumulative meter total). Times are
              entered in IST.
            </p>
          </div>
          {selectedMeter ? (
            <span
              className={`mt-2 inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium sm:mt-0 ${
                selectedMeter.meter_type === 'water'
                  ? 'bg-water-tint text-[#24648B] dark:text-water'
                  : 'bg-electricity-tint text-[#9A6612] dark:text-electricity'
              }`}
            >
              {selectedMeter.meter_type === 'water' ? (
                <Droplets className="h-3.5 w-3.5" strokeWidth={1.75} aria-hidden="true" />
              ) : (
                <Zap className="h-3.5 w-3.5" strokeWidth={1.75} aria-hidden="true" />
              )}
              <span>Unit: {unit}</span>
            </span>
          ) : null}
        </div>

        {loading ? (
          <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-3" aria-busy="true">
            <div className="h-10 animate-pulse rounded-xl bg-border" />
            <div className="h-10 animate-pulse rounded-xl bg-border" />
            <div className="h-10 animate-pulse rounded-xl bg-border" />
          </div>
        ) : (
          <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div className="min-w-0">
                <label htmlFor="reading-meter" className="block text-xs font-medium text-ink">
                  Meter
                </label>
                <select
                  id="reading-meter"
                  value={meterId}
                  onChange={(e) => {
                    setMeterId(e.target.value)
                    setFormError('')
                    setSuccessMessage('')
                  }}
                  disabled={!meterId || submitting}
                  className="mt-1.5 w-full rounded-xl border border-border bg-bg px-3 py-2.5 text-sm text-ink transition-colors duration-150 focus:border-brand focus:bg-surface"
                >
                  {meters.length === 0 ? (
                    <option value="">No meters available</option>
                  ) : (
                    meters.map((m) => (
                      <option key={m.id} value={m.id} disabled={!m.active}>
                        {formatMeterOption(m)}
                      </option>
                    ))
                  )}
                </select>
              </div>

              <div className="min-w-0">
                <label htmlFor="reading-value" className="block text-xs font-medium text-ink">
                  Interval Usage ({unit})
                </label>
                <div className="relative mt-1.5">
                  <input
                    id="reading-value"
                    type="number"
                    step="any"
                    min="0"
                    placeholder={selectedMeter?.meter_type === 'water' ? 'e.g. 42' : 'e.g. 2.4'}
                    value={value}
                    onChange={(e) => {
                      setValue(e.target.value)
                      if (formError) setFormError('')
                    }}
                    disabled={submitting}
                    className="w-full rounded-xl border border-border bg-bg py-2.5 pl-3 pr-16 text-sm text-ink transition-colors duration-150 focus:border-brand focus:bg-surface"
                  />
                  <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-xs font-medium text-ink-secondary">
                    {unit}
                  </span>
                </div>
              </div>

              <div className="min-w-0">
                <label htmlFor="reading-datetime" className="block text-xs font-medium text-ink">
                  Date &amp; Time (IST)
                </label>
                <input
                  id="reading-datetime"
                  type="datetime-local"
                  max={getCurrentISTLocalInput()}
                  value={recordedAt}
                  onChange={(e) => {
                    setRecordedAt(e.target.value)
                    if (formError) setFormError('')
                  }}
                  disabled={submitting}
                  className="mt-1.5 w-full rounded-xl border border-border bg-bg px-3 py-2.5 text-sm text-ink transition-colors duration-150 focus:border-brand focus:bg-surface"
                />
              </div>
            </div>

            {formError ? (
              <div
                role="alert"
                className="flex items-center gap-2 rounded-xl border border-border bg-danger-tint px-3.5 py-2.5 text-sm text-[#A83B3B] dark:text-danger"
              >
                <AlertCircle className="h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden="true" />
                <span>{formError}</span>
              </div>
            ) : null}

            {successMessage ? (
              <div
                role="status"
                className="flex items-center gap-2 rounded-xl border border-border bg-success-tint px-3.5 py-2.5 text-sm text-[#256D47] dark:text-success"
              >
                <CheckCircle2 className="h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden="true" />
                <span>{successMessage}</span>
              </div>
            ) : null}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={submitting || !meterId}
                className="inline-flex items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-sm font-medium text-white transition-colors duration-150 hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-60"
              >
                <PlusCircle className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
                <span>{submitting ? 'Saving reading...' : 'Save Reading'}</span>
              </button>
            </div>
          </form>
        )}
      </section>

      {/* Recent Readings Table */}
      <section
        aria-label="Recent readings"
        className="rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6"
      >
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-ink">Recent Readings</h2>
            <p className="text-xs text-ink-secondary">
              Latest interval entries across campus meters (displayed in IST)
            </p>
          </div>
        </div>

        <div className="mt-4">
          {loading ? (
            <div className="space-y-3" aria-busy="true">
              {[1, 2, 3, 4].map((row) => (
                <div key={row} className="h-11 animate-pulse rounded-xl bg-bg" />
              ))}
            </div>
          ) : readings.length === 0 ? (
            <EmptyState
              icon={Gauge}
              title="No readings logged yet"
              message="Submit your first meter reading above to see interval history here."
            />
          ) : (
            <>
              {/* Mobile stacked cards */}
              <div className="space-y-3 sm:hidden">
                {readings.map((r) => {
                  const meter = r.meter || meters.find((m) => m.id === r.meter_id)
                  const isWater = meter?.meter_type === 'water'
                  const rUnit = getUnitForMeterType(meter?.meter_type)

                  return (
                    <div key={r.id} className="rounded-xl border border-border bg-bg p-3.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-medium text-ink">
                          {meter ? `${meter.building_name} · ${meter.unit_name}` : r.meter_id}
                        </span>
                        <span
                          className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
                            isWater
                              ? 'bg-water-tint text-[#24648B] dark:text-water'
                              : 'bg-electricity-tint text-[#9A6612] dark:text-electricity'
                          }`}
                        >
                          {isWater ? (
                            <Droplets className="h-3 w-3" strokeWidth={1.75} aria-hidden="true" />
                          ) : (
                            <Zap className="h-3 w-3" strokeWidth={1.75} aria-hidden="true" />
                          )}
                          <span>{isWater ? 'Water' : 'Electricity'}</span>
                        </span>
                      </div>
                      <div className="mt-2 flex items-baseline justify-between gap-2">
                        <span className="font-mono text-sm font-semibold text-ink tabular-nums">
                          {formatNumber(r.value, isWater ? 0 : 2)}{' '}
                          <span className="font-sans text-xs font-normal text-ink-secondary">
                            {rUnit}
                          </span>
                        </span>
                        <span className="text-xs capitalize text-ink-secondary">{r.source}</span>
                      </div>
                      <p className="mt-1 text-[11px] text-ink-secondary">
                        {formatISTDateTime(r.timestamp_utc)}
                      </p>
                    </div>
                  )
                })}
              </div>

              {/* Tablet/Desktop table */}
              <div className="hidden overflow-x-auto sm:block">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-border text-xs font-medium text-ink-secondary">
                      <th className="py-3 pr-4">Meter</th>
                      <th className="py-3 pr-4">Resource</th>
                      <th className="py-3 pr-4 text-right">Interval Usage</th>
                      <th className="py-3 pr-4">Source</th>
                      <th className="py-3">Time (IST)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {readings.map((r) => {
                      const meter = r.meter || meters.find((m) => m.id === r.meter_id)
                      const isWater = meter?.meter_type === 'water'
                      const rUnit = getUnitForMeterType(meter?.meter_type)

                      return (
                        <tr key={r.id} className="transition-colors duration-150 hover:bg-bg">
                          <td className="py-3 pr-4 font-medium text-ink">
                            {meter
                              ? `${meter.building_name} · ${meter.unit_name}`
                              : r.meter_id}
                            {meter?.label ? (
                              <span className="block text-xs font-normal text-ink-secondary">
                                {meter.label}
                              </span>
                            ) : null}
                          </td>
                          <td className="py-3 pr-4">
                            <span
                              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                                isWater
                                  ? 'bg-water-tint text-[#24648B] dark:text-water'
                                  : 'bg-electricity-tint text-[#9A6612] dark:text-electricity'
                              }`}
                            >
                              {isWater ? (
                                <Droplets
                                  className="h-3.5 w-3.5"
                                  strokeWidth={1.75}
                                  aria-hidden="true"
                                />
                              ) : (
                                <Zap
                                  className="h-3.5 w-3.5"
                                  strokeWidth={1.75}
                                  aria-hidden="true"
                                />
                              )}
                              <span>{isWater ? 'Water' : 'Electricity'}</span>
                            </span>
                          </td>
                          <td className="py-3 pr-4 text-right font-mono text-sm font-medium text-ink tabular-nums">
                            {formatNumber(r.value, isWater ? 0 : 2)}{' '}
                            <span className="font-sans text-xs font-normal text-ink-secondary">
                              {rUnit}
                            </span>
                          </td>
                          <td className="py-3 pr-4 capitalize text-ink-secondary">{r.source}</td>
                          <td className="py-3 text-ink-secondary">
                            {formatISTDateTime(r.timestamp_utc)}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </section>
    </div>
  )
}
