import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import api, { setTokens } from '../services/api'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [me, setMe] = useState(null)
  const [ready, setReady] = useState(false)
  const [toast, setToast] = useState('')
  const notify = useCallback(m => { setToast(m); setTimeout(() => setToast(''), 2600) }, [])

  const load = useCallback(async () => {
    if (!localStorage.getItem('tok')) { setMe(null); setReady(true); return }
    try { setMe((await api.get('/auth/me/')).data) } catch { setMe(null) }
    setReady(true)
  }, [])
  useEffect(() => { load(); const h = () => setMe(null); window.addEventListener('auth-expired', h); return () => window.removeEventListener('auth-expired', h) }, [load])

  const login = async (username, password) => { const { data } = await api.post('/auth/login/', { username, password }); setTokens(data); await load() }
  const logout = async () => {
    try { const t = JSON.parse(localStorage.getItem('tok') || 'null'); if (t) await api.post('/auth/logout/', { refresh: t.refresh }) } catch {}
    setTokens(null); setMe(null)
  }
  return <Ctx.Provider value={{ me, ready, login, logout, reload: load, notify, toast }}>{children}</Ctx.Provider>
}
