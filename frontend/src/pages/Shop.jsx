import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { Totals } from '../components/Product'
import { errMsg, inr, list } from '../utils/format'

export function Wishlist() {
  const { notify } = useAuth(); const [items, setItems] = useState([]); const [prods, setProds] = useState({}); const [sel, setSel] = useState({})
  const load = async () => {
    const w = (await api.get('/wishlist/')).data; setItems(w)
    const ps = {}; await Promise.all(w.map(async i => { ps[i.product_id] = (await api.get(`/products/${i.product_id}/`)).data }))
    setProds(ps)
  }
  useEffect(() => { load() }, [])
  const remove = async id => { await api.delete('/wishlist/remove/', { data: { product_id: id } }); load() }
  const move = async i => {
    const vs = prods[i.product_id]?.variants.filter(v => v.stock) || []; const vid = sel[i.product_id] || vs[0]?.id
    if (!vid) return notify('Out of stock')
    try { await api.post('/wishlist/move-to-cart/', { product_id: i.product_id, variant_id: +vid }); notify('Moved to cart'); load() } catch (e) { notify(errMsg(e)) }
  }
  return (<><h2>Wishlist</h2>{items.length === 0 && <p>Empty.</p>}
    {items.map(i => <div className="card row" key={i.id}><Link to={`/product/${i.product_id}`}>{i.name}</Link>
      <select onChange={e => setSel({ ...sel, [i.product_id]: e.target.value })}>{(prods[i.product_id]?.variants || []).filter(v => v.stock).map(v => <option key={v.id} value={v.id}>{[v.size, v.color].filter(Boolean).join(' / ') || 'Standard'}</option>)}</select>
      <button onClick={() => move(i)}>Move to cart</button><button className="bad" onClick={() => remove(i.product_id)}>Remove</button></div>)}</>)
}

export function Cart() {
  const { notify } = useAuth(); const [c, setC] = useState(null)
  const load = () => api.get('/cart/').then(r => setC(r.data))
  useEffect(() => { load() }, [])
  const act = fn => async () => { try { await fn(); load() } catch (e) { notify(errMsg(e)) } }
  if (!c) return <div className="card">Loading…</div>
  const row = (i, saved) => (
    <tr key={i.item_id}><td>{i.product}<br /><small>{[i.size, i.color].filter(Boolean).join(' / ')}</small></td><td>{inr(i.unit_price)}</td>
      <td>{!saved && <><button className="alt" onClick={act(() => api.patch('/cart/update/', { item_id: i.item_id, quantity: i.quantity - 1 }))}>−</button> {i.quantity} <button className="alt" onClick={act(() => api.patch('/cart/update/', { item_id: i.item_id, quantity: i.quantity + 1 }))}>+</button></>}{!i.in_stock && <span className="tag red"> low stock</span>}</td>
      <td><a onClick={act(() => api.patch('/cart/update/', { item_id: i.item_id, saved_for_later: !saved }))}>{saved ? 'Move to cart' : 'Save for later'}</a> · <a onClick={act(() => api.delete('/cart/remove/', { data: { item_id: i.item_id } }))}>Remove</a></td></tr>)
  return (<><h2>Cart</h2>
    <div className="card"><table><tbody>{c.items.map(i => row(i, false))}{!c.items.length && <tr><td>Cart is empty</td></tr>}</tbody></table></div>
    {c.saved_for_later.length > 0 && <><h3>Saved for later</h3><div className="card"><table><tbody>{c.saved_for_later.map(i => row(i, true))}</tbody></table></div></>}
    {c.items.length > 0 && <div className="card"><Totals t={c.totals} /><br /><Link to="/checkout"><button>Checkout →</button></Link></div>}</>)
}

export function Checkout() {
  const { notify } = useAuth(); const nav = useNavigate()
  const [c, setC] = useState(null); const [addrs, setAddrs] = useState([]); const [addr, setAddr] = useState(null)
  const [bill, setBill] = useState(null); const [coupon, setCoupon] = useState(''); const [applied, setApplied] = useState(null); const [cmsg, setCmsg] = useState('')
  const [step, setStep] = useState(1); const [order, setOrder] = useState(null); const [pay, setPay] = useState(null)
  useEffect(() => { Promise.all([api.get('/cart/'), api.get('/addresses/')]).then(([a, b]) => { setC(a.data); const l = list(b.data); setAddrs(l); const d = l.find(x => x.is_default) || l[0]; setAddr(d?.id); setBill(d?.id) }) }, [])
  const applyCoupon = async () => { try { const { data } = await api.post('/coupons/validate/', { code: coupon }); setApplied(data); setCmsg('') } catch (e) { setApplied(null); setCmsg(errMsg(e)) } }
  if (!c) return <div className="card">Loading…</div>
  if (!c.items.length && !order) return <div className="card">Cart is empty.</div>
  let t = c.totals
  if (applied) { const base = +t.subtotal - +applied.discount, tax = base * 0.18, ship = base >= 999 ? 0 : 50; t = { ...t, coupon_discount: applied.discount, tax: tax.toFixed(2), shipping: ship.toFixed(2), total: (base + tax + ship).toFixed(2) } }
  const place = async () => { try { const o = (await api.post('/orders/', { shipping_address_id: addr, billing_address_id: bill, coupon_code: applied ? applied.code : '' })).data; setOrder(o); setPay((await api.post('/payment/create/', { order_id: o.id })).data); setStep(3) } catch (e) { notify(errMsg(e)) } }
  const verify = async outcome => { try { const o = (await api.post('/payment/verify/', { payment_id: pay.payment_id, outcome })).data; setOrder(o); setStep(4) } catch (e) { notify(errMsg(e)) } }
  const labels = ['Cart', 'Address', 'Payment', 'Confirmation']
  return (<>
    <div className="steps">{labels.map((s, i) => <span key={s} className={i <= step ? 'on' : ''}>{s}</span>)}</div>
    {step < 3 && <>
      {step === 1 && <div className="card"><h3>Shipping address</h3>
        {addrs.map(a => <label className="row" key={a.id}><input type="radio" name="ship" checked={addr === a.id} onChange={() => setAddr(a.id)} /> {a.full_name}, {a.line1}, {a.city} {a.postal_code}</label>)}
        {!addrs.length && <Link to="/account">Add an address first</Link>}
        <h3>Billing address</h3>
        {addrs.map(a => <label className="row" key={a.id}><input type="radio" name="bill" checked={bill === a.id} onChange={() => setBill(a.id)} /> {a.full_name}, {a.line1}, {a.city}</label>)}
        <h3>Shipping method</h3><p>Standard delivery (free above ₹999, otherwise ₹50)</p>
        <h3>Coupon</h3><div className="row"><input placeholder="WELCOME10" value={coupon} onChange={e => setCoupon(e.target.value)} /><button className="alt" onClick={applyCoupon}>Apply</button>
          {applied && <span className="tag">{applied.code} applied</span>}{cmsg && <span className="tag red">{cmsg}</span>}</div></div>}
      <div className="card"><h3>Order summary</h3><Totals t={t} /><p className="mut">Totals are recalculated by the server when you place the order.</p>
        <button disabled={!addr} onClick={place}>Place order →</button></div></>}
    {step === 3 && pay && <div className="card"><h3>Sandbox payment</h3><p>Order {order.number} · Amount {inr(pay.amount)}</p><p className="mut">Test gateway — no card details are collected.</p>
      <button onClick={() => verify('success')}>Simulate success</button> <button className="bad" onClick={() => verify('failure')}>Simulate failure</button></div>}
    {step === 4 && <div className="card"><h3>{order.payment_status === 'SUCCESS' ? '🎉 Order confirmed' : 'Payment failed — order cancelled'}</h3><p>{order.number} · {inr(order.total)}</p><button onClick={() => nav('/orders')}>View my orders</button></div>}
  </>)
}
