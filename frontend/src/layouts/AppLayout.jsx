import { useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import Sidebar from './Sidebar.jsx'
import Navbar from './Navbar.jsx'
import { useAuth } from '../context/AuthContext.jsx'

const ROUTE_TITLES = {
  '/': 'Dashboard',
  '/readings': 'Readings',
  '/buildings': 'Buildings',
  '/alerts': 'Alerts',
  '/reports': 'Insights & Reports',
  '/users': 'Manage Users',
}

export default function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const { user, logout } = useAuth()

  const pageTitle = ROUTE_TITLES[location.pathname] || 'SparkWatch'

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <div className="flex min-h-screen bg-bg text-ink">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} user={user} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          title={pageTitle}
          user={user}
          onOpenMenu={() => setMobileOpen(true)}
          onLogout={handleLogout}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
