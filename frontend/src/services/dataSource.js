/** API backed data adapter shared by SparkWatch pages. */

import { getISTDateKey } from '../utils/formatters.js'
import { apiRequest } from '../api/client.js'

function labelAlerts(alerts, meters) {
  const meterById = new Map(meters.map((meter) => [meter.id, meter]))
  return alerts.map((alert) => ({
    ...alert,
    meter_label: meterById.get(alert.meter_id)?.label || `Meter #${alert.meter_id}`,
  }))
}

export async function getDashboardSummary() {
  const todayStartUtc = new Date(`${getISTDateKey()}T00:00:00+05:30`).toISOString()
  const nowUtc = new Date().toISOString()
  const [summary, averages, meters, alerts] = await Promise.all([
    apiRequest(`/api/v1/dashboard/summary?from=${encodeURIComponent(todayStartUtc)}&to=${encodeURIComponent(nowUtc)}`),
    apiRequest('/api/v1/dashboard/daily-average'),
    apiRequest('/api/v1/meters'),
    apiRequest('/api/v1/alerts?limit=3'),
  ])

  return {
    electricityTodayKwh: summary.electricity_kwh,
    waterTodayLitres: summary.water_litres,
    electricity14DayAverage: averages.electricity_readings ? averages.electricity_kwh_per_day : null,
    water14DayAverage: averages.water_readings ? averages.water_litres_per_day : null,
    activeAlertsCount: summary.active_alerts,
    reportingMetersCount: meters.filter((meter) => meter.reporting_status === 'recent').length,
    totalMetersCount: summary.meter_count,
    latestAlerts: labelAlerts(alerts, meters),
  }
}

export async function getReadingsSeries(range = 'daily', meterType = 'electricity') {
  const from = range === 'daily'
    ? new Date(Date.now() - 24 * 60 * 60 * 1000)
    : new Date(`${getISTDateKey()}T00:00:00+05:30`)
  if (range !== 'daily') {
    from.setUTCDate(from.getUTCDate() - (range === 'monthly' ? 29 : 6))
  }
  const fromUtc = from.toISOString()
  const toUtc = new Date().toISOString()
  const interval = range === 'daily' ? 'hour' : 'day'
  const params = new URLSearchParams({ meter_type: meterType, interval, from: fromUtc, to: toUtc })
  const points = await apiRequest(`/api/v1/dashboard/timeseries?${params}`)

  return {
    points: points.map((point) => ({ timestamp_utc: point.timestamp, value: point.usage })),
    unit: meterType === 'water' ? 'litres' : 'kWh',
  }
}

export async function getMeters() {
  const [meters, units, floors, buildings] = await Promise.all([
    apiRequest('/api/v1/meters'),
    apiRequest('/api/v1/units'),
    apiRequest('/api/v1/floors'),
    apiRequest('/api/v1/buildings'),
  ])
  const unitById = new Map(units.map((unit) => [unit.id, unit]))
  const floorById = new Map(floors.map((floor) => [floor.id, floor]))
  const buildingById = new Map(buildings.map((building) => [building.id, building]))

  return meters.map((meter) => {
    const unit = unitById.get(meter.unit_id)
    const floor = floorById.get(unit?.floor_id)
    const building = buildingById.get(floor?.building_id)
    return {
      ...meter,
      unit_name: unit?.name || 'Unit',
      building_name: building?.name || 'Building',
    }
  })
}

export function getRecentReadings(limit = 20) {
  return apiRequest(`/api/v1/readings?order=desc&limit=${limit}`)
}

export function createReading(payload) {
  return apiRequest('/api/v1/readings', { method: 'POST', body: payload })
}

export async function getBuildings() {
  const [buildings, floors, units] = await Promise.all([
    apiRequest('/api/v1/buildings'),
    apiRequest('/api/v1/floors'),
    apiRequest('/api/v1/units'),
  ])

  return buildings.map((building) => ({
    ...building,
    floors: floors
      .filter((floor) => floor.building_id === building.id)
      .map((floor) => ({
        ...floor,
        units: units.filter((unit) => unit.floor_id === floor.id),
      })),
  }))
}

export function getBuildingMeters() {
  return apiRequest('/api/v1/meters')
}

export function getUsers() {
  return apiRequest('/api/v1/users')
}

export function createUser(payload) {
  return apiRequest('/api/v1/users', { method: 'POST', body: payload })
}

export function assignMeter(meterId, userId) {
  return apiRequest(`/api/v1/meters/${meterId}/assignment`, {
    method: 'PATCH', body: { user_id: userId },
  })
}

export async function getAlerts() {
  const [alerts, meters] = await Promise.all([
    apiRequest('/api/v1/alerts?limit=100'),
    apiRequest('/api/v1/meters'),
  ])
  return labelAlerts(alerts, meters)
}

export async function getActiveAlerts() {
  const [fresh, acknowledged, meters] = await Promise.all([
    apiRequest('/api/v1/alerts?status=new&limit=100'),
    apiRequest('/api/v1/alerts?status=acknowledged&limit=100'),
    apiRequest('/api/v1/meters'),
  ])
  return labelAlerts([...fresh, ...acknowledged], meters).sort((a, b) => (
    new Date(b.reading_timestamp_utc || b.created_at) - new Date(a.reading_timestamp_utc || a.created_at)
  ))
}

export function updateAlertStatus(alertId, status) {
  return apiRequest(`/api/v1/alerts/${alertId}/status`, {
    method: 'PATCH', body: { status },
  })
}

export function getMeterForecast(meterId, days = 7) {
  const params = new URLSearchParams({ meter_id: meterId, horizon_days: days })
  return apiRequest(`/api/v1/insights/forecast?${params}`)
}

export function estimateBill(payload) {
  return apiRequest('/api/v1/insights/bill-estimate', { method: 'POST', body: payload })
}

export function getCarbonEstimate() {
  return apiRequest('/api/v1/sustainability/carbon')
}

export function getRuleInsights() {
  return apiRequest('/api/v1/insights/rules?period_days=7')
}

export function getAIRecommendations(payload) {
  return apiRequest('/api/v1/insights/recommendations', { method: 'POST', body: payload })
}

export function getReportSummary(params) {
  return apiRequest(`/api/v1/dashboard/summary?${new URLSearchParams(params)}`)
}

export async function downloadReadingsCsv(params) {
  const csv = await apiRequest(`/api/v1/reports/readings.csv?${new URLSearchParams(params)}`, { responseType: 'text' })
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = `sparkwatch-readings-${params.from_date}-${params.to_date}.csv`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export async function downloadSummaryPdf(params) {
  const pdf = await apiRequest(`/api/v1/reports/summary.pdf?${new URLSearchParams(params)}`, { responseType: 'blob' })
  const url = URL.createObjectURL(pdf)
  const link = document.createElement('a')
  link.href = url
  link.download = `sparkwatch-usage-${params.from_date}-${params.to_date}.pdf`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function getWingLeaderboard(buildingId) {
  const params = new URLSearchParams({ building_id: buildingId })
  return apiRequest(`/api/v1/sustainability/leaderboard?${params}`)
}

export function getTargets() {
  return apiRequest('/api/v1/targets')
}

export function createTarget(payload) {
  return apiRequest('/api/v1/targets', { method: 'POST', body: payload })
}
