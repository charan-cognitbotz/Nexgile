import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import api from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadCurrentUser = useCallback(async () => {
    const token = localStorage.getItem('factoryiq_token') || sessionStorage.getItem('factoryiq_token')
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const { data } = await api.get('/auth/me')
      setUser(data)
    } catch {
      localStorage.removeItem('factoryiq_token')
      sessionStorage.removeItem('factoryiq_token')
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadCurrentUser()
  }, [loadCurrentUser])

  const login = async (email, password, rememberMe = false) => {
    const { data } = await api.post('/auth/login', {
      email,
      password,
      remember_me: rememberMe,
    })
    if (rememberMe) {
      localStorage.setItem('factoryiq_token', data.access_token)
      sessionStorage.removeItem('factoryiq_token')
    } else {
      sessionStorage.setItem('factoryiq_token', data.access_token)
      localStorage.removeItem('factoryiq_token')
    }
    setUser(data.user)
    return data.user
  }

  const register = async (payload) => {
    const { data } = await api.post('/auth/register', payload)
    sessionStorage.setItem('factoryiq_token', data.access_token)
    setUser(data.user)
    return data.user
  }

  const logout = async () => {
    try {
      await api.post('/auth/logout')
    } catch {
      // Ignore logout network error
    } finally {
      localStorage.removeItem('factoryiq_token')
      sessionStorage.removeItem('factoryiq_token')
      setUser(null)
    }
  }

  const isAdmin = user?.role_name === 'Administrator'

  const hasPermission = (perm) => {
    if (!user) return false
    if (isAdmin) return true
    return user.permissions?.includes(perm)
  }

  const hasAnyPermission = (perms = []) => {
    if (!user) return false
    if (isAdmin) return true
    return perms.some((p) => user.permissions?.includes(p))
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
        refreshUser: loadCurrentUser,
        setUser,
        isAdmin,
        hasPermission,
        hasAnyPermission,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
