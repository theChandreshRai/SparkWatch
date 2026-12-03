import { useState } from 'react'
import { createBuilding, createFloor, createMeter, createUnit } from '../services/inventoryAdmin.js'

const inputClass = 'mt-1.5 w-full rounded-xl border border-border bg-bg px-3 py-2.5 text-sm text-ink focus:border-brand'

function CreateSection({ title, children, onSubmit, busy, message, error }) {
  return (
    <form onSubmit={onSubmit} className="rounded-2xl border border-border bg-surface p-5 shadow-card">
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      <div className="mt-4 space-y-3">{children}</div>
      {error ? <p className="mt-3 text-sm text-danger" role="alert">{error}</p> : null}
      {message ? <p className="mt-3 text-sm text-success" role="status">{message}</p> : null}
      <button type="submit" disabled={busy} className="mt-4 rounded-xl bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand-hover disabled:opacity-60">
        {busy ? 'Saving...' : title}
      </button>
    </form>
  )
}

export default function InventoryForms({ buildings, onCreated }) {
  const [buildingName, setBuildingName] = useState('')
  const [floorBuildingId, setFloorBuildingId] = useState('')
  const [floorLabel, setFloorLabel] = useState('')
  const [unitFloorId, setUnitFloorId] = useState('')
  const [unitName, setUnitName] = useState('')
  const [unitWing, setUnitWing] = useState('')
  const [meterUnitId, setMeterUnitId] = useState('')
  const [meterType, setMeterType] = useState('electricity')
  const [meterLabel, setMeterLabel] = useState('')
  const [busy, setBusy] = useState('')
  const [result, setResult] = useState({})

  const floors = buildings.flatMap((building) => building.floors.map((floor) => ({
    ...floor, buildingName: building.name,
  })))
  const units = buildings.flatMap((building) => building.floors.flatMap((floor) =>
    floor.units.map((unit) => ({ ...unit, buildingName: building.name, floorLabel: floor.label })),
  ))

  async function save(event, kind, action, clear) {
    event.preventDefault()
    setBusy(kind)
    setResult((current) => ({ ...current, [kind]: null }))
    try {
      await action()
      clear()
      setResult((current) => ({ ...current, [kind]: { message: `${kind} created.` } }))
      await onCreated()
    } catch (error) {
      setResult((current) => ({ ...current, [kind]: { error: error.message || `Unable to create ${kind.toLowerCase()}.` } }))
    } finally {
      setBusy('')
    }
  }

  return (
    <section className="space-y-4" aria-label="Add campus inventory">
      <div className="rounded-2xl border border-border bg-surface px-5 py-4 shadow-card">
        <h2 className="text-base font-semibold text-ink">Add campus inventory</h2>
        <p className="mt-1 text-xs text-ink-secondary">Create a building, then a floor, a unit, and finally a meter. These actions require an admin account.</p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <CreateSection title="Add building" busy={Boolean(busy)} message={result.building?.message} error={result.building?.error}
          onSubmit={(event) => save(event, 'building', () => createBuilding(buildingName.trim()), () => setBuildingName(''))}>
          <label className="block text-xs font-medium text-ink">Building name
            <input className={inputClass} required maxLength={100} value={buildingName} onChange={(e) => setBuildingName(e.target.value)} disabled={Boolean(busy)} />
          </label>
        </CreateSection>

        <CreateSection title="Add floor" busy={Boolean(busy)} message={result.floor?.message} error={result.floor?.error}
          onSubmit={(event) => save(event, 'floor', () => createFloor(floorBuildingId, floorLabel.trim()), () => setFloorLabel(''))}>
          <label className="block text-xs font-medium text-ink">Building
            <select className={inputClass} required value={floorBuildingId} onChange={(e) => setFloorBuildingId(e.target.value)} disabled={Boolean(busy)}>
              <option value="">Choose a building</option>
              {buildings.map((building) => <option key={building.id} value={building.id}>{building.name}</option>)}
            </select>
          </label>
          <label className="block text-xs font-medium text-ink">Floor label
            <input className={inputClass} required maxLength={50} value={floorLabel} onChange={(e) => setFloorLabel(e.target.value)} disabled={Boolean(busy)} />
          </label>
        </CreateSection>

        <CreateSection title="Add unit" busy={Boolean(busy)} message={result.unit?.message} error={result.unit?.error}
          onSubmit={(event) => save(event, 'unit', () => createUnit(unitFloorId, unitName.trim(), unitWing.trim()), () => { setUnitName(''); setUnitWing('') })}>
          <label className="block text-xs font-medium text-ink">Floor
            <select className={inputClass} required value={unitFloorId} onChange={(e) => setUnitFloorId(e.target.value)} disabled={Boolean(busy)}>
              <option value="">Choose a floor</option>
              {floors.map((floor) => <option key={floor.id} value={floor.id}>{floor.buildingName} · {floor.label}</option>)}
            </select>
          </label>
          <label className="block text-xs font-medium text-ink">Unit name
            <input className={inputClass} required maxLength={100} value={unitName} onChange={(e) => setUnitName(e.target.value)} disabled={Boolean(busy)} />
          </label>
          <label className="block text-xs font-medium text-ink">Wing (optional)
            <input className={inputClass} maxLength={100} value={unitWing} onChange={(e) => setUnitWing(e.target.value)} disabled={Boolean(busy)} />
          </label>
        </CreateSection>

        <CreateSection title="Add meter" busy={Boolean(busy)} message={result.meter?.message} error={result.meter?.error}
          onSubmit={(event) => save(event, 'meter', () => createMeter(meterUnitId, meterType, meterLabel.trim()), () => setMeterLabel(''))}>
          <label className="block text-xs font-medium text-ink">Unit
            <select className={inputClass} required value={meterUnitId} onChange={(e) => setMeterUnitId(e.target.value)} disabled={Boolean(busy)}>
              <option value="">Choose a unit</option>
              {units.map((unit) => <option key={unit.id} value={unit.id}>{unit.buildingName} · {unit.floorLabel} · {unit.name}</option>)}
            </select>
          </label>
          <label className="block text-xs font-medium text-ink">Meter type
            <select className={inputClass} value={meterType} onChange={(e) => setMeterType(e.target.value)} disabled={Boolean(busy)}>
              <option value="electricity">Electricity (kWh)</option>
              <option value="water">Water (litres)</option>
            </select>
          </label>
          <label className="block text-xs font-medium text-ink">Meter label
            <input className={inputClass} required maxLength={100} value={meterLabel} onChange={(e) => setMeterLabel(e.target.value)} disabled={Boolean(busy)} />
          </label>
        </CreateSection>
      </div>
    </section>
  )
}
