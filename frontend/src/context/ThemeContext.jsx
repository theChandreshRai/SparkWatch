import { createContext, useContext, useState } from 'react'

const STORAGE_KEY = 'sparkwatch-theme'
export const THEMES = [
  { id: 'light', label: 'Light' },
  { id: 'dark', label: 'Dark' },
  { id: 'ocean', label: 'Ocean' },
  { id: 'sunset', label: 'Sunset' },
]

const ThemeContext = createContext(null)

export function readTheme() {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY)
    return THEMES.some((item) => item.id === saved) ? saved : 'light'
  } catch {
    return 'light'
  }
}

export function applyTheme(theme) {
  const root = document.documentElement
  root.classList.remove('dark', 'theme-ocean', 'theme-sunset')
  if (theme === 'dark') root.classList.add('dark')
  if (theme === 'ocean' || theme === 'sunset') root.classList.add(`theme-${theme}`)
  root.style.colorScheme = theme === 'dark' ? 'dark' : 'light'
}

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(readTheme)

  function changeTheme(next) {
    if (!THEMES.some((item) => item.id === next)) return
    applyTheme(next)
    setTheme(next)
    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      // The selected theme still works when storage is unavailable.
    }
  }

  return <ThemeContext.Provider value={{ theme, changeTheme }}>{children}</ThemeContext.Provider>
}

export function useTheme() {
  const context = useContext(ThemeContext)
  if (!context) throw new Error('useTheme must be used inside ThemeProvider')
  return context
}
