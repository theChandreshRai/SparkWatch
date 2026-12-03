/**
 * Single data adapter for SparkWatch.
 *
 * Pages and components MUST ONLY call these exported functions and NEVER import
 * files from `src/mocks/` directly. When the backend API wrapper and auth provider
 * are ready, replace the bodies of these functions with real API calls without
 * changing any UI component.
 */

import alertsMock from '../mocks/alerts.json'
import { getISTDateKey } from '../utils/formatters.js'
import { apiRequest } from '../api/client.js'

const MOCK_DELAY_MS = 400

const alertsStore = [...alertsMock]

function delay(ms = MOCK_DELAY_MS) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function getDashboardSummary() {
  const todayStartUtc = new Date(`${getISTDateKey()}T00:00:00+05:30`).toISOString()
  const nowUtc = new Date().toISOString()
  const [summary, meters] = await Promise.all([
    apiRequest(`/api/v1/dashboard/summary?from=${encodeURIComponent(todayStartUtc)}&to=${encodeURIComponent(nowUtc)}`),
    apiRequest('/api/v1/meters'),
  ])

  return {
    electricityTodayKwh: summary.electricity_kwh,
    waterTodayLitres: summary.water_litres,
    activeAlertsCount: null,
    activeMetersCount: meters.filter((meter) => meter.active).length,
    totalMetersCount: summary.meter_count,
    latestAlerts: [],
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
  await delay()
  return [...alertsStore].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))
}
