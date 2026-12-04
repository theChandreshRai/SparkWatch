import { useCallback, useEffect, useMemo, useState } from 'react'
import { Building2, ChevronDown, ChevronRight, Layers, DoorOpen, Zap, Droplets } from 'lucide-react'
import { getBuildings, getBuildingMeters } from '../services/dataSource.js'
import { formatISTDateTime, getUnitForMeterType } from '../utils/formatters.js'
import { EmptyState, ErrorState } from '../components/StateFeedback.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import InventoryForms from '../components/InventoryForms.jsx'

function MeterChip({ meter }) {
  const isWater = meter?.meter_type === 'water'
  const isActive = meter?.active !== false
  const unit = getUnitForMeterType(meter?.meter_type)
  const Icon = isWater ? Droplets : Zap
  const status = meter?.reporting_status || (isActive ? 'no_data' : 'inactive')
  const statusLabel = { recent: 'Reporting', stale: 'Stale', no_data: 'No readings', inactive: 'Inactive' }[status]
  const statusClass = { recent: 'bg-success-tint text-success', stale: 'bg-warning-tint text-warning', no_data: 'bg-surface text-ink-secondary', inactive: 'bg-surface text-ink-secondary' }[status]

  const chipClasses = !isActive
    ? 'border-border bg-bg text-ink-secondary'
    : isWater
      ? 'border-border bg-water-tint text-[#24648B] dark:text-water'
      : 'border-border bg-electricity-tint text-[#9A6612] dark:text-electricity'

  const iconClasses = !isActive
    ? 'text-ink-secondary'
    : isWater
      ? 'text-water'
      : 'text-electricity'

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-colors duration-150 ${chipClasses}`}
    >
      <Icon className={`h-3.5 w-3.5 shrink-0 ${iconClasses}`} strokeWidth={1.85} aria-hidden="true" />
      <span>
        {meter?.label || (isWater ? 'Water' : 'Electricity')} ({unit})
      </span>
      <span className={`ml-0.5 rounded-full px-1.5 py-0.5 text-[10px] font-medium ${statusClass}`}>{statusLabel}</span>
      {meter?.last_reading_utc ? <span className="text-[10px] font-normal text-ink-secondary">Last: {formatISTDateTime(meter.last_reading_utc)}</span> : null}
    </span>
  )
}

export default function BuildingsPage() {
  const { user } = useAuth()
  const [buildings, setBuildings] = useState([])
  const [meters, setMeters] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [collapsed, setCollapsed] = useState({})

  const loadData = useCallback(async (showLoading = true) => {
    if (showLoading) setLoading(true)
    setError('')
    try {
      const [buildingList, meterList] = await Promise.all([getBuildings(), getBuildingMeters()])
      setBuildings(Array.isArray(buildingList) ? buildingList : [])
      setMeters(Array.isArray(meterList) ? meterList : [])
    } catch (err) {
      setError(err?.message || 'Unable to load buildings and meters.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const metersByUnit = useMemo(() => {
    const map = new Map()
    meters.forEach((m) => {
      if (!m?.unit_id) return
      const current = map.get(m.unit_id) || []
      current.push(m)
      map.set(m.unit_id, current)
    })
    return map
  }, [meters])

  function isExpanded(key) {
    return collapsed[key] !== true
  }

  function toggleNode(key) {
    setCollapsed((prev) => ({
      ...prev,
      [key]: !prev[key],
    }))
  }

  if (loading) {
    return (
      <div className="space-y-4" aria-busy="true">
        {[1, 2].map((idx) => (
          <div key={idx} className="rounded-2xl border border-border bg-surface p-5 shadow-card">
            <div className="h-5 w-44 animate-pulse rounded bg-border" />
            <div className="mt-4 space-y-3">
              <div className="h-14 animate-pulse rounded-xl bg-bg" />
              <div className="h-14 animate-pulse rounded-xl bg-bg" />
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (error) {
    return <ErrorState message={error} onRetry={loadData} />
  }

  if (buildings.length === 0) {
    return (
      <div className="space-y-4">
        {user?.role === 'admin' ? <InventoryForms buildings={buildings} onCreated={() => loadData(false)} /> : null}
        <EmptyState
          icon={Building2}
          title="No buildings configured"
          message="Campus buildings, floors, and meters will appear here once added."
        />
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {user?.role === 'admin' ? <InventoryForms buildings={buildings} onCreated={() => loadData(false)} /> : null}
      <div className="rounded-2xl border border-border bg-surface px-5 py-4 shadow-card">
        <h2 className="text-base font-semibold text-ink">Campus Hierarchy</h2>
        <p className="mt-0.5 text-xs text-ink-secondary">
          Expand buildings, floors, and units to inspect electricity (amber), water (aqua), and
          each meter's reporting status and last reading. Reporting means a reading arrived within 2 hours;
          stale means it has been longer. Inactive is an admin setting.
        </p>
      </div>

      {buildings.map((building) => {
        const bKey = `b-${building.id}`
        const bOpen = isExpanded(bKey)
        const floors = Array.isArray(building?.floors) ? building.floors : []

        return (
          <section
            key={building.id}
            className="rounded-2xl border border-border bg-surface shadow-card"
          >
            <button
              type="button"
              onClick={() => toggleNode(bKey)}
              aria-expanded={bOpen}
              className="flex w-full items-center justify-between gap-3 rounded-2xl px-5 py-4 text-left transition-colors duration-150 hover:bg-bg"
            >
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-tint text-brand-hover dark:text-brand">
                  <Building2 className="h-[18px] w-[18px]" strokeWidth={1.75} aria-hidden="true" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-ink">
                    {building.name || 'Unnamed Building'}
                  </h3>
                  <p className="text-xs text-ink-secondary">
                    {floors.length} {floors.length === 1 ? 'floor' : 'floors'}
                  </p>
                </div>
              </div>
              {bOpen ? (
                <ChevronDown className="h-5 w-5 text-ink-secondary" strokeWidth={1.75} />
              ) : (
                <ChevronRight className="h-5 w-5 text-ink-secondary" strokeWidth={1.75} />
              )}
            </button>

            {bOpen ? (
              <div className="border-t border-border px-4 py-4 sm:px-5">
                {floors.length === 0 ? (
                  <p className="text-xs text-ink-secondary">No floors listed in this building.</p>
                ) : (
                  <div className="space-y-3">
                    {floors.map((floor) => {
                      const fKey = `f-${floor.id}`
                      const fOpen = isExpanded(fKey)
                      const units = Array.isArray(floor?.units) ? floor.units : []

                      return (
                        <div key={floor.id} className="rounded-xl border border-border bg-bg">
                          <button
                            type="button"
                            onClick={() => toggleNode(fKey)}
                            aria-expanded={fOpen}
                            className="flex w-full items-center justify-between gap-3 rounded-xl px-4 py-3 text-left transition-colors duration-150 hover:bg-surface"
                          >
                            <div className="flex items-center gap-2.5">
                              <Layers
                                className="h-4 w-4 text-ink-secondary"
                                strokeWidth={1.75}
                                aria-hidden="true"
                              />
                              <span className="text-sm font-medium text-ink">
                                {floor.label || 'Floor'}
                              </span>
                              <span className="text-xs text-ink-secondary">
                                ({units.length} {units.length === 1 ? 'unit' : 'units'})
                              </span>
                            </div>
                            {fOpen ? (
                              <ChevronDown
                                className="h-4 w-4 text-ink-secondary"
                                strokeWidth={1.75}
                              />
                            ) : (
                              <ChevronRight
                                className="h-4 w-4 text-ink-secondary"
                                strokeWidth={1.75}
                              />
                            )}
                          </button>

                          {fOpen ? (
                            <div className="space-y-2.5 border-t border-border px-4 py-3">
                              {units.length === 0 ? (
                                <p className="text-xs text-ink-secondary">
                                  No units listed on this floor.
                                </p>
                              ) : (
                                units.map((unit) => {
                                  const uKey = `u-${unit.id}`
                                  const uOpen = isExpanded(uKey)
                                  const unitMeters = metersByUnit.get(unit.id) || []

                                  return (
                                    <div
                                      key={unit.id}
                                      className="rounded-xl border border-border bg-surface"
                                    >
                                      <button
                                        type="button"
                                        onClick={() => toggleNode(uKey)}
                                        aria-expanded={uOpen}
                                        className="flex w-full items-center justify-between gap-2 rounded-xl px-3.5 py-2.5 text-left transition-colors duration-150 hover:bg-bg"
                                      >
                                        <div className="flex flex-wrap items-center gap-2">
                                          <DoorOpen
                                            className="h-4 w-4 text-ink-secondary"
                                            strokeWidth={1.75}
                                            aria-hidden="true"
                                          />
                                          <span className="text-sm font-medium text-ink">
                                            {unit.name || 'Unit'}
                                          </span>
                                          {unit.wing ? (
                                            <span className="rounded-full bg-bg px-2 py-0.5 text-[11px] text-ink-secondary">
                                              {unit.wing} Wing
                                            </span>
                                          ) : null}
                                        </div>
                                        <div className="flex items-center gap-2">
                                          <span className="text-xs text-ink-secondary">
                                            {unitMeters.length}{' '}
                                            {unitMeters.length === 1 ? 'meter' : 'meters'}
                                          </span>
                                          {uOpen ? (
                                            <ChevronDown
                                              className="h-4 w-4 text-ink-secondary"
                                              strokeWidth={1.75}
                                            />
                                          ) : (
                                            <ChevronRight
                                              className="h-4 w-4 text-ink-secondary"
                                              strokeWidth={1.75}
                                            />
                                          )}
                                        </div>
                                      </button>

                                      {uOpen ? (
                                        <div className="border-t border-border px-3.5 py-3">
                                          {unitMeters.length === 0 ? (
                                            <p className="text-xs text-ink-secondary">
                                              No meters assigned to this unit.
                                            </p>
                                          ) : (
                                            <div className="flex flex-wrap gap-2">
                                              {unitMeters.map((meter) => (
                                                <MeterChip key={meter.id} meter={meter} />
                                              ))}
                                            </div>
                                          )}
                                        </div>
                                      ) : null}
                                    </div>
                                  )
                                })
                              )}
                            </div>
                          ) : null}
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            ) : null}
          </section>
        )
      })}
    </div>
  )
}
