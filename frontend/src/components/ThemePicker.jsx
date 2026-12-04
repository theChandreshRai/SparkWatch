import { Palette } from 'lucide-react'
import { THEMES, useTheme } from '../context/ThemeContext.jsx'

export default function ThemePicker() {
  const { theme, changeTheme } = useTheme()

  return (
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
  )
}
