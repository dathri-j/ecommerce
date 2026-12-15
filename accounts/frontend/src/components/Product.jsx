import { Link } from 'react-router-dom'
import { imgUrl, inr } from '../utils/format'
import SafeImg from './SafeImg'
export default function ProductCard({ p }) {
  return (
    <div className="card">
      <Link to={`/product/${p.id}`}>{imgUrl(p) ? <SafeImg className="pimg" src={imgUrl(p)} alt={p.name} /> : <div className="ph">🛒</div>}</Link>
      <Link to={`/product/${p.id}`}><b>{p.name}</b></Link>
      <div className="mut">{p.brand_name} · {p.category_name}</div>
      <div className="price">{p.min_price && <>from <b>{inr(p.min_price)}</b></>} {+p.discount_percent > 0 && <span className="tag">{+p.discount_percent}% off</span>}</div>
      <div>{p.rating.count ? `★ ${p.rating.average} (${p.rating.count})` : 'No reviews'} {!p.in_stock && <span className="tag red">Out of stock</span>}</div>
    </div>
  )
}
export function Totals({ t }) {
  return (
    <table><tbody>
      <tr><td>MRP</td><td>{inr(t.mrp)}</td></tr>
      <tr><td>Discount</td><td>− {inr(t.product_discount)}</td></tr>
      <tr><td>Subtotal</td><td>{inr(t.subtotal)}</td></tr>
      {+t.coupon_discount > 0 && <tr><td>Coupon</td><td>− {inr(t.coupon_discount)}</td></tr>}
      <tr><td>Tax (18%)</td><td>{inr(t.tax)}</td></tr>
      <tr><td>Shipping</td><td>{+t.shipping ? inr(t.shipping) : 'FREE'}</td></tr>
      <tr><th>Total</th><th>{inr(t.total)}</th></tr>
    </tbody></table>
  )
}
