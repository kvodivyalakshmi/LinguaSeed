import { useState } from 'react'
import { Download, Upload } from 'lucide-react'
import { Language, request, send } from '../api'

const labels = ['Native text', 'English meaning', 'Writing script', 'Entry type', 'Notes (optional)']
type Row = { number: number; values: string[]; status: 'new' | 'duplicate' | 'invalid'; reason: string }
type Preview = { headers: string[]; columns: number[]; rows: Row[]; review: string | null }
type Result = { imported: number; duplicates: number; invalid: number }

export function Dataset({ language }: { language: Language }) {
  const [file, setFile] = useState<File>()
  const [plan, setPlan] = useState<Preview>()
  const [columns, setColumns] = useState<number[]>([])
  const [confirmed, setConfirmed] = useState(false)
  const [result, setResult] = useState<Result>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const path = '/languages/' + language.id + '/datasets'
  const count = plan?.rows.filter(row => row.status === 'new').length ?? 0
  const valid = columns.length === 5 && columns.slice(0, 4).every(value => value >= 0) &&
    new Set(columns.filter(value => value >= 0)).size === columns.filter(value => value >= 0).length

  async function download(format: string) {
    setError('')
    try {
      const response = await send(path + '/template/' + format)
      const link = document.createElement('a')
      link.href = URL.createObjectURL(await response.blob())
      link.download = 'fictional-meadow.' + format
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 30000)
    } catch (failure) {
      setError((failure as Error).message)
    }
  }

  async function process(upload: File, mapping?: number[], save = false) {
    if (busy) return
    setError('')
    setConfirmed(false)
    setResult(undefined)
    if (!mapping) {
      setPlan(undefined)
      setFile(undefined)
    }
    const format = upload.name.split('.').pop()?.toLowerCase()
    if (!['csv', 'xlsx'].includes(format ?? '') || upload.size > 256 * 1024) {
      setError('Choose a CSV or XLSX file up to 256 KiB.')
      return
    }
    setBusy(true)
    const params = new URLSearchParams({ format: format! })
    if (mapping) params.set('mapping', mapping.join(','))
    const options = { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: upload }
    try {
      if (save && plan?.review) {
        params.set('digest', plan.review)
        params.set('confirmed', 'true')
        setResult(await request<Result>(path + '/import?' + params, options))
        setPlan(undefined)
        setFile(undefined)
      } else {
        const preview = await request<Preview>(path + '/preview?' + params, options)
        setPlan(preview)
        setFile(upload)
        setColumns(preview.columns)
      }
    } catch (failure) {
      setError((failure as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return <div className="panel registration grid gap-5">
    <div className="flex flex-wrap justify-between items-center gap-3">
      <div><h2>Fictional Meadow templates</h2><p>Use the sample columns or map your own.</p></div>
      <div className="flex gap-2">{['CSV', 'XLSX'].map(format =>
        <button key={format} className="button secondary" onClick={() => download(format.toLowerCase())}>
          <Download size={17} /> {format}
        </button>)}</div>
    </div>
    <label className="pack-drop" onDragOver={event => event.preventDefault()} onDrop={event => {
      event.preventDefault()
      const upload = event.dataTransfer.files[0]
      if (upload) void process(upload)
    }}>
      <Upload size={27} /> Drop a dataset or choose a file
      <span className="field-note">UTF-8 CSV or one-sheet XLSX · 256 KiB · 150 rows · 20 columns</span>
      <input className="sr-only" type="file" accept=".csv,.xlsx" disabled={busy}
        onChange={event => {
          const upload = event.target.files?.[0]
          event.target.value = ''
          if (upload) void process(upload)
        }} />
    </label>
    {busy && <p role="status">Checking your dataset…</p>}
    {error && <p role="alert" className="error">{error}</p>}
    {result && <div className="success" role="status">
      <h3>Dataset imported</h3>
      <p>{result.imported} confirmed · {result.duplicates} duplicates skipped · {result.invalid} invalid rows skipped</p>
    </div>}
    {file && plan && <fieldset disabled={busy} className="grid gap-4">
      <legend>{file.name}</legend>
      <h2>Map columns</h2>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {labels.map((label, index) => <label key={label}>{label}
          <select value={columns[index]} onChange={event => {
            const value = Number(event.target.value)
            setColumns(previous => previous.map((column, i) => i === index ? value : column))
            setConfirmed(false)
            setPlan({ ...plan, rows: [], review: null })
          }}>
            <option value={-1}>{index === 4 ? 'Skip' : 'Select column'}</option>
            {plan.headers.map((header, i) => <option key={i} value={i}>{header}</option>)}
          </select>
        </label>)}
      </div>
      {!valid && <p>Choose a different column for each required field.</p>}
      <button className="button secondary justify-self-start" disabled={!valid} onClick={() => process(file, columns)}>
        Preview rows
      </button>
      {plan.review && <>
        <h2>Review lessons</h2>
        <p>{count} ready · {plan.rows.filter(r => r.status === 'duplicate').length} duplicates · {plan.rows.filter(r => r.status === 'invalid').length} invalid</p>
        <div className="dataset-scroll" role="region" aria-label="Dataset preview" tabIndex={0}>
          <table><thead><tr><th>Row</th>{labels.map(label => <th key={label}>{label}</th>)}<th>Status</th></tr></thead>
            <tbody>{plan.rows.map(row => <tr key={row.number}>
              <td>{row.number}</td>{row.values.map((value, i) => <td key={i}>{value}</td>)}
              <td><strong>{row.status}</strong> {row.reason}</td>
            </tr>)}</tbody>
          </table>
        </div>
        {count > 0 && <>
          <label><input type="checkbox" checked={confirmed} onChange={event => setConfirmed(event.target.checked)} />
            {' '}I reviewed these lessons and confirm the {count} new entries for personal use.</label>
          <button className="button primary justify-self-start" disabled={!confirmed}
            onClick={() => process(file, columns, true)}>Confirm import</button>
        </>}
      </>}
    </fieldset>}
  </div>
}
