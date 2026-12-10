export const inr = n => '₹' + Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })
export const list = d => (d && d.results) || d || []
export const errMsg = e => {
  const d = e?.response?.data
  if (!d) return e?.message || 'Request failed'
  return d.detail || Object.values(d).flat().join(' ') || 'Request failed'
}
