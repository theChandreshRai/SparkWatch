import { useState } from 'react'
import { Download } from 'lucide-react'
import { downloadReadingsCsv, downloadSummaryPdf, getReportSummary } from '../services/dataSource.js'
import { formatISTDateTime, formatNumber, getISTDateKey } from '../utils/formatters.js'

const DAY_MS = 24 * 60 * 60 * 1000
const field = 'mt-1.5 w-full rounded-xl border border-border bg-bg px-3 py-2 text-sm text-ink'

function initialStartDate() {
  const today = getISTDateKey()
  return getISTDateKey(new Date(new Date(`${today}T00:00:00+05:30`).getTime() - 29 * DAY_MS).toISOString())
}

export default function ReportExportPanel({ user, buildings }) {
  const [fromDate, setFromDate] = useState(initialStartDate)
  const [toDate, setToDate] = useState(getISTDateKey)
  const [buildingId, setBuildingId] = useState('')
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const scope = buildingId
    ? buildings.find((building) => String(building.id) === buildingId)?.name || 'Selected building'
    : user?.role === 'admin' ? 'All campus buildings' : user?.role === 'manager' ? 'Your building' : 'Your visible meters'

  function parameters() {
    const from = new Date(`${fromDate}T00:00:00+05:30`)
    const end = new Date(`${toDate}T00:00:00+05:30`)
    const days = (end - from) / DAY_MS + 1
    if (!Number.isFinite(days) || days < 1 || days > 90) {
      throw new Error('Choose an ordered range of 1 to 90 days.')
    }
    return {
      csv: { from_date: fromDate, to_date: toDate, ...(buildingId ? { building_id: buildingId } : {}) },
      summary: {
        from: from.toISOString(), to: new Date(end.getTime() + DAY_MS - 1).toISOString(),
        ...(buildingId ? { building_id: buildingId } : {}),
      },
    }
  }

  async function showPreview() {
    setError('')
    setBusy(true)
    try {
      const { summary } = parameters()
      const totals = await getReportSummary(summary)
      setPreview({ fromDate, toDate, scope, totals, generatedAt: new Date().toISOString() })
    } catch (err) {
      setError(err?.message || 'Unable to preview report.')
    } finally {
      setBusy(false)
    }
  }

  async function downloadCsv() {
    setError('')
    setBusy(true)
    try {
      await downloadReadingsCsv(parameters().csv)
    } catch (err) {
      setError(err?.message || 'Unable to download readings.')
    } finally {
      setBusy(false)
    }
  }

  async function downloadPdf() {
    setError('')
    setBusy(true)
    try {
      await downloadSummaryPdf(parameters().csv)
    } catch (err) {
      setError(err?.message || 'Unable to download PDF report.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6" aria-label="Export usage report">
      <h2 className="text-base font-semibold text-ink">Export usage report</h2>
      <p className="mt-1 text-xs text-ink-secondary">Choose a date range, then download individual readings as CSV or a daily usage summary as PDF.</p>
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {user?.role === 'admin' ? (
          <label className="text-xs font-medium text-ink">Building
            <select className={field} value={buildingId} onChange={(event) => { setBuildingId(event.target.value); setPreview(null) }}>
              <option value="">All campus buildings</option>
              {buildings.map((building) => <option key={building.id} value={building.id}>{building.name}</option>)}
            </select>
          </label>
        ) : null}
        <label className="text-xs font-medium text-ink">From (IST)
          <input className={field} type="date" value={fromDate} onChange={(event) => { setFromDate(event.target.value); setPreview(null) }} required />
        </label>
        <label className="text-xs font-medium text-ink">To (IST)
          <input className={field} type="date" value={toDate} onChange={(event) => { setToDate(event.target.value); setPreview(null) }} required />
        </label>
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" className="rounded-xl bg-brand px-4 py-2 text-sm font-medium text-white disabled:opacity-50" onClick={showPreview} disabled={busy}>Preview totals</button>
        <button type="button" className="inline-flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm font-medium text-ink disabled:opacity-50" onClick={downloadCsv} disabled={busy}><Download className="h-4 w-4" /> Download CSV</button>
        <button type="button" className="inline-flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm font-medium text-ink disabled:opacity-50" onClick={downloadPdf} disabled={busy}><Download className="h-4 w-4" /> Download PDF</button>
      </div>
      {error ? <p role="alert" className="mt-3 text-sm text-danger">{error}</p> : null}
      {preview ? (
        <div id="print-report" className="mt-5 rounded-xl border border-border bg-bg p-5 text-ink">
          <h3 className="text-xl font-semibold">SparkWatch usage report</h3>
          <p className="mt-2 text-sm">{preview.scope} · {preview.fromDate} to {preview.toDate} (IST)</p>
          <p className="mt-1 text-xs text-ink-secondary">Generated {formatISTDateTime(preview.generatedAt)}</p>
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            <p className="rounded-lg border border-border bg-surface p-4 text-sm">Electricity<br /><strong className="text-xl">{formatNumber(preview.totals.electricity_kwh, 2)} kWh</strong></p>
            <p className="rounded-lg border border-border bg-surface p-4 text-sm">Water<br /><strong className="text-xl">{formatNumber(preview.totals.water_litres, 2)} litres</strong></p>
          </div>
          <p className="mt-4 text-xs text-ink-secondary">Totals are stored interval readings within the selected scope and dates. This is a usage report, not a bill.</p>
        </div>
      ) : null}
    </section>
  )
}
