import { useEffect } from 'react'
import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Gauge, Building2, Bell, Users, FileBarChart2, X } from 'lucide-react'
import Logo from '../components/Logo.jsx'

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/readings', label: 'Readings', icon: Gauge },
  { to: '/buildings', label: 'Buildings', icon: Building2 },
  { to: '/alerts', label: 'Alerts', icon: Bell },
  { to: '/reports', label: 'Insights & Reports', icon: FileBarChart2 },
  { to: '/users', label: 'Users', icon: Users, staffOnly: true },
]

function SidebarContent({ onNavigate, onClose, showClose = false, user }) {
  return (
    <div className="flex h-full flex-col justify-between px-4 py-5">
      <div>
        <div className="flex items-center justify-between px-2 pb-6">
          <Logo />
          {showClose ? (
            <button
              type="button"
              onClick={onClose}
              aria-label="Close navigation menu"
              className="rounded-lg p-1.5 text-ink-secondary transition-colors duration-150 hover:bg-bg hover:text-ink lg:hidden"
            >
              <X className="h-5 w-5" strokeWidth={1.75} />
            </button>
          ) : null}
        </div>

        <nav aria-label="Primary navigation" className="space-y-1">
          {NAV_ITEMS.filter((item) => !item.staffOnly || ['admin', 'manager'].includes(user?.role)).map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={onNavigate}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors duration-150 ${
                  isActive
                    ? 'bg-brand-tint text-brand-hover dark:text-brand'
                    : 'text-ink-secondary hover:bg-bg hover:text-ink'
                }`
              }
            >
              <Icon className="h-[18px] w-[18px] shrink-0" strokeWidth={1.75} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="rounded-xl border border-border bg-bg p-3.5">
        <p className="text-xs font-medium text-ink">Campus Monitoring</p>
        <p className="mt-0.5 text-xs text-ink-secondary">
          See every unit. Save every drop.
        </p>
      </div>
    </div>
  )
}

export default function Sidebar({ mobileOpen, onClose, user }) {
  useEffect(() => {
    if (!mobileOpen) return undefined
    function handleKeyDown(e) {
      if (e.key === 'Escape') onClose?.()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [mobileOpen, onClose])

  return (
    <>
      {/* Desktop fixed sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-border bg-surface lg:block">
        <div className="sticky top-0 h-screen">
          <SidebarContent user={user} />
        </div>
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen ? (
        <div
          className="fixed inset-0 z-40 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Navigation menu"
        >
          <div
            className="fixed inset-0 bg-black/35 transition-opacity duration-200"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="relative z-50 flex w-72 max-w-[80vw] flex-col border-r border-border bg-surface shadow-xl">
            <SidebarContent onNavigate={onClose} onClose={onClose} showClose user={user} />
          </aside>
        </div>
      ) : null}
    </>
  )
}
