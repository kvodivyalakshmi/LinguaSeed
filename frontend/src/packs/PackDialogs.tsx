import { Download, Upload, X } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { hosted, request, send, type Language } from '../api'
import { Summary } from '../knowledge/Summary'
import type { Content, Kind } from '../knowledge/api'
import './packs.css'

type Counts = Record<Kind | 'alternative_forms', number>
type ExportPreview = { counts: Counts; latest_version: string | null }
type Preview = {
  manifest: {
    language: { name: string; native_name?: string; code?: string; scripts: string[] }
    version: string; licence: string; author?: string; attribution?: string; counts: Counts
  }
  counts: Record<'new' | 'duplicate' | 'conflict', number>
  target_id: string | null; can_create: boolean; compatible: Pick<Language, 'id' | 'name'>[]
  entries: { id: string; kind: Kind; content: Content; action: string; author?: string; reason: string | null }[]
  warnings: string[]; errors: string[]; review: string
}
type Result = { name: string; imported: number; confirmed: number; duplicates: number; conflicts: number; trusted: boolean }

const licences: Record<string, string> = {
  private: 'Private use only',
  permission: 'Share with permission only',
  'CC-BY-4.0': 'Creative Commons Attribution 4.0 (CC BY 4.0)',
}

function Dialog({ title, close, busy, children }: {
  title: string; close: () => void; busy: boolean; children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return <dialog className="panel registration pack-dialog" ref={ref} aria-labelledby="pack-title"
    onCancel={(event) => { event.preventDefault(); if (!busy) close() }}>
    <header><h2 id="pack-title">{title}</h2>
      <button type="button" aria-label="Close" disabled={busy} onClick={close}><X size={21} /></button>
    </header>
    {children}
  </dialog>
}

function Totals({ counts }: { counts: Counts }) {
  return <dl className="counts pack-totals">
    <div><dt>Vocabulary</dt><dd>{counts.vocabulary}</dd></div>
    <div><dt>Sentences</dt><dd>{counts.sentences}</dd></div>
    <div><dt>Grammar rules</dt><dd>{counts.grammar}</dd></div>
    <div><dt>Alternative forms</dt><dd>{counts.alternative_forms}</dd></div>
  </dl>
}

export function ExportPack({ language }: { language: Language }) {
  const [open, setOpen] = useState(false)
  const [preview, setPreview] = useState<ExportPreview>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [downloaded, setDownloaded] = useState(false)
  const path = '/languages/' + language.id + '/pack'

  async function start() {
    setOpen(true)
    setPreview(undefined)
    setBusy(true)
    setError('')
    setDownloaded(false)
    try { setPreview(await request<ExportPreview>(path)) }
    catch (error) { setError((error as Error).message) }
    finally { setBusy(false) }
  }

  async function download(form: HTMLFormElement) {
    setError('')
    setBusy(true)
    const data = new FormData(form)
    const version = String(data.get('version'))
    try {
      const response = await send(path, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          version, licence: data.get('licence'), author: String(data.get('author')).trim() || undefined,
          attribution: String(data.get('attribution')).trim() || undefined, include_sources: data.has('sources'),
        }),
      })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(await response.blob())
      link.download = 'linguaseed-' + version + '.zip'
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 30000)
      setDownloaded(true)
    } catch (error) { setError((error as Error).message) }
    finally { setBusy(false) }
  }

  return <>
    <button className="button secondary" onClick={start}><Download size={18} /> Export Language Pack</button>
    {open && <Dialog title="Export Language Pack" close={() => setOpen(false)} busy={busy}>
      <h3>{language.name}</h3>
      {busy && <p role="status">{preview ? 'Preparing the ZIP…' : 'Counting confirmed lessons…'}</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {downloaded && <p className="success" role="status">Your language pack is ready. Check your downloads.</p>}
      {preview && <>
        <Totals counts={preview.counts} />
        <p>Only current confirmed lessons are included. Chats, private notes and contributor references stay out of the ZIP.</p>
        {preview.counts.vocabulary + preview.counts.sentences + preview.counts.grammar === 0
          ? <p>Confirm at least one lesson to export a pack.</p>
          : <form onSubmit={(event) => { event.preventDefault(); void download(event.currentTarget) }}>
            <fieldset disabled={busy || downloaded}>
              <div className="pack-fields">
                <label>Pack version<input name="version" required maxLength={32} pattern="\d+\.\d+\.\d+"
                  defaultValue={preview.latest_version || '1.0.0'} /></label>
                <label>Author (optional)<input name="author" maxLength={120} /></label>
              </div>
              {preview.latest_version && <p>Last export {preview.latest_version}. Increase the version for any changes.</p>}
              <label>Attribution (optional)<input name="attribution" maxLength={120} /></label>
              <label>Sharing permissions<select name="licence" defaultValue="private">
                {Object.entries(licences).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
              </select></label>
              <label className="pack-check"><input type="checkbox" name="sources" /> Include local source names as credits</label>
              <p>Existing licence terms and imported credits travel with their lessons. Check your right to share them.</p>
              <button className="button primary" type="submit"><Download size={17} /> Download ZIP</button>
            </fieldset>
          </form>}
      </>}
    </Dialog>}
  </>
}

export function ImportPack({ refresh }: { refresh: () => void }) {
  const [open, setOpen] = useState(false)
  const [file, setFile] = useState<File>()
  const [preview, setPreview] = useState<Preview>()
  const [trust, setTrust] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<Result>()
  const [dragging, setDragging] = useState(false)
  function reset() {
    setPreview(undefined)
    setResult(undefined)
    setFile(undefined)
    setError('')
    setTrust(false)
    setDragging(false)
  }

  async function inspect(zip: File, target = '') {
    if (busy) return
    reset()
    if (!zip.name.toLowerCase().endsWith('.zip') || zip.size > (hosted ? 256 * 1024 : 4 * 1024 * 1024)) {
      setError(hosted ? 'Choose a ZIP file up to 256 KiB.' : 'Choose a ZIP file up to 4 MiB.')
      return
    }
    setFile(zip)
    setBusy(true)
    try {
      const query = target ? '?language_id=' + encodeURIComponent(target) : ''
      setPreview(await request<Preview>('/language-packs/preview' + query, {
        method: 'POST', body: zip, headers: { 'Content-Type': 'application/zip' },
      }))
    } catch (error) { setError((error as Error).message) }
    finally { setBusy(false) }
  }

  async function sample() {
    setBusy(true)
    try {
      const response = await fetch('/fictional-meadow.zip')
      if (!response.ok) throw new Error()
      await inspect(new File([await response.blob()], 'fictional-meadow.zip', { type: 'application/zip' }))
    } catch {
      setError('The fictional sample is unavailable.')
    } finally {
      setBusy(false)
    }
  }

  async function confirm() {
    if (!file || !preview || busy) return
    setBusy(true)
    setError('')
    const query = new URLSearchParams({ review: preview.review, trust: String(trust) })
    if (preview.target_id) query.set('language_id', preview.target_id)
    try {
      const result = await request<Result>('/language-packs/import?' + query, {
        method: 'POST', body: file, headers: { 'Content-Type': 'application/zip' },
      })
      setResult(result)
      refresh()
    } catch (error) { setError((error as Error).message) }
    finally { setBusy(false) }
  }

  return <>
    <button className="button secondary" onClick={() => { reset(); setOpen(true) }}><Upload size={18} /> Import Language Pack</button>
    {open && <Dialog title="Import Language Pack" close={() => setOpen(false)} busy={busy}>
      {busy && <p role="status">{preview ? 'Importing lessons…' : 'Checking the pack…'}</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {result ? <div role="status" className="success">
        <h3>Import complete</h3>
        <p>{result.name} · {result.imported} new · {result.duplicates} duplicates · {result.conflicts} conflicts skipped</p>
        {result.confirmed > 0 && <p>{result.confirmed} previously imported lessons confirmed.</p>}
        <p>{result.trusted ? 'Trusted lessons are ready for personal use.' : 'New lessons await your review.'}</p>
      </div> : !preview ? <>
        {hosted && <button className="button secondary" disabled={busy} onClick={sample}>Review Fictional Meadow sample</button>}
        <label className={'pack-drop' + (dragging ? ' dragging' : '')}
        onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => { event.preventDefault(); setDragging(false); const zip = event.dataTransfer.files[0]; if (zip) void inspect(zip) }}>
        <Upload size={28} /> Drop a ZIP here or choose a file
        <span className="field-note">Up to {hosted ? '256 KiB' : '4 MiB'}. You’ll review the lessons before importing.</span>
        <input className="sr-only" type="file" accept=".zip,application/zip" disabled={busy}
          onChange={(event) => { const zip = event.target.files?.[0]; event.target.value = ''; if (zip) void inspect(zip) }} />
      </label></> : <>
        <h3>{preview.manifest.language.name} {preview.manifest.language.native_name && '· ' + preview.manifest.language.native_name}</h3>
        <p>{[preview.manifest.language.code, ...preview.manifest.language.scripts, 'Version ' + preview.manifest.version,
          licences[preview.manifest.licence]].filter(Boolean).join(' · ')}</p>
        <p>{[preview.manifest.author, preview.manifest.attribution].filter(Boolean).join(' · ')}</p>
        <Totals counts={preview.manifest.counts} />
        <label>Import into<select disabled={busy} value={preview.target_id || ''}
          onChange={(event) => void inspect(file!, event.target.value)}>
          {preview.can_create && <option value="">New language</option>}
          {!preview.can_create && !preview.target_id && <option disabled value="">Select a compatible language</option>}
          {preview.compatible.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
        </select></label>
        <p className="pack-breakdown">{preview.counts.new} new · {preview.counts.duplicate} duplicates · {preview.counts.conflict} conflicts</p>
        {preview.errors.map((message) => <p key={message} className="error" role="alert">{message}</p>)}
        {preview.warnings.map((message) => <p key={message}>{message}</p>)}
        <details className="pack-review"><summary>Review lessons ({preview.entries.length})</summary>
          {preview.entries.map((entry) => <details key={entry.id}>
            <summary>{entry.content.text} · {entry.content.meaning || entry.content.explanation} <b>{entry.action}</b></summary>
            {entry.reason && <p>{entry.reason}</p>}
            {entry.author && <p>Author {entry.author}</p>}
            <Summary value={entry.content} kind={entry.kind} />
          </details>)}
        </details>
        <label className="pack-check"><input type="checkbox" checked={trust} disabled={busy}
          onChange={(event) => setTrust(event.target.checked)} /> I’ve reviewed this pack and trust its lessons for personal use</label>
        <p>{trust ? 'Imported lessons will be self-confirmed.' : 'New lessons will need confirmation before use.'}</p>
        <div className="pack-actions">
          <button className="button secondary" disabled={busy} onClick={reset}>Choose another ZIP</button>
          <button className="button primary" disabled={busy || !!preview.errors.length} onClick={confirm}>Confirm Import</button>
        </div>
      </>}
    </Dialog>}
  </>
}
