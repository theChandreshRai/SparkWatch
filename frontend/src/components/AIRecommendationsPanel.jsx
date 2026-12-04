import { useState } from 'react'
import { Sparkles } from 'lucide-react'
import { getAIRecommendations } from '../services/dataSource.js'
import { formatNumber } from '../utils/formatters.js'

const field = 'mt-1.5 w-full rounded-xl border border-border bg-bg px-3 py-2 text-sm text-ink'

export default function AIRecommendationsPanel({ user, buildings }) {
  const [periodDays, setPeriodDays] = useState(7)
  const [buildingId, setBuildingId] = useState('')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function generate() {
    setBusy(true)
    setError('')
    setResult(null)
    try {
      setResult(await getAIRecommendations({
        period_days: Number(periodDays),
        ...(buildingId ? { building_id: Number(buildingId) } : {}),
      }))
    } catch (err) {
      setError(err?.message || 'Unable to generate recommendations.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6" aria-label="Usage recommendations">
      <h2 className="flex items-center gap-2 text-base font-semibold text-ink"><Sparkles className="h-5 w-5 text-brand" /> Usage recommendations</h2>
      <p className="mt-1 text-xs text-ink-secondary">Generate practical suggestions from your permitted usage totals and active alerts. The model receives aggregate facts, without names or individual readings.</p>
      <div className="mt-4 flex flex-wrap items-end gap-3">
        {user?.role === 'admin' ? (
          <label className="min-w-48 text-xs font-medium text-ink">Building
            <select className={field} value={buildingId} onChange={(event) => { setBuildingId(event.target.value); setResult(null) }}>
              <option value="">All campus buildings</option>
              {buildings.map((building) => <option key={building.id} value={building.id}>{building.name}</option>)}
            </select>
          </label>
        ) : null}
        <label className="min-w-36 text-xs font-medium text-ink">Compare periods
          <select className={field} value={periodDays} onChange={(event) => { setPeriodDays(event.target.value); setResult(null) }}>
            <option value="7">Last 7 vs previous 7 days</option>
            <option value="14">Last 14 vs previous 14 days</option>
            <option value="30">Last 30 vs previous 30 days</option>
          </select>
        </label>
        <button type="button" className="rounded-xl bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand-hover disabled:opacity-50" onClick={generate} disabled={busy}>
          {busy ? 'Generating…' : 'Generate recommendations'}
        </button>
      </div>
      {error ? <p role="alert" className="mt-4 text-sm text-danger">{error}</p> : null}
      {result ? (
        <div className="mt-5 space-y-4">
          <p className="text-xs text-ink-secondary">
            {result.source === 'gemini' ? 'Gemini generated' : 'Rule based'} · {result.scope} · {result.period_days}-day comparison
          </p>
          {result.notice ? <p role="status" className="rounded-xl bg-brand-tint p-3 text-sm text-ink">{result.notice}</p> : null}
          <div className="grid gap-2 text-xs text-ink-secondary sm:grid-cols-3">
            <p className="rounded-xl border border-border bg-bg p-3">Current readings: <strong className="text-ink">{result.current_reading_count}</strong><br />Previous readings: <strong className="text-ink">{result.previous_reading_count}</strong></p>
            <p className="rounded-xl border border-border bg-bg p-3">Electricity: <strong className="text-ink">{formatNumber(result.summary.electricity_kwh, 2)} kWh</strong><br />Previous: {formatNumber(result.summary.previous_electricity_kwh, 2)} kWh</p>
            <p className="rounded-xl border border-border bg-bg p-3">Water: <strong className="text-ink">{formatNumber(result.summary.water_litres, 2)} litres</strong><br />Previous: {formatNumber(result.summary.previous_water_litres, 2)} litres</p>
          </div>
          <p className="text-xs text-ink-secondary">Active alerts: {result.summary.active_alerts} (all dates). Suggestions are not confirmed fault diagnoses.</p>
          <div className="grid gap-3 md:grid-cols-3">
            {result.recommendations.map((item, index) => (
              <article key={`${index}-${item.title}`} className="rounded-xl border border-border bg-bg p-4">
                <h3 className="text-sm font-semibold text-ink">{item.title}</h3>
                <p className="mt-2 text-sm text-ink-secondary">{item.action}</p>
              </article>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  )
}
