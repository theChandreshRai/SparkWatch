import { useEffect, useMemo, useState } from 'react'
import { UserPlus, Users } from 'lucide-react'
import { createUser, getBuildings, getUsers } from '../services/dataSource.js'
import { EmptyState, ErrorState } from '../components/StateFeedback.jsx'
import { useAuth } from '../context/AuthContext.jsx'

const emptyForm = { name: '', email: '', password: '', role: 'resident', buildingId: '', unitId: '' }

export default function UsersPage() {
  const { user: actor } = useAuth()
  const [users, setUsers] = useState([])
  const [buildings, setBuildings] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')

  const units = useMemo(() => buildings.flatMap((building) =>
    building.floors.flatMap((floor) => floor.units.map((unit) => ({
      ...unit,
      buildingName: building.name,
      floorLabel: floor.label,
    }))),
  ), [buildings])

  async function loadData() {
    setLoading(true)
    setError('')
    try {
      const [userList, buildingList] = await Promise.all([getUsers(), getBuildings()])
      setUsers(userList)
      setBuildings(buildingList)
    } catch (err) {
      setError(err?.message || 'Unable to load users and buildings.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadData() }, [])

  function update(field, value) {
    setForm((current) => ({ ...current, [field]: value }))
    setFormError('')
    setSuccess('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')
    setSuccess('')
    if (form.password.length < 8) {
      setFormError('Password must contain at least 8 characters.')
      return
    }
    if (form.role === 'manager' && !form.buildingId) {
      setFormError('Choose a building for the manager.')
      return
    }
    if (form.role === 'resident' && !form.unitId) {
      setFormError('Choose a unit for the resident.')
      return
    }

    const payload = {
      name: form.name.trim(),
      email: form.email.trim(),
      password: form.password,
      role: form.role,
      building_id: form.role === 'manager' ? Number(form.buildingId) : null,
      unit_id: form.role === 'resident' ? Number(form.unitId) : null,
    }
    setSaving(true)
    try {
      const created = await createUser(payload)
      setUsers((current) => [...current, created])
      setForm(emptyForm)
      setSuccess(`${created.name} was created as a ${created.role}.`)
    } catch (err) {
      setFormError(err?.message || 'Unable to create account.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <p className="text-sm text-ink-secondary">Loading users...</p>
  if (error) return <ErrorState message={error} onRetry={loadData} />

  const inputClass = 'mt-1.5 w-full rounded-xl border border-border bg-bg px-3 py-2.5 text-sm text-ink focus:border-brand'

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6">
        <div className="flex items-center gap-2">
          <UserPlus className="h-5 w-5 text-brand" aria-hidden="true" />
          <h2 className="text-base font-semibold text-ink">Create account</h2>
        </div>
        <p className="mt-1 text-sm text-ink-secondary">
          {actor?.role === 'admin'
            ? 'Create admins, managers, or residents. Managers belong to a building; residents belong to a unit.'
            : 'Create residents in your assigned building. Each resident belongs to one unit.'}
        </p>
        <form onSubmit={handleSubmit} className="mt-5 grid gap-4 sm:grid-cols-2">
          <label className="text-xs font-medium text-ink">
            Name
            <input className={inputClass} value={form.name} onChange={(e) => update('name', e.target.value)} required maxLength={100} disabled={saving} />
          </label>
          <label className="text-xs font-medium text-ink">
            Email
            <input className={inputClass} type="email" value={form.email} onChange={(e) => update('email', e.target.value)} required maxLength={255} disabled={saving} />
          </label>
          <label className="text-xs font-medium text-ink">
            Password for the new account
            <input className={inputClass} type="password" autoComplete="new-password" value={form.password} onChange={(e) => update('password', e.target.value)} required minLength={8} disabled={saving} />
          </label>
          <label className="text-xs font-medium text-ink">
            Role
            <select className={inputClass} value={form.role} onChange={(e) => setForm((current) => ({ ...current, role: e.target.value, buildingId: '', unitId: '' }))} disabled={saving}>
              <option value="resident">Resident</option>
              {actor?.role === 'admin' ? <option value="manager">Manager</option> : null}
              {actor?.role === 'admin' ? <option value="admin">Admin</option> : null}
            </select>
          </label>
          {form.role === 'manager' ? (
            <label className="text-xs font-medium text-ink sm:col-span-2">
              Assigned building
              <select className={inputClass} value={form.buildingId} onChange={(e) => update('buildingId', e.target.value)} required disabled={saving}>
                <option value="">Choose a building</option>
                {buildings.map((building) => <option key={building.id} value={building.id}>{building.name}</option>)}
              </select>
            </label>
          ) : null}
          {form.role === 'resident' ? (
            <label className="text-xs font-medium text-ink sm:col-span-2">
              Assigned unit
              <select className={inputClass} value={form.unitId} onChange={(e) => update('unitId', e.target.value)} required disabled={saving}>
                <option value="">Choose a unit</option>
                {units.map((unit) => <option key={unit.id} value={unit.id}>{unit.buildingName} · {unit.floorLabel} · {unit.name}</option>)}
              </select>
            </label>
          ) : null}
          {formError ? <p className="text-sm text-danger sm:col-span-2" role="alert">{formError}</p> : null}
          {success ? <p className="text-sm text-success sm:col-span-2" role="status">{success}</p> : null}
          <div className="sm:col-span-2">
            <button type="submit" disabled={saving} className="rounded-xl bg-brand px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-hover disabled:opacity-60">
              {saving ? 'Creating...' : 'Create account'}
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-2xl border border-border bg-surface p-5 shadow-card sm:p-6">
        <h2 className="text-base font-semibold text-ink">Accounts</h2>
        <p className="mt-1 text-xs text-ink-secondary">
          {actor?.role === 'admin' ? 'All accounts are listed.' : 'Residents in your building are listed.'} Passwords are never shown here.
        </p>
        {users.length === 0 ? (
          <EmptyState icon={Users} title="No accounts yet" message="Create the first account above." />
        ) : (
          <ul className="mt-4 divide-y divide-border">
            {users.map((user) => (
              <li key={user.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
                <div>
                  <p className="font-medium text-ink">{user.name}</p>
                  <p className="text-xs text-ink-secondary">{user.email}</p>
                </div>
                <span className="rounded-full bg-bg px-2.5 py-1 text-xs capitalize text-ink-secondary">{user.role}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
