import { FALLBACK_IMG } from '../utils/format'
// <img> that swaps to a placeholder if the remote photo fails to load
export default function SafeImg({ src, alt, className }) {
  return <img className={className} src={src} alt={alt} loading="lazy" referrerPolicy="no-referrer"
    onError={e => { e.currentTarget.onerror = null; e.currentTarget.src = FALLBACK_IMG }} />
}
