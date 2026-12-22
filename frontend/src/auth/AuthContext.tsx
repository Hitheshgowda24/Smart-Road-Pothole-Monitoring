import { createContext, useCallback, useContext, useEffect, useMemo, useState, type PropsWithChildren } from 'react'
import { api, tokenStore } from '../api/client'
import type { User } from '../api/types'

interface AuthState { user?: User; loading: boolean; error?: string; authenticated: boolean; login: (username: string, password: string) => Promise<void>; logout: () => void }
const AuthContext = createContext<AuthState | null>(null)
export function AuthProvider({ children }: PropsWithChildren) {
  const [user, setUser] = useState<User>(); const [loading, setLoading] = useState(Boolean(tokenStore.get())); const [error, setError] = useState<string>()
  const logout = useCallback(() => { tokenStore.clear(); setUser(undefined); setError(undefined) }, [])
  useEffect(() => { const unauthorized = () => logout(); window.addEventListener('auth:unauthorized', unauthorized); return () => window.removeEventListener('auth:unauthorized', unauthorized) }, [logout])
  useEffect(() => { if (!tokenStore.get()) { setLoading(false); return } api.me().then(setUser).catch((reason: Error) => { logout(); setError(reason.message) }).finally(() => setLoading(false)) }, [logout])
  const login = async (username: string, password: string) => { setLoading(true); setError(undefined); try { await api.login(username, password); setUser(await api.me()) } catch (reason) { tokenStore.clear(); const message = reason instanceof Error ? reason.message : 'Sign in failed.'; setError(message); throw reason } finally { setLoading(false) } }
  const value = useMemo(() => ({ user, loading, error, authenticated: Boolean(user), login, logout }), [user, loading, error, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
export function useAuth() { const value = useContext(AuthContext); if (!value) throw new Error('useAuth must be used inside AuthProvider'); return value }
