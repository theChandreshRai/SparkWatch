import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { AlertCircle, Eye, EyeOff, LogIn, Zap, Droplets, Bell } from 'lucide-react'
import Logo from '../components/Logo.jsx'
import { useAuth } from '../context/AuthContext.jsx'

const DEMO_ACCOUNTS = [
  { email: 'admin@demo.com', roleLabel: 'Admin' },
  { email: 'manager@demo.com', roleLabel: 'Manager' },
  { email: 'resident@demo.com', roleLabel: 'Resident' },
]

function ContourPattern() {
  return (
    <svg
      className="pointer-events-none absolute inset-0 h-full w-full opacity-[0.14]"
      viewBox="0 0 800 800"
      preserveAspectRatio="xMidYMid slice"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M-60 180C120 120 220 260 400 210C580 160 660 60 860 120"
        stroke="white"
        strokeWidth="1.5"
      />
      <path
        d="M-60 250C140 190 250 320 420 270C590 220 680 130 860 190"
        stroke="white"
        strokeWidth="1.5"
      />
      <path
        d="M-60 330C150 270 270 390 440 340C610 290 690 210 860 270"
        stroke="white"
        strokeWidth="1.5"
      />
      <path
        d="M-60 430C120 380 260 480 430 430C600 380 700 310 860 370"
        stroke="white"
        strokeWidth="1.5"
      />
      <path
        d="M-60 530C140 490 280 570 460 520C640 470 710 410 860 470"
        stroke="white"
        strokeWidth="1.5"
      />
      <path
        d="M-60 630C130 590 290 660 470 620C650 580 720 520 860 580"
        stroke="white"
        strokeWidth="1.5"
      />
      <circle cx="620" cy="180" r="110" stroke="white" strokeWidth="1.25" />
      <circle cx="620" cy="180" r="165" stroke="white" strokeWidth="1.25" />
      <circle cx="170" cy="620" r="130" stroke="white" strokeWidth="1.25" />
    </svg>
  )
}

export default function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (user) {
    const target = location.state?.from?.pathname || '/'
    return <Navigate to={target} replace />
  }

  function handleSelectDemo(demoEmail) {
    setEmail(demoEmail)
    setPassword('demo1234')
    setError('')
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')

    const trimmedEmail = email.trim()
    if (!trimmedEmail) {
      setError('Email address is required.')
      return
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setError('Please enter a valid email address.')
      return
    }
    if (!password) {
      setError('Password is required.')
      return
    }
    if (password.length < 4) {
      setError('Password must be at least 4 characters.')
      return
    }

    setSubmitting(true)
    try {
      await login(trimmedEmail, password)
      const destination = location.state?.from?.pathname || '/'
      navigate(destination, { replace: true })
    } catch (err) {
      setError(err?.message || 'Unable to sign in. Check your credentials and try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-bg lg:flex-row">
      {/* Left Brand Panel */}
      <aside className="relative flex flex-col justify-between overflow-hidden bg-brand px-6 py-8 text-white sm:px-10 sm:py-10 lg:w-1/2 lg:px-14 lg:py-14">
        <ContourPattern />

        <div className="relative z-10">
          <Logo showTagline inverted />
        </div>

        <div className="relative z-10 my-8 max-w-md lg:my-0">
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
            See every unit. Save every drop.
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-white/85">
            Calm, transparent electricity and water monitoring across campus hostels and academic
            blocks.
          </p>

          <ul className="mt-6 space-y-3 text-sm text-white/90">
            <li className="flex items-center gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white/15">
                <Zap className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
              </span>
              <span>Interval electricity tracking in kWh across every unit</span>
            </li>
            <li className="flex items-center gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white/15">
                <Droplets className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
              </span>
              <span>Continuous water flow monitoring in litres</span>
            </li>
            <li className="flex items-center gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white/15">
                <Bell className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
              </span>
              <span>Early alerts for night spikes and constant-flow leaks</span>
            </li>
          </ul>
        </div>

        <p className="relative z-10 hidden text-xs text-white/70 lg:block">
          SparkWatch Campus Utility Telemetry · Asia/Kolkata (IST)
        </p>
      </aside>

      {/* Right Sign-in Form Panel */}
      <main className="flex flex-1 items-center justify-center px-4 py-10 sm:px-8 lg:px-12">
        <div className="w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-card sm:p-8">
          <div>
            <h2 className="text-xl font-semibold tracking-tight text-ink">Sign in</h2>
            <p className="mt-1 text-sm text-ink-secondary">
              Use your campus account or pick a demo role below.
            </p>
          </div>

          <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-xs font-medium text-ink">
                Email address
              </label>
              <input
                id="login-email"
                type="email"
                autoComplete="email"
                placeholder="you@campus.edu"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value)
                  if (error) setError('')
                }}
                disabled={submitting}
                className="mt-1.5 w-full rounded-xl border border-border bg-bg px-3.5 py-2.5 text-sm text-ink transition-colors duration-150 focus:border-brand focus:bg-surface"
              />
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-medium text-ink">
                Password
              </label>
              <div className="relative mt-1.5">
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value)
                    if (error) setError('')
                  }}
                  disabled={submitting}
                  className="w-full rounded-xl border border-border bg-bg py-2.5 pl-3.5 pr-11 text-sm text-ink transition-colors duration-150 focus:border-brand focus:bg-surface"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute inset-y-0 right-1.5 my-auto flex h-8 w-8 items-center justify-center rounded-lg text-ink-secondary transition-colors duration-150 hover:bg-surface hover:text-ink"
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
                  ) : (
                    <Eye className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
                  )}
                </button>
              </div>
            </div>

            {error ? (
              <div
                role="alert"
                className="flex items-center gap-2 rounded-xl border border-border bg-danger-tint px-3.5 py-2.5 text-sm text-[#A83B3B] dark:text-danger"
              >
                <AlertCircle className="h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden="true" />
                <span>{error}</span>
              </div>
            ) : null}

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-sm font-medium text-white transition-colors duration-150 hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-60"
            >
              <LogIn className="h-4 w-4" strokeWidth={1.75} aria-hidden="true" />
              <span>{submitting ? 'Signing in...' : 'Sign in'}</span>
            </button>
          </form>

          {/* Demo Credential Chips */}
          <div className="mt-6 border-t border-border pt-5">
            <p className="text-xs font-medium text-ink-secondary">
              Demo accounts (click to autofill):
            </p>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {DEMO_ACCOUNTS.map((acct) => (
                <button
                  key={acct.email}
                  type="button"
                  onClick={() => handleSelectDemo(acct.email)}
                  disabled={submitting}
                  className="inline-flex items-center gap-1.5 rounded-full border border-border bg-bg px-3 py-1.5 text-xs font-medium text-ink transition-colors duration-150 hover:border-brand hover:bg-brand-tint hover:text-brand-hover dark:hover:text-brand"
                >
                  <span>{acct.email}</span>
                  <span className="text-[11px] text-ink-secondary">({acct.roleLabel})</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
