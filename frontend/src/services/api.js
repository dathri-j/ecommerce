import axios from 'axios'
const api = axios.create({ baseURL: '/api' })
const get = () => JSON.parse(localStorage.getItem('tok') || 'null')
export const setTokens = t => (t ? localStorage.setItem('tok', JSON.stringify(t)) : localStorage.removeItem('tok'))

api.interceptors.request.use(c => { const t = get(); if (t) c.headers.Authorization = 'Bearer ' + t.access; return c })
let refreshing = null
api.interceptors.response.use(r => r, async err => {
  const orig = err.config, t = get()
  if (err.response?.status === 401 && t && !orig._retry && !orig.url.includes('/auth/')) {
    orig._retry = true
    refreshing = refreshing || axios.post('/api/auth/refresh/', { refresh: t.refresh }).finally(() => (refreshing = null))
    try { const r = await refreshing; setTokens({ ...t, ...r.data }); return api(orig) }
    catch { setTokens(null); window.dispatchEvent(new Event('auth-expired')) }
  }
  return Promise.reject(err)
})
export default api
