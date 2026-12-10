import { useEffect, useRef, useState } from 'react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { errMsg, inr } from '../utils/format'

export function Orders() {
  const { notify } = useAuth(); const [os, setOs] = useState([]); const [ret, setRet] = useState(null); const [reason, setReason] = useState(''); const file = useRef()
  const load = () => api.get('/orders/').then(r => setOs(r.data))
  useEffect(() => { load() }, [])
  const cancel = async id => { if (!confirm('Cancel this order?')) return; try { await api.post(`/orders/${id}/cancel/`); load() } catch (e) { notify(errMsg(e)) } }
  const submitReturn = async () => {
    const f = new FormData(); f.append('reason', reason); if (file.current?.files[0]) f.append('evidence', file.current.files[0])
    try { await api.post(`/orders/${ret}/return/`, f); notify('Return requested'); setRet(null); setReason(''); load() } catch (e) { notify(errMsg(e)) }
  }
  return (<><h2>My orders</h2>{!os.length && <p>No orders yet.</p>}
    {os.map(o => <div className="card" key={o.id}>
      <div className="row"><b>{o.number}</b><span className="tag">{o.status}</span><span className="tag">{o.payment_status}</span><span>{new Date(o.created_at).toLocaleDateString()}</span><b>{inr(o.total)}</b></div>
      <table><tbody>{o.items.map(i => <tr key={i.sku}><td>{i.product}</td><td>×{i.quantity}</td><td>{inr(i.line_total)}</td></tr>)}</tbody></table>
      <p className="mut">Deliver to: {o.shipping_address}<br />Subtotal {inr(o.subtotal)} · Discount {inr(o.discount)} · Tax {inr(o.tax)} · Shipping {inr(o.shipping)}</p>
      <ul className="tl">{o.timeline.map((e, i) => <li key={i}>✔ <b>{e.status.replace(/_/g, ' ')}</b> — {new Date(e.at).toLocaleString()} {e.note}</li>)}</ul>
      {['PLACED', 'CONFIRMED', 'PACKED'].includes(o.status) && <button className="bad" onClick={() => cancel(o.id)}>Cancel order</button>}
      {o.status === 'DELIVERED' && <button className="alt" onClick={() => setRet(o.id)}>Return / refund</button>}
      {ret === o.id && <div className="row"><input placeholder="Reason" value={reason} onChange={e => setReason(e.target.value)} /><input type="file" accept="image/*" ref={file} /><button onClick={submitReturn}>Submit return</button></div>}
    </div>)}</>)
}

export function Account() {
  const { me, reload, notify } = useAuth(); const [p, setP] = useState({ first_name: me.first_name, last_name: me.last_name, phone: me.phone || '' })
  const [pw, setPw] = useState({ old_password: '', new_password: '' }); const [addrs, setAddrs] = useState([])
  const blank = { full_name: '', phone: '', line1: '', city: '', state: '', postal_code: '', is_default: false }; const [a, setA] = useState(blank)
  const load = () => api.get('/addresses/').then(r => setAddrs((r.data.results || r.data)))
  useEffect(() => { load() }, [])
  const run = (fn, ok) => async () => { try { await fn(); ok && notify(ok); load() } catch (e) { notify(errMsg(e)) } }
  return (<>
    <div className="card"><h2>Profile</h2><div className="row">
      {['first_name', 'last_name', 'phone'].map(k => <input key={k} placeholder={k.replace('_', ' ')} value={p[k]} onChange={e => setP({ ...p, [k]: e.target.value })} />)}
      <button onClick={run(async () => { await api.patch('/auth/me/', p); reload() }, 'Saved')}>Save</button></div>
      <p>Email: {me.email} {me.email_verified ? '✅' : '(unverified)'}</p>
      <h3>Change password</h3><div className="row"><input type="password" placeholder="Old" value={pw.old_password} onChange={e => setPw({ ...pw, old_password: e.target.value })} />
        <input type="password" placeholder="New" value={pw.new_password} onChange={e => setPw({ ...pw, new_password: e.target.value })} />
        <button onClick={run(() => api.post('/auth/change-password/', pw), 'Password changed')}>Change</button></div></div>
    <div className="card"><h3>Addresses</h3>
      {addrs.map(x => <p key={x.id}>{x.full_name}, {x.line1}, {x.city} {x.postal_code} {x.is_default && <span className="tag">Default</span>} <a onClick={run(() => api.delete(`/addresses/${x.id}/`))}>delete</a></p>)}
      <div className="row">{['full_name', 'phone', 'line1', 'city', 'state', 'postal_code'].map(k => <input key={k} placeholder={k.replace('_', ' ')} value={a[k]} onChange={e => setA({ ...a, [k]: e.target.value })} />)}
        <label><input type="checkbox" checked={a.is_default} onChange={e => setA({ ...a, is_default: e.target.checked })} /> default</label>
        <button onClick={run(async () => { await api.post('/addresses/', a); setA(blank) })}>Add</button></div></div></>)
}
