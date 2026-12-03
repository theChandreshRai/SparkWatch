import { createContext, useContext, useEffect, useState } from 'react'
import { apiRequest, getAccessToken, setAccessToken } from '../api/client.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    async function loadSession() {
      try {
        if (!getAccessToken()) return
        const current = await apiRequest('/api/v1/auth/me')
        if (active) setUser(current)
      } catch (error) {
        if (error.status === 401) setAccessToken(null)
      } finally {
        if (active) setLoading(false)
      }
    }
    loadSession()
    return () => {
      active = false
    }
  }, [])

  async function login(email, password) {
    const result = await apiRequest('/api/v1/auth/login', {
      method: 'POST',
      body: { email, password },
    })
    setAccessToken(result.access_token)
    try {
      const current = await apiRequest('/api/v1/auth/me')
      setUser(current)
      return current
    } catch (error) {
      setAccessToken(null)
      throw error
    }
  }

  function logout() {
    setAccessToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
