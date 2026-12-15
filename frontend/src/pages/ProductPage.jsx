import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { errMsg, imgSrc, inr } from '../utils/format'
import SafeImg from '../components/SafeImg'

export default function ProductPage() {
  const { id } = useParams(); const nav = useNavigate(); const { me, notify } = useAuth()
  const [p, setP] = useState(null); const [rv, setRv] = useState({ stats: { average: 0, count: 0, distribution: {} }, results: [] })
  const [vid, setVid] = useState(''); const [qty, setQty] = useState(1)
  const load = () => Promise.all([api.get(`/products/${id}/`), api.get(`/products/${id}/reviews/`)]).then(([a, b]) => { setP(a.data); setRv(b.data); setVid(v => v || a.data.variants.find(x => x.stock)?.id || '') })
  useEffect(() => { load() }, [id])
  const guard = fn => async () => { if (!me) return nav('/login'); try { await fn() } catch (e) { notify(errMsg(e)) } }
  const add = guard(async () => { await api.post('/cart/add/', { variant_id: +vid, quantity: +qty }); notify('Added to cart') })
  const wish = guard(async () => { await api.post('/wishlist/add/', { product_id: +id }); notify('Saved to wishlist') })
  const vote = (rid, helpful) => guard(async () => { await api.post(`/reviews/${rid}/vote/`, { helpful }); load() })()
  if (!p) return <div className="card">Loading…</div>
  const r = rv.stats
  return (<>
    <div className="card">{p.images?.length ? <div className="gallery">{p.images.map(i => <SafeImg key={i.id} className="pimg big" src={imgSrc(i)} alt={p.name} />)}</div> : <div className="ph" style={{ height: 160 }}>🛒</div>}<h2>{p.name}</h2><p>{p.description}</p>
      <div className="row">
        <select value={vid} onChange={e => setVid(e.target.value)}>{p.variants.filter(v => v.is_active).map(v => <option key={v.id} value={v.id} disabled={!v.stock}>{[v.size, v.color].filter(Boolean).join(' / ') || 'Standard'} — {inr(v.final_price)} {v.stock ? (v.stock <= 5 ? `(only ${v.stock} left)` : '') : '(sold out)'}</option>)}</select>
        <input type="number" min="1" value={qty} onChange={e => setQty(e.target.value)} style={{ width: 70 }} />
        <button onClick={add}>Add to cart</button><button className="alt" onClick={wish}>♡ Wishlist</button>
      </div>
      {+p.discount_percent > 0 && <span className="tag">{+p.discount_percent}% off</span>}
    </div>
    <div className="card"><h3>Reviews — ★ {r.average} ({r.count})</h3>
      {[5, 4, 3, 2, 1].map(i => <div className="row" key={i}>{i}★ <div className="bar" style={{ width: r.count ? (r.distribution[i] / r.count) * 200 : 0 }} /> {r.distribution[i]}</div>)}
      {rv.results.map(x => <div key={x.id}><hr /><b>{'★'.repeat(x.rating)} {x.title}</b> <span className="tag">Verified purchase</span><p>{x.description}</p>
        <small>by {x.user} · <a onClick={() => vote(x.id, true)}>👍 {x.helpful_votes}</a> <a onClick={() => vote(x.id, false)}>👎 {x.not_helpful_votes}</a></small></div>)}
    </div>
  </>)
}
