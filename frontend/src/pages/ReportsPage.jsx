import { useEffect, useState } from 'react'
import { BarChart3, Leaf, Receipt, Sparkles } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { EmptyState, ErrorState } from '../components/StateFeedback.jsx'
import {
  createTarget, estimateBill, getBuildings, getCarbonEstimate, getMeterForecast,
  getMeters, getRuleInsights, getTargets, getWingLeaderboard,
} from '../services/dataSource.js'
import { formatNumber } from '../utils/formatters.js'
import ReportExportPanel from '../components/ReportExportPanel.jsx'
import AIRecommendationsPanel from '../components/AIRecommendationsPanel.jsx'

const card = 'rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6'
const field = 'mt-1.5 w-full rounded-xl border border-border bg-bg px-3 py-2 text-sm text-ink'
const button = 'rounded-xl bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand-hover disabled:opacity-50'

export default function ReportsPage() {
  const { user } = useAuth()
  const isStaff = user?.role === 'admin' || user?.role === 'manager'
  const [meters, setMeters] = useState([])
  const [buildings, setBuildings] = useState([])
  const [carbon, setCarbon] = useState(null)
  const [rules, setRules] = useState(null)
  const [selectedMeter, setSelectedMeter] = useState('')
  const [selectedBuilding, setSelectedBuilding] = useState('')
  const [days, setDays] = useState(7)
  const [forecast, setForecast] = useState(null)
  const [forecastError, setForecastError] = useState('')
  const [forecastLoading, setForecastLoading] = useState(false)
  const [billType, setBillType] = useState('electricity')
  const [bill, setBill] = useState(null)
  const [billError, setBillError] = useState('')
  const [leaderboard, setLeaderboard] = useState(null)
  const [leaderboardError, setLeaderboardError] = useState('')
  const [targets, setTargets] = useState([])
  const [targetError, setTargetError] = useState('')
  const [targetLoading, setTargetLoading] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([getMeters(), getBuildings(), getCarbonEstimate(), getRuleInsights()])
      .then(([meterList, buildingList, carbonResult, ruleResult]) => {
        if (!active) return
        setMeters(meterList)
        setBuildings(buildingList)
        setSelectedMeter(meterList[0]?.id?.toString() || '')
        setSelectedBuilding(buildingList[0]?.id?.toString() || '')
        setCarbon(carbonResult)
        setRules(ruleResult)
      })
      .catch((err) => { if (active) setError(err?.message || 'Unable to load reports.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!isStaff || !selectedBuilding) return undefined
    let active = true
    setLeaderboard(null)
    setLeaderboardError('')
    getWingLeaderboard(selectedBuilding)
      .then((result) => { if (active) setLeaderboard(result) })
      .catch((err) => { if (active) setLeaderboardError(err?.message || 'Unable to load rankings.') })
    return () => { active = false }
  }, [isStaff, selectedBuilding])

  useEffect(() => {
    if (!isStaff) return undefined
    let active = true
    getTargets()
      .then((items) => { if (active) setTargets(items) })
      .catch((err) => { if (active) setTargetError(err?.message || 'Unable to load targets.') })
    return () => { active = false }
  }, [isStaff])

  async function handleForecast(event) {
    event.preventDefault()
    setForecastLoading(true)
    setForecastError('')
    setForecast(null)
    try {
      setForecast(await getMeterForecast(selectedMeter, days))
    } catch (err) {
      setForecastError(err?.message || 'Unable to forecast this meter.')
    } finally {
      setForecastLoading(false)
    }
  }

  async function handleBill(event) {
    event.preventDefault()
    setBill(null)
    setBillError('')
    const form = new FormData(event.currentTarget)
    try {
      setBill(await estimateBill({
        meter_type: billType,
        usage: Number(form.get('usage')),
        slabs: [
          { up_to: Number(form.get('threshold')), rate: Number(form.get('firstRate')) },
          { up_to: null, rate: Number(form.get('secondRate')) },
        ],
        fixed_charge: Number(form.get('fixedCharge')),
      }))
    } catch (err) {
      setBillError(err?.message || 'Unable to calculate this estimate.')
    }
  }

  async function handleTarget(event) {
    event.preventDefault()
    const formElement = event.currentTarget
    setTargetError('')
    setTargetLoading(true)
    const form = new FormData(formElement)
    try {
      const created = await createTarget({
        building_id: Number(form.get('building_id')),
        meter_type: form.get('meter_type'),
        period_start: form.get('period_start'),
        period_end: form.get('period_end'),
        target_usage: Number(form.get('target_usage')),
      })
      setTargets((previous) => [created, ...previous])
      formElement.reset()
    } catch (err) {
      setTargetError(err?.message || 'Unable to save target.')
    } finally {
      setTargetLoading(false)
    }
  }

  if (loading) return <div className={card} aria-busy="true">Loading reports…</div>
  if (error) return <ErrorState message={error} />

  return (
    <div className="space-y-6">
      <div className={card}>
        <h2 className="text-lg font-semibold text-ink">Usage insights and estimates</h2>
        <p className="mt-1 text-sm text-ink-secondary">
          Calculations use stored manual or simulated readings. Bill rates and carbon factors are examples until your campus provides verified values.
        </p>
      </div>

      <ReportExportPanel user={user} buildings={buildings} />

      <AIRecommendationsPanel user={user} buildings={buildings} />

      <div className="grid gap-6 lg:grid-cols-2">
        <section className={card} aria-label="Usage forecast">
          <h2 className="flex items-center gap-2 text-base font-semibold text-ink"><BarChart3 className="h-5 w-5 text-brand" /> Usage forecast</h2>
          <p className="mt-1 text-xs text-ink-secondary">Daily estimate starting after the meter's last recorded day.</p>
          {meters.length === 0 ? <EmptyState title="No meters available" message="Add a meter and readings before requesting a forecast." /> : (
            <form onSubmit={handleForecast} className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
              <label className="flex-1 text-xs font-medium text-ink">Meter
                <select className={field} value={selectedMeter} onChange={(event) => setSelectedMeter(event.target.value)}>
                  {meters.map((meter) => <option key={meter.id} value={meter.id}>{meter.label} ({meter.meter_type})</option>)}
                </select>
              </label>
              <label className="text-xs font-medium text-ink">Days
                <input className={field} type="number" min="1" max="30" value={days} onChange={(event) => setDays(event.target.value)} required />
              </label>
              <button className={button} disabled={forecastLoading} type="submit">{forecastLoading ? 'Calculating…' : 'Forecast'}</button>
            </form>
          )}
          {forecastError ? <p role="alert" className="mt-3 text-sm text-danger">{forecastError}</p> : null}
          {forecast ? (
            <div className="mt-4">
              <p className="text-xs text-ink-secondary">{forecast.history_days} recorded days through {forecast.history_end} · {forecast.method.replaceAll('_', ' ')}</p>
              <div className="mt-3 max-h-56 overflow-auto rounded-xl border border-border">
                <table className="w-full text-left text-sm"><thead className="bg-bg text-ink-secondary"><tr><th className="p-2">Date</th><th className="p-2">Estimated usage</th></tr></thead>
                  <tbody>{forecast.forecasts.map((point) => <tr key={point.date} className="border-t border-border"><td className="p-2">{point.date}</td><td className="p-2">{formatNumber(point.usage, 2)} {forecast.unit}</td></tr>)}</tbody>
                </table>
              </div>
            </div>
          ) : null}
        </section>

        <section className={card} aria-label="Bill estimate">
          <h2 className="flex items-center gap-2 text-base font-semibold text-ink"><Receipt className="h-5 w-5 text-brand" /> Bill estimate</h2>
          <p className="mt-1 text-xs text-ink-secondary">Enter usage and your own tariff rates in INR. This does not create a bill.</p>
          <form onSubmit={handleBill} className="mt-4 grid grid-cols-2 gap-3">
            <label className="text-xs font-medium text-ink">Resource
              <select className={field} value={billType} onChange={(event) => { setBillType(event.target.value); setBill(null) }}>
                <option value="electricity">Electricity (kWh)</option><option value="water">Water (litres)</option>
              </select>
            </label>
            <label className="text-xs font-medium text-ink">Usage
              <input className={field} name="usage" type="number" min="0" step="any" required />
            </label>
            <label className="text-xs font-medium text-ink">First slab ends at
              <input className={field} name="threshold" type="number" min="0.01" step="any" required />
            </label>
            <label className="text-xs font-medium text-ink">First rate (₹ per unit)
              <input className={field} name="firstRate" type="number" min="0" step="any" required />
            </label>
            <label className="text-xs font-medium text-ink">Later rate (₹ per unit)
              <input className={field} name="secondRate" type="number" min="0" step="any" required />
            </label>
            <label className="text-xs font-medium text-ink">Fixed charge (₹)
              <input className={field} name="fixedCharge" type="number" min="0" step="any" defaultValue="0" required />
            </label>
            <button className={`${button} col-span-2`} type="submit">Calculate estimate</button>
          </form>
          {billError ? <p role="alert" className="mt-3 text-sm text-danger">{billError}</p> : null}
          {bill ? <p className="mt-4 rounded-xl bg-brand-tint p-3 text-sm font-semibold text-ink">Estimated total: ₹{formatNumber(bill.total_bill, 2)} <span className="font-normal text-ink-secondary">(usage charge ₹{formatNumber(bill.energy_charge, 2)} + fixed charge ₹{formatNumber(bill.fixed_charge, 2)})</span></p> : null}
        </section>

        <section className={card} aria-label="Carbon estimate">
          <h2 className="flex items-center gap-2 text-base font-semibold text-ink"><Leaf className="h-5 w-5 text-brand" /> Carbon estimate</h2>
          {carbon?.reading_count ? (
            <div className="mt-4 space-y-2 text-sm text-ink">
              <p className="text-2xl font-semibold">{formatNumber(carbon.total_emissions_kg, 2)} <span className="text-base font-normal">kg CO₂e</span></p>
              <p>Illustrative grade: <strong>{carbon.grade}</strong> · {carbon.reading_count} readings</p>
              <p className="text-ink-secondary">{formatNumber(carbon.electricity_kwh, 2)} kWh electricity · {formatNumber(carbon.water_litres, 2)} litres water</p>
              <p className="text-xs text-ink-secondary">Assumes {carbon.assumptions.electricity_factor_kg_per_kwh} kg CO₂e/kWh and {carbon.assumptions.water_factor_kg_per_litre} kg CO₂e/litre. These are demo factors, not verified campus values.</p>
            </div>
          ) : <EmptyState title="No readings for a carbon estimate" message="Add electricity or water readings to see an illustrative estimate." />}
        </section>

        <section className={card} aria-label="Rule based insights">
          <h2 className="flex items-center gap-2 text-base font-semibold text-ink"><Sparkles className="h-5 w-5 text-brand" /> Rule based insights</h2>
          <p className="mt-1 text-xs text-ink-secondary">Last 7 days compared with the previous 7 days. Generated by fixed rules, not an LLM.</p>
          <ul className="mt-4 space-y-3">{rules?.insights?.map((insight, index) => (
            <li key={`${insight.source}-${index}`} className="rounded-xl border border-border bg-bg p-3">
              <p className="text-sm font-medium text-ink">{insight.title}</p>
              <p className="mt-1 text-xs text-ink-secondary">{insight.message}</p>
            </li>
          ))}</ul>
        </section>
      </div>

      {isStaff ? (
        <section className={card} aria-label="Savings targets">
          <h2 className="text-base font-semibold text-ink">Savings targets</h2>
          <p className="mt-1 text-xs text-ink-secondary">Set a building usage limit for an IST date range. Progress counts stored readings through now.</p>
          {buildings.length ? (
            <form onSubmit={handleTarget} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <label className="text-xs font-medium text-ink">Building
                <select className={field} name="building_id">{buildings.map((building) => <option key={building.id} value={building.id}>{building.name}</option>)}</select>
              </label>
              <label className="text-xs font-medium text-ink">Resource
                <select className={field} name="meter_type"><option value="electricity">Electricity</option><option value="water">Water</option></select>
              </label>
              <label className="text-xs font-medium text-ink">Start date
                <input className={field} name="period_start" type="date" required />
              </label>
              <label className="text-xs font-medium text-ink">End date
                <input className={field} name="period_end" type="date" required />
              </label>
              <label className="text-xs font-medium text-ink">Usage limit
                <input className={field} name="target_usage" type="number" min="0.01" step="any" required />
              </label>
              <button className={`${button} self-end`} disabled={targetLoading} type="submit">{targetLoading ? 'Saving…' : 'Save target'}</button>
            </form>
          ) : null}
          {targetError ? <p role="alert" className="mt-3 text-sm text-danger">{targetError}</p> : null}
          {targets.length ? (
            <div className="mt-5 grid gap-3 md:grid-cols-2">{targets.map((target) => {
              const name = buildings.find((building) => building.id === target.building_id)?.name || `Building #${target.building_id}`
              const unit = target.meter_type === 'water' ? 'litres' : 'kWh'
              return <article key={target.id} className="rounded-xl border border-border bg-bg p-4">
                <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="text-sm font-medium text-ink">{name} · {target.meter_type}</h3><span className="text-xs text-ink-secondary">{target.status.replaceAll('_', ' ')}</span></div>
                <p className="mt-1 text-xs text-ink-secondary">{target.period_start} to {target.period_end} (IST)</p>
                <p className="mt-3 text-sm text-ink">{formatNumber(target.actual_usage, 2)} / {formatNumber(target.target_usage, 2)} {unit} · {formatNumber(target.progress_percent, 1)}%</p>
                <div className="mt-2 h-2 overflow-hidden rounded-full bg-border"><div className="h-full rounded-full bg-brand" style={{ width: `${Math.min(100, target.progress_percent)}%` }} /></div>
                {!target.reading_count ? <p className="mt-2 text-xs text-ink-secondary">No readings in this target period yet.</p> : null}
              </article>
            })}</div>
          ) : !targetError ? <p className="mt-4 text-sm text-ink-secondary">No targets set yet.</p> : null}
        </section>
      ) : null}

      {isStaff ? (
        <section className={card} aria-label="Wing leaderboard">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div><h2 className="text-base font-semibold text-ink">Wing leaderboard</h2><p className="mt-1 text-xs text-ink-secondary">Lower usage per resident ranks higher. Includes all stored readings.</p></div>
            <label className="text-xs font-medium text-ink">Building
              <select className={field} value={selectedBuilding} onChange={(event) => setSelectedBuilding(event.target.value)}>
                {buildings.map((building) => <option key={building.id} value={building.id}>{building.name}</option>)}
              </select>
            </label>
          </div>
          {leaderboardError ? <p role="alert" className="mt-4 text-sm text-danger">{leaderboardError}</p> : null}
          {leaderboard?.rankings?.length ? (
            <div className="mt-4 overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b border-border text-ink-secondary"><tr><th className="p-2">Rank</th><th className="p-2">Wing</th><th className="p-2">kWh / resident</th><th className="p-2">Litres / resident</th></tr></thead>
              <tbody>{leaderboard.rankings.map((row) => <tr key={row.name} className="border-b border-border"><td className="p-2">{row.rank}</td><td className="p-2">{row.name}</td><td className="p-2">{formatNumber(row.electricity_kwh_per_person, 2)}</td><td className="p-2">{formatNumber(row.water_litres_per_person, 2)}</td></tr>)}</tbody></table>
              {leaderboard.excluded_wings ? <p className="mt-3 text-xs text-ink-secondary">{leaderboard.excluded_wings} wing(s) excluded because they need a resident and both meter types with readings.</p> : null}
            </div>
          ) : leaderboard && !leaderboardError ? <EmptyState title="No wings can be ranked yet" message="Each wing needs a resident and both electricity and water readings." /> : null}
        </section>
      ) : null}
    </div>
  )
}
