import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { errMsg } from '../utils/format'

const Box = ({ title, children }) => <div className="card" style={{ maxWidth: 380, margin: 'auto' }}><h2>{title}</h2>{children}</div>

export function Login() {
  const { login, notify } = useAuth(); const nav = useNavigate(); const [u, setU] = useState(''); const [p, setP] = useState('')
  const go = async () => { try { await login(u, p); nav('/') } catch (e) { notify('Login failed: ' + errMsg(e)) } }
  return <Box title="Login"><div className="row"><input placeholder="Username" value={u} onChange={e => setU(e.target.value)} /></div>
    <div className="row"><input type="password" placeholder="Password" value={p} onChange={e => setP(e.target.value)} onKeyDown={e => e.key === 'Enter' && go()} /></div>
    <button onClick={go}>Login</button> <Link to="/register">Create account</Link> · <Link to="/forgot">Forgot password?</Link></Box>
}
export function Register() {
  const { notify } = useAuth(); const nav = useNavigate(); const [f, setF] = useState({ username: '', email: '', password: '' })
  const go = async () => { try { await api.post('/auth/register/', f); notify('Registered! Check your email to verify, then log in.'); nav('/login') } catch (e) { notify(errMsg(e)) } }
  return <Box title="Register">{['username', 'email', 'password'].map(k => <div className="row" key={k}><input placeholder={k} type={k === 'password' ? 'password' : 'text'} value={f[k]} onChange={e => setF({ ...f, [k]: e.target.value })} /></div>)}<button onClick={go}>Sign up</button></Box>
}
export function Forgot() {
  const { notify } = useAuth(); const [e, setE] = useState('')
  return <Box title="Forgot password"><div className="row"><input placeholder="Email" value={e} onChange={x => setE(x.target.value)} /></div>
    <button onClick={async () => notify((await api.post('/auth/forgot-password/', { email: e })).data.detail)}>Send reset link</button></Box>
}
export function Reset() {
  const { uid, token } = useParams(); const { notify } = useAuth(); const nav = useNavigate(); const [p, setP] = useState('')
  const go = async () => { try { await api.post('/auth/reset-password/', { uid, token, password: p }); notify('Password updated'); nav('/login') } catch (e) { notify(errMsg(e)) } }
  return <Box title="New password"><div className="row"><input type="password" placeholder="New password" value={p} onChange={e => setP(e.target.value)} /></div><button onClick={go}>Reset</button></Box>
}
export function Verify() {
  const { uid, token } = useParams(); const [s, setS] = useState('Verifying…')
  useEffect(() => { api.post('/auth/verify-email/', { uid, token }).then(() => setS('✅ Email verified. You can log in.')).catch(e => setS('⚠ ' + errMsg(e))) }, [uid, token])
  return <div className="card">{s}</div>
}
