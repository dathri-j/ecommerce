export const inr = n => '₹' + Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })
export const list = d => (d && d.results) || d || []
export const errMsg = e => {
  const d = e?.response?.data
  if (!d) return e?.message || 'Request failed'
  return d.detail || Object.values(d).flat().join(' ') || 'Request failed'
}
// Use a same-origin path so images work behind Render's HTTPS proxy
export const imgUrl = p => { const i = p?.images?.find(x => x.is_primary) || p?.images?.[0]; if (!i) return null; try { return new URL(i.image, location.origin).pathname } catch { return i.image } }
