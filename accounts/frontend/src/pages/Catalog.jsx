import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api from '../services/api'
import ProductCard from '../components/Product'
import { list } from '../utils/format'

export default function Catalog() {
  const [sp, setSp] = useSearchParams()
  const [cats, setCats] = useState([]); const [data, setData] = useState({ results: [], count: 0 })
  const [f, setF] = useState(Object.fromEntries(sp))
  useEffect(() => { api.get('/categories/').then(r => setCats(list(r.data))) }, [])
  useEffect(() => { setF(Object.fromEntries(sp)); api.get('/products/', { params: Object.fromEntries(sp) }).then(r => setData(r.data)) }, [sp])
  const set = (k, v) => setF(s => ({ ...s, [k]: v }))
  const apply = () => setSp(Object.fromEntries(Object.entries(f).filter(([k, v]) => v && k !== 'page')))
  const page = +(sp.get('page') || 1)
  const go = n => setSp({ ...Object.fromEntries(sp), page: n })
  const home = sp.toString() === ''
  return (<>
    {home && <section className="hero"><span className="eyebrow">Welcome to VELORA</span><h1>Everything You Love,<br />All in One Place.</h1><p>Clothing, footwear, electronics, home and sport, curated in one store.</p></section>}
    <div className="row">
      <select value={f.category || ''} onChange={e => set('category', e.target.value)}><option value="">All categories</option>{cats.map(c => <option key={c.id} value={c.slug}>{c.name}</option>)}</select>
      <input type="number" placeholder="Min ₹" style={{ width: 90 }} value={f.min_price || ''} onChange={e => set('min_price', e.target.value)} />
      <input type="number" placeholder="Max ₹" style={{ width: 90 }} value={f.max_price || ''} onChange={e => set('max_price', e.target.value)} />
      <input placeholder="Size" style={{ width: 70 }} value={f.size || ''} onChange={e => set('size', e.target.value)} />
      <input placeholder="Color" style={{ width: 90 }} value={f.color || ''} onChange={e => set('color', e.target.value)} />
      <select value={f.min_rating || ''} onChange={e => set('min_rating', e.target.value)}><option value="">Any rating</option>{[4, 3, 2].map(r => <option key={r} value={r}>{r}★ & up</option>)}</select>
      <label><input type="checkbox" checked={!!f.in_stock} onChange={e => set('in_stock', e.target.checked ? '1' : '')} /> In stock</label>
      <select value={f.sort || ''} onChange={e => set('sort', e.target.value)}>{[['', 'Sort'], ['price_asc', 'Price ↑'], ['price_desc', 'Price ↓'], ['newest', 'Newest'], ['popular', 'Popular']].map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
      <button onClick={apply}>Apply</button>
    </div>
    <p>{data.count} products</p>
    <div className="grid">{data.results.map(p => <ProductCard key={p.id} p={p} />)}</div>
    <div className="row">{data.previous && <button className="alt" onClick={() => go(page - 1)}>← Prev</button>}{data.next && <button className="alt" onClick={() => go(page + 1)}>Next →</button>}</div>
  </>)
}
