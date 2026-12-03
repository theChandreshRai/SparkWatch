import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

export default function StaffRoute() {
  const { user } = useAuth()
  return ['admin', 'manager'].includes(user?.role) ? <Outlet /> : <Navigate to="/" replace />
}
