export const inr = n => '₹' + Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })
export const list = d => (d && d.results) || d || []
export const errMsg = e => {
  const d = e?.response?.data
  if (!d) return e?.message || 'Request failed'
  return d.detail || Object.values(d).flat().join(' ') || 'Request failed'
}
// Product image: remote photo URLs are used as-is; our own uploads become same-origin paths (works behind HTTPS proxies)
const norm = u => { try { const x = new URL(u, location.origin); return x.origin === location.origin ? x.pathname : x.href } catch { return u } }
export const imgUrl = p => { const i = p?.images?.find(x => x.is_primary) || p?.images?.[0]; return i?.url ? norm(i.url) : null }
export const imgSrc = i => (i?.url ? norm(i.url) : null)
// Shown if a photo fails to load
export const FALLBACK_IMG = 'data:image/svg+xml;utf8,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 600 600"><rect width="600" height="600" fill="#e9ecf5"/><g fill="none" stroke="#9aa3b8" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"><rect x="170" y="200" width="260" height="200" rx="22"/><circle cx="300" cy="300" r="48"/><path d="M240 200l20-34h80l20 34"/></g><text x="300" y="460" font-family="sans-serif" font-size="26" fill="#7b849c" text-anchor="middle">Image unavailable</text></svg>')
