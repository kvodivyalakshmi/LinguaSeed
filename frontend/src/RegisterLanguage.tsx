import { ArrowLeft, ArrowRight, Plus, X } from 'lucide-react'
import { FormEvent, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { registry } from './api'
import { StorageInfo } from './tools/StorageInfo'

const commonScripts = ['Latin', 'Sourashtra', 'Tamil', 'Devanagari', 'Arabic', 'Cyrillic']
const scriptKey = (script: string) => script.normalize('NFKC').toLowerCase()

export function RegisterLanguage() {
  const navigate = useNavigate()
  const [scripts, setScripts] = useState<string[]>([])
  const [custom, setCustom] = useState('')
  const [error, setError] = useState('')
  const [scriptError, setScriptError] = useState('')
  const [saving, setSaving] = useState(false)
  const submitting = useRef(false)

  function toggleScript(script: string) {
    if (scripts.some((selected) => scriptKey(selected) === scriptKey(script))) {
      setScripts(scripts.filter((selected) => scriptKey(selected) !== scriptKey(script)))
    } else if (scripts.length < 16) {
      setScripts([...scripts, script])
    } else {
      setScriptError('Select up to 16 writing scripts.')
      return
    }
    setScriptError('')
  }

  function addCustom() {
    const name = custom.trim()
    if (!name) return
    if (scripts.some((script) => scriptKey(script) === scriptKey(name))) {
      setScriptError('This script is already selected.')
      return
    }
    if (scripts.length >= 16) {
      setScriptError('Select up to 16 writing scripts.')
      return
    }
    toggleScript(name)
    setCustom('')
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting.current) return
    setError('')
    if (custom.trim()) {
      setScriptError('Add the custom script or clear the field before registering.')
      return
    }
    if (scripts.length === 0) {
      setScriptError('Select at least one writing script.')
      return
    }
    const form = new FormData(event.currentTarget)
    const field = (name: string) => String(form.get(name) ?? '').trim()
    if (!field('name')) {
      setError('Enter a language name.')
      return
    }
    submitting.current = true
    setSaving(true)
    try {
      const language = await registry.register({
        name: field('name'),
        native_name: field('native_name') || undefined,
        code: field('code') || undefined,
        country: field('country') || undefined,
        region: field('region') || undefined,
        scripts,
        description: field('description') || undefined,
      })
      navigate('/languages/' + language.id, { replace: true, state: { registered: true } })
    } catch (failure) {
      setError((failure as Error).message)
    } finally {
      submitting.current = false
      setSaving(false)
    }
  }

  return <section className="shell page form-page">
    <Link className="inline-link mb-6" to="/languages"><ArrowLeft size={16} /> Language registry</Link>
    <div className="flex gap-2 items-center"><h1>Add a language</h1><StorageInfo /></div>
    <p className="muted mb-6">Add its name and writing scripts to the registry.</p>
    <form className="panel registration" onSubmit={submit}>
      <fieldset disabled={saving} className="grid gap-5">
        <div className="grid gap-5 sm:grid-cols-2">
          <label>Language name <span className="field-note">(required)</span><input name="name" maxLength={120} required /></label>
          <label>Native name <span className="field-note">(optional)</span><input name="native_name" maxLength={120} /></label>
          <label>Language code <span className="field-note">(optional)</span><input name="code" placeholder="e.g. en-IN" maxLength={63} pattern="[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*" /></label>
          <label>Country <span className="field-note">(optional)</span><input name="country" maxLength={100} /></label>
          <label>Region <span className="field-note">(optional)</span><input name="region" maxLength={100} /></label>
        </div>
        <fieldset aria-describedby="script-hint">
          <legend>Writing scripts <span className="field-note">(required)</span></legend>
          <p id="script-hint" className="muted mb-3">Select one or more scripts, or add your own.</p>
          <div className="script-options">{commonScripts.map((script) =>
            <label key={script}><input type="checkbox" checked={scripts.some((value) => scriptKey(value) === scriptKey(script))} onChange={() => toggleScript(script)} />{script}</label>
          )}</div>
          <label className="mt-4">Custom script<input value={custom} maxLength={80} onChange={(event) => { setCustom(event.target.value); setScriptError('') }}
            onKeyDown={(event) => { if (event.key === 'Enter') { event.preventDefault(); addCustom() } }} /></label>
          <button type="button" className="button secondary mt-2" onClick={addCustom} disabled={!custom.trim()}><Plus size={16} /> Add script</button>
          <ul className="tags">{scripts.filter((script) => !commonScripts.some((common) => scriptKey(common) === scriptKey(script))).map((script) =>
            <li key={script}><button type="button" onClick={() => toggleScript(script)} aria-label={`Remove ${script}`}>{script} <X size={14} /></button></li>
          )}</ul>
          {scriptError && <p className="error mt-2" role="alert">{scriptError}</p>}
        </fieldset>
        <label>Description <span className="field-note">(optional)</span><textarea name="description" rows={4} maxLength={1500} /></label>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="flex flex-wrap items-center gap-4">
          <button className="button primary" type="submit">{saving ? 'Registering…' : 'Register language'} <ArrowRight size={17} /></button>
          <Link className="inline-link" to="/languages">Cancel</Link>
        </div>
      </fieldset>
      {saving && <p className="sr-only" role="status">Submitting registration</p>}
    </form>
  </section>
}
