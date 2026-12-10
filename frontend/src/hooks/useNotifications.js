import { useEffect, useRef, useState } from 'react'
import api from '../services/api'
// Near-real-time order notifications: polls every 15s while logged in and the tab is visible.
export default function useNotifications(enabled, onNew) {
  const [items, setItems] = useState([])
  const seen = useRef(null)
  useEffect(() => {
    if (!enabled) { setItems([]); seen.current = null; return }
    let stop = false
    const tick = async () => {
      if (document.hidden) return
      try {
        const { data } = await api.get('/notifications/'); if (stop) return
        setItems(data)
        if (seen.current !== null) data.filter(n => n.id > seen.current).forEach(n => onNew?.(n.message))
        seen.current = data.length ? Math.max(...data.map(n => n.id)) : 0
      } catch {}
    }
    tick(); const id = setInterval(tick, 15000)
    return () => { stop = true; clearInterval(id) }
  }, [enabled])
  return items
}
