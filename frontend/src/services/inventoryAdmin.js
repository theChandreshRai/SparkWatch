import { apiRequest } from '../api/client.js'

export function createBuilding(name) {
  return apiRequest('/api/v1/buildings', { method: 'POST', body: { name } })
}

export function createFloor(buildingId, label) {
  return apiRequest('/api/v1/floors', {
    method: 'POST', body: { building_id: Number(buildingId), label },
  })
}

export function createUnit(floorId, name, wing) {
  return apiRequest('/api/v1/units', {
    method: 'POST', body: { floor_id: Number(floorId), name, wing: wing || null },
  })
}

export function createMeter(unitId, meterType, label) {
  return apiRequest('/api/v1/meters', {
    method: 'POST', body: { unit_id: Number(unitId), meter_type: meterType, label },
  })
}
