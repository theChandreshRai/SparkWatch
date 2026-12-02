/**
 * Single data adapter for SparkWatch.
 *
 * Pages and components MUST ONLY call these exported functions and NEVER import
 * files from `src/mocks/` directly. When the backend API wrapper and auth provider
 * are ready, replace the bodies of these functions with real API calls without
 * changing any UI component.
 */

import usersMock from '../mocks/users.json'
import buildingsMock from '../mocks/buildings.json'
import metersMock from '../mocks/meters.json'
import alertsMock from '../mocks/alerts.json'
import { initialReadings } from '../mocks/readings.js'
import { getISTDateKey } from '../utils/formatters.js'

const MOCK_DELAY_MS = 400

// In-memory state for the mock session and newly entered readings (no token storage)
let currentUser = null
let readingsStore = [...initialReadings]
const alertsStore = [...alertsMock]

function delay(ms = MOCK_DELAY_MS) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function getDashboardSummary() {
  await delay()

  const meters = metersMock || []
  const meterById = new Map(meters.map((m) => [m.id, m]))
  const todayIST = getISTDateKey('2026-12-02T12:00:00.000Z')

  let electricityTodayKwh = 0
  let waterTodayLitres = 0

  readingsStore.forEach((r) => {
    if (getISTDateKey(r.timestamp_utc) !== todayIST) return
    const meter = meterById.get(r.meter_id)
    if (!meter) return
    if (meter.meter_type === 'electricity') {
      electricityTodayKwh += Number(r.value) || 0
    } else if (meter.meter_type === 'water') {
      waterTodayLitres += Number(r.value) || 0
    }
  })

  const activeAlertsCount = alertsStore.filter((a) => a.status === 'new').length
  const activeMetersCount = meters.filter((m) => m.active).length

  return {
    electricityTodayKwh: Number(electricityTodayKwh.toFixed(1)),
    waterTodayLitres: Math.round(waterTodayLitres),
    activeAlertsCount,
    activeMetersCount,
    totalMetersCount: meters.length,
    latestAlerts: alertsStore.slice(0, 3),
  }
}

export async function getReadingsSeries(meterId = 'all', range = 'daily', meterType = 'electricity') {
  await delay()

  const meters = metersMock || []
  const matchingMeters =
    meterId && meterId !== 'all'
      ? meters.filter((m) => m.id === meterId)
      : meters.filter((m) => m.meter_type === meterType)

  const meterIds = new Set(matchingMeters.map((m) => m.id))
  const relevant = readingsStore
    .filter((r) => meterIds.has(r.meter_id))
    .sort((a, b) => Date.parse(a.timestamp_utc) - Date.parse(b.timestamp_utc))

  if (relevant.length === 0) {
    return { labels: [], values: [], unit: meterType === 'water' ? 'litres' : 'kWh' }
  }

  const anchorMs = Date.parse(relevant[relevant.length - 1].timestamp_utc)

  if (range === 'daily') {
    const cutoff = anchorMs - 24 * 3600 * 1000
    const buckets = new Map()

    relevant
      .filter((r) => Date.parse(r.timestamp_utc) > cutoff)
      .forEach((r) => {
        const hourKey = r.timestamp_utc.slice(0, 13) + ':00:00.000Z'
        buckets.set(hourKey, (buckets.get(hourKey) || 0) + (Number(r.value) || 0))
      })

    const points = Array.from(buckets.entries()).map(([ts, val]) => ({
      timestamp_utc: ts,
      value: Number(val.toFixed(2)),
    }))

    return {
      points,
      unit: meterType === 'water' ? 'litres' : 'kWh',
    }
  }

  // Weekly or Monthly: aggregate by IST calendar day
  const daysBack = range === 'monthly' ? 30 : 7
  const cutoff = anchorMs - daysBack * 24 * 3600 * 1000
  const dayBuckets = new Map()

  relevant
    .filter((r) => Date.parse(r.timestamp_utc) >= cutoff)
    .forEach((r) => {
      const dayKey = getISTDateKey(r.timestamp_utc)
      dayBuckets.set(dayKey, (dayBuckets.get(dayKey) || 0) + (Number(r.value) || 0))
    })

  const points = Array.from(dayBuckets.entries()).map(([dayKey, val]) => ({
    timestamp_utc: `${dayKey}T06:30:00.000Z`,
    value: Number(val.toFixed(2)),
  }))

  return {
    points,
    unit: meterType === 'water' ? 'litres' : 'kWh',
  }
}

export async function getMeters() {
  await delay()
  return [...(metersMock || [])]
}

export async function getRecentReadings(limit = 20) {
  await delay()
  const meterById = new Map((metersMock || []).map((m) => [m.id, m]))
  return [...readingsStore]
    .sort((a, b) => Date.parse(b.timestamp_utc) - Date.parse(a.timestamp_utc))
    .slice(0, limit)
    .map((r) => ({
      ...r,
      meter: meterById.get(r.meter_id) || null,
    }))
}

export async function createReading(payload) {
  await delay()

  if (!payload || !payload.meter_id || payload.value === undefined || payload.value === null) {
    throw new Error('Meter, reading value, and timestamp are required.')
  }

  const numericValue = Number(payload.value)
  if (Number.isNaN(numericValue) || numericValue < 0) {
    throw new Error('Reading value must be a number greater than or equal to 0.')
  }

  const created = {
    id: `r-${Date.now()}`,
    meter_id: payload.meter_id,
    timestamp_utc: payload.timestamp_utc || new Date().toISOString(),
    value: numericValue,
    source: payload.source || 'manual',
  }

  readingsStore = [created, ...readingsStore]
  return created
}

export async function getBuildings() {
  await delay()
  return [...(buildingsMock || [])]
}

export async function getAlerts() {
  await delay()
  return [...alertsStore].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))
}

export async function login(email, password) {
  await delay()

  const normalized = (email || '').trim().toLowerCase()
  if (!normalized || !password) {
    throw new Error('Please enter both email and password.')
  }

  const matched = usersMock.find((u) => u.email.toLowerCase() === normalized)
  if (!matched || password.length < 4) {
    throw new Error('Invalid email or password. Try one of the demo accounts.')
  }

  currentUser = { ...matched }
  return currentUser
}

export async function logout() {
  await delay(200)
  currentUser = null
  return true
}

export async function getCurrentUser() {
  return currentUser ? { ...currentUser } : null
}
