import { Link } from 'react-router-dom'
// VELORA wordmark: wide-tracked serif capitals with a fine gold rule
export default function Logo({ to = '/', small = false }) {
  const inner = <><span className="logo-word">VELORA</span><span className="logo-rule" aria-hidden="true" /></>
  return to
    ? <Link className={'logo' + (small ? ' small' : '')} to={to} aria-label="VELORA home">{inner}</Link>
    : <span className={'logo' + (small ? ' small' : '')}>{inner}</span>
}
