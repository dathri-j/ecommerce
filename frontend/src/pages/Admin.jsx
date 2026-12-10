import { useEffect, useState } from 'react'
import { NavLink, useParams } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { errMsg, inr, list } from '../utils/format'

const TABS = ['dashboard', 'orders', 'inventory', 'returns', 'customers', 'coupons', 'reviews', 'analytics']
const NEXT = { CONFIRMED: 'PACKED', PACKED: 'SHIPPED', SHIPPED: 'OUT_FOR_DELIVERY', OUT_FOR_DELIVERY: 'DELIVERED' }
const RNEXT = { REQUESTED: ['APPROVED', 'REJECTED'], APPROVED: ['RECEIVED'], RECEIVED: ['REFUND_APPROVED'], REFUND_APPROVED: ['REFUNDED'] }

function useLoad(url) { const [d, setD] = useState(null); const [err, setErr] = useState(''); const load = () => api.get(url).then(r => { setD(r.data); setErr('') }).catch(e => setErr(errMsg(e))); useEffect(() => { setD(null); load() }, [url]); return [d, load, err] }

export default function Admin() {
  const { me } = useAuth(); const { tab = 'dashboard' } = useParams()
  if (!me.is_staff) return <div className="card">Not authorised.</div>
  return (<><div className="row">{TABS.map(t => <NavLink key={t} to={`/admin/${t}`} style={({ isActive }) => ({ fontWeight: isActive ? 700 : 400 })}>{t}</NavLink>)}<a href="/admin/" target="_blank" rel="noreferrer">Django admin ↗</a></div>
    {{ dashboard: <Dashboard />, orders: <AOrders />, inventory: <Inventory />, returns: <Returns />, customers: <Customers />, coupons: <Coupons />, reviews: <Reviews />, analytics: <Analytics /> }[tab]}</>)
}
const Gate = ({ d, err, children }) => err ? <div className="card">⚠ {err}</div> : !d ? <div className="card">Loading…</div> : children

function Dashboard() {
  const [d, , err] = useLoad('/admin/analytics/dashboard/')
  return <Gate d={d} err={err}><div className="kpi">{d && Object.entries(d).map(([k, v]) => <div key={k}>{k.replace(/_/g, ' ')}<b>{/revenue/.test(k) ? inr(v) : v}</b></div>)}</div></Gate>
}
function AOrders() {
  const { notify } = useAuth(); const [d, load, err] = useLoad('/admin/orders/')
  const set = async (id, status) => { try { await api.post(`/admin/orders/${id}/status/`, { status }); load() } catch (e) { notify(errMsg(e)) } }
  return <Gate d={d} err={err}><table><thead><tr><th>Order</th><th>Customer</th><th>Status</th><th>Total</th><th /></tr></thead><tbody>
    {d?.map(o => <tr key={o.id}><td>{o.number}</td><td>{o.customer}</td><td>{o.status}</td><td>{inr(o.total)}</td><td>{NEXT[o.status] && <button onClick={() => set(o.id, NEXT[o.status])}>→ {NEXT[o.status]}</button>}</td></tr>)}</tbody></table></Gate>
}
function Inventory() {
  const { notify } = useAuth(); const [d, load, err] = useLoad('/admin/inventory/')
  const add = async id => { const n = prompt('Units to add?'); if (!n) return; try { await api.patch(`/admin/inventory/${id}/`, { add_stock: +n }); load() } catch (e) { notify(errMsg(e)) } }
  return <Gate d={d} err={err}><table><thead><tr><th>SKU</th><th>Product</th><th>Open</th><th>Avail</th><th>Reserved</th><th>Sold</th><th>Returned</th><th>Low@</th><th /></tr></thead><tbody>
    {d?.map(i => <tr key={i.id}><td>{i.sku}</td><td>{i.product}</td><td>{i.opening}</td><td>{i.available} {i.low && <span className="tag red">LOW</span>}</td><td>{i.reserved}</td><td>{i.sold}</td><td>{i.returned}</td><td>{i.threshold}</td><td><button className="alt" onClick={() => add(i.id)}>+ stock</button></td></tr>)}</tbody></table></Gate>
}
function Returns() {
  const { notify } = useAuth(); const [d, load, err] = useLoad('/admin/returns/')
  const set = async (id, status) => { try { await api.post(`/admin/returns/${id}/`, { status }); load() } catch (e) { notify(errMsg(e)) } }
  return <Gate d={d} err={err}><table><tbody>{d?.map(r => <tr key={r.id}><td>{r.order}</td><td>{r.reason}</td><td>{r.status}</td><td>{r.evidence && <a href={r.evidence} target="_blank" rel="noreferrer">photo</a>}</td>
    <td>{(RNEXT[r.status] || []).map(s => <button key={s} className="alt" onClick={() => set(r.id, s)}>{s}</button>)}</td></tr>)}</tbody></table></Gate>
}
function Customers() {
  const [q, setQ] = useState(''); const [d, load, err] = useLoad('/admin/customers/' + (q ? `?q=${encodeURIComponent(q)}` : ''))
  const block = async (id, blocked) => { await api.post(`/admin/customers/${id}/block/`, { blocked }); load() }
  return <><div className="row"><input placeholder="Search customers" value={q} onChange={e => setQ(e.target.value)} /></div><Gate d={d} err={err}><table><thead><tr><th>User</th><th>Email</th><th>Orders</th><th>Spent</th><th /></tr></thead><tbody>
    {d?.map(c => <tr key={c.id}><td>{c.username}</td><td>{c.email}</td><td>{c.orders}</td><td>{inr(c.spent)}</td><td><button className={c.is_blocked ? '' : 'bad'} onClick={() => block(c.id, !c.is_blocked)}>{c.is_blocked ? 'Unblock' : 'Block'}</button></td></tr>)}</tbody></table></Gate></>
}
function Coupons() {
  const { notify } = useAuth(); const [d, load, err] = useLoad('/admin/coupons/')
  const blank = { code: '', discount_type: 'PERCENT', value: '', min_order_value: 0, max_discount: '' }; const [f, setF] = useState(blank)
  const create = async () => { try { await api.post('/admin/coupons/', { ...f, max_discount: f.max_discount || null }); setF(blank); load() } catch (e) { notify(errMsg(e)) } }
  return <><div className="row"><input placeholder="CODE" value={f.code} onChange={e => setF({ ...f, code: e.target.value })} />
    <select value={f.discount_type} onChange={e => setF({ ...f, discount_type: e.target.value })}><option value="PERCENT">Percent</option><option value="FIXED">Fixed</option></select>
    <input type="number" placeholder="Value" value={f.value} onChange={e => setF({ ...f, value: e.target.value })} style={{ width: 90 }} />
    <input type="number" placeholder="Min order" value={f.min_order_value} onChange={e => setF({ ...f, min_order_value: e.target.value })} style={{ width: 100 }} />
    <input type="number" placeholder="Max discount" value={f.max_discount} onChange={e => setF({ ...f, max_discount: e.target.value })} style={{ width: 110 }} /><button onClick={create}>Create coupon</button></div>
    <Gate d={d} err={err}><table><thead><tr><th>Code</th><th>Type</th><th>Value</th><th>Min</th><th>Active</th></tr></thead><tbody>{list(d).map(c => <tr key={c.id}><td>{c.code}</td><td>{c.discount_type}</td><td>{c.value}</td><td>{c.min_order_value}</td><td>{String(c.is_active)}</td></tr>)}</tbody></table></Gate></>
}
function Reviews() {
  const [d, load, err] = useLoad('/admin/reviews/')
  const mod = async (id, approve) => { await api.post(`/admin/reviews/${id}/`, { approve }); load() }
  return <Gate d={d} err={err}>{d?.length === 0 && <p>No reviews awaiting moderation.</p>}{d?.map(r => <div className="card" key={r.id}><b>{'★'.repeat(r.rating)} {r.title}</b> by {r.user}<p>{r.description}</p><button onClick={() => mod(r.id, true)}>Approve</button> <button className="bad" onClick={() => mod(r.id, false)}>Reject</button></div>)}</Gate>
}
function Analytics() {
  const [period, setPeriod] = useState('daily'); const [s, , e1] = useLoad(`/admin/analytics/sales/?period=${period}`); const [p] = useLoad('/admin/analytics/products/'); const [c] = useLoad('/admin/analytics/customers/')
  const max = Math.max(1, ...(s || []).map(x => +x.revenue))
  return <Gate d={s} err={e1}>
    <div className="card"><div className="row"><h3>Sales</h3><select value={period} onChange={e => setPeriod(e.target.value)}>{['daily', 'weekly', 'monthly', 'yearly'].map(x => <option key={x}>{x}</option>)}</select></div>
      {s?.map(x => <div className="row" key={x.period}>{x.period.slice(0, 10)} <div className="bar" style={{ width: (+x.revenue / max) * 300 }} /> {inr(x.revenue)} ({x.orders})</div>)}{!s?.length && 'No sales yet'}</div>
    {p && <div className="card"><h3>Products</h3><b>Best selling</b> {p.best_selling.map(x => <div key={x.product_name}>{x.product_name} — {x.units}</div>)}<b>Most viewed</b> {p.most_viewed.map(x => <div key={x.name}>{x.name} — {x.view_count}</div>)}<b>Highest rated</b> {p.highest_rated.map(x => <div key={x.name}>{x.name} — {(+x.avg).toFixed(1)}★</div>)}</div>}
    {c && <div className="card"><h3>Customers</h3>New (30d): {c.new_customers_30d} · Returning: {c.returning_customers}<br />{c.top_customers.map(x => <div key={x.username}>{x.username} — {inr(x.spent)} ({x.n} orders)</div>)}</div>}</Gate>
}
