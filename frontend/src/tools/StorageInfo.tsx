import { Info } from 'lucide-react'
import { hosted } from '../api'

export function StorageInfo() {
  if (!hosted) return null
  return <details className="storage-info" onBlur={event => {
    if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false
  }} onKeyDown={event => { if (event.key === 'Escape') event.currentTarget.open = false }}>
    <summary aria-label="Temporary storage information"><Info size={19} aria-hidden="true" /></summary>
    <p>Your lessons are stored temporarily for up to one hour and may be lost if the service restarts. Export them to keep a copy.</p>
  </details>
}
