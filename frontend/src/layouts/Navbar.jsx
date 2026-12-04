import { Menu, LogOut, ShieldCheck, UserCheck, Home, Palette } from 'lucide-react'
import { THEMES, useTheme } from '../context/ThemeContext.jsx'

const ROLE_BADGE_MAP = {
  admin: {
    label: 'Admin',
    icon: ShieldCheck,
    classes: 'bg-brand-tint text-brand-hover dark:text-brand',
  },
  manager: {
    label: 'Manager',
    icon: UserCheck,
    classes: 'bg-water-tint text-[#24648B] dark:text-water',
  },
  resident: {
    label: 'Resident',
    icon: Home,
    classes: 'bg-electricity-tint text-[#9A6612] dark:text-electricity',
  },
}

export default function Navbar({ title, user, onOpenMenu, onLogout }) {
  const { theme, changeTheme } = useTheme()
  const roleKey = user?.role || 'resident'
  const badge = ROLE_BADGE_MAP[roleKey] || ROLE_BADGE_MAP.resident
  const RoleIcon = badge.icon

  return (
    <header className="sticky top-0 z-20 border-b border-border bg-surface">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            onClick={onOpenMenu}
            aria-label="Open navigation menu"
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface text-ink-secondary transition-colors duration-150 hover:bg-bg hover:text-ink lg:hidden"
          >
            <Menu className="h-5 w-5" strokeWidth={1.75} />
          </button>
          <h1 className="truncate text-lg font-semibold tracking-tight text-ink sm:text-xl">
            {title || 'SparkWatch'}
          </h1>
        </div>

        <div className="flex shrink-0 items-center gap-3">
          <label className="inline-flex items-center gap-1.5 rounded-xl border border-border bg-surface px-2 py-1.5 text-sm text-ink-secondary" title="Color theme">
            <Palette className="h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden="true" />
            <span className="sr-only">Color theme</span>
            <select
              value={theme}
              onChange={(event) => changeTheme(event.target.value)}
              aria-label="Color theme"
              className="max-w-20 bg-transparent text-sm text-ink"
            >
              {THEMES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
            </select>
          </label>
          {user ? (
            <div className="flex items-center gap-2.5">
              <span className="hidden text-sm font-medium text-ink sm:inline">
                {user.name || user.email}
              </span>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${badge.classes}`}
              >
                <RoleIcon className="h-3.5 w-3.5" strokeWidth={1.75} aria-hidden="true" />
                <span>{badge.label}</span>
              </span>
            </div>
          ) : null}

          <button
            type="button"
            onClick={onLogout}
            aria-label="Log out"
            className="inline-flex items-center gap-1.5 rounded-xl border border-border bg-surface px-3 py-1.5 text-sm font-medium text-ink-secondary transition-colors duration-150 hover:bg-bg hover:text-ink"
          >
            <LogOut className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
            <span className="hidden sm:inline">Log out</span>
          </button>
        </div>
      </div>
    </header>
  )
}
