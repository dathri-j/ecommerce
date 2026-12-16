import { Link } from 'react-router-dom'
import Logo from './Logo'
export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="foot-grid">
        <div><Logo to={null} /><p className="foot-tag">Everything You Love, All in One Place.</p></div>
        <div><b>Shop</b><Link to="/">All products</Link><Link to="/?category=clothing">Clothing</Link><Link to="/?category=footwear">Footwear</Link><Link to="/?category=electronics">Electronics</Link></div>
        <div><b>Account</b><Link to="/orders">My orders</Link><Link to="/wishlist">Wishlist</Link><Link to="/account">Profile</Link></div>
      </div>
      <div className="foot-base">© {new Date().getFullYear()} VELORA. All rights reserved.</div>
    </footer>
  )
}
