import { useEffect, useState } from 'react'
import { HashRouter, Link, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import useNotifications from './hooks/useNotifications'
import Catalog from './pages/Catalog'
import ProductPage from './pages/ProductPage'
import { Forgot, Login, Register, Reset, Verify } from './pages/Auth'
import { Cart, Checkout, Wishlist } from './pages/Shop'
import { Account, Orders } from './pages/Orders'
import Admin from './pages/Admin'
import Logo from './components/Logo'
import Footer from './components/Footer'

const Private = ({ children }) => { const { me, ready } = useAuth(); return !ready ? null : me ? children : <Navigate to="/login" replace /> }

function Shell() {
  const { me, ready, logout, toast, notify } = useAuth(); const nav = useNavigate(); const [q, setQ] = useState('')
  const notes = useNotifications(!!me, m => notify('🔔 ' + m)); const [open, setOpen] = useState(false)
  useEffect(() => { document.title = 'VELORA – Everything You Love, All in One Place.' }, [])
  if (!ready) return null
  return (<>
    <header><Logo />
      <input placeholder="Search products…" value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === 'Enter' && nav('/?search=' + encodeURIComponent(q))} aria-label="Search" />
      <nav><Link to="/">Shop</Link>
        {me ? <><Link to="/wishlist">♡</Link><Link to="/cart">Cart</Link><Link to="/orders">Orders</Link>{me.is_staff && <Link to="/admin">Admin</Link>}
          <a onClick={() => setOpen(!open)}>🔔{notes.filter(n => !n.is_read).length || ''}</a><Link to="/account">{me.username}</Link><a onClick={async () => { await logout(); nav('/login') }}>Logout</a></> : <Link to="/login">Login</Link>}</nav></header>
    {open && <div className="card" style={{ maxWidth: 420, margin: '8px auto' }}><b>Notifications</b>{notes.slice(0, 8).map(n => <div key={n.id}>• {n.message}</div>)}{!notes.length && <div>None yet.</div>}</div>}
    <main><Routes>
      <Route path="/" element={<Catalog />} /><Route path="/product/:id" element={<ProductPage />} />
      <Route path="/login" element={<Login />} /><Route path="/register" element={<Register />} /><Route path="/forgot" element={<Forgot />} />
      <Route path="/reset/:uid/:token" element={<Reset />} /><Route path="/verify/:uid/:token" element={<Verify />} />
      <Route path="/wishlist" element={<Private><Wishlist /></Private>} /><Route path="/cart" element={<Private><Cart /></Private>} />
      <Route path="/checkout" element={<Private><Checkout /></Private>} /><Route path="/orders" element={<Private><Orders /></Private>} />
      <Route path="/account" element={<Private><Account /></Private>} />
      <Route path="/admin" element={<Private><Admin /></Private>} /><Route path="/admin/:tab" element={<Private><Admin /></Private>} />
      <Route path="*" element={<div className="card">Page not found.</div>} /></Routes></main>
    <Footer />
    {toast && <div id="toast" style={{ display: 'block' }}>{toast}</div>}
  </>)
}
export default function App() { return <HashRouter><AuthProvider><Shell /></AuthProvider></HashRouter> }
