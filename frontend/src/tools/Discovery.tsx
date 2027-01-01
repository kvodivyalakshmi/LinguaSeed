import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Language, request } from '../api'
import { LoadError, useRegistryResource } from '../Languages'
import { Entry, knowledgePath } from '../knowledge/api'
import { Prediction } from '../PredictionCard'

type Candidate = {
  id: string; script: string; pattern: string; meaning: string; slot: string; explanation: string
  examples: { native: string; english: string; reference: Prediction['references'][number] }[]
}

function Rule({ item, language, reject }: { item: Candidate; language: Language; reject: () => void }) {
  const [draft, setDraft] = useState({
    title: 'Possible ' + item.slot + ' pattern', pattern: item.pattern, meaning: item.meaning, explanation: item.explanation,
  })
  const [mode, setMode] = useState<'suggestion' | 'edit' | 'review'>('suggestion')
  const [confirmed, setConfirmed] = useState(false)
  const [saved, setSaved] = useState<Entry>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const path = knowledgePath(language.id, 'grammar')

  async function save() {
    setBusy(true)
    setError('')
    try {
      setSaved(await request<Entry>('/languages/' + language.id + '/discovery', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...draft, id: item.id, confirmed }),
      }))
    } catch (failure) {
      setError((failure as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (saved) return <article className="panel">
    <p className="success" role="status">Grammar rule confirmed and saved.</p>
    <Link to={path + '/' + saved.id} className="inline-link">View saved rule</Link>
  </article>

  return <article className="panel grid gap-4">
    <div>
      <span className="status-badge status-draft">{mode === 'review' ? 'Review rule' : 'Suggested pattern'} · {item.script}</span>
      <h2 className="mt-3">{draft.pattern}</h2>
      <p>{draft.meaning}</p>
      <p className="mt-2">{draft.explanation}</p>
    </div>
    <div>
      <h3>{item.examples.length} supporting sentence pairs</h3>
      <p className="muted">Variable component [{item.slot}]</p>
      <ul className="grid gap-2 mt-2">
        {item.examples.map(({ reference, native, english }) => <li key={reference.entry_id} className="rule-example">
          <Link className="inline-link" to={knowledgePath(language.id, 'sentences') + '/' + reference.entry_id}>
            {reference.text}
          </Link>
          <p>{reference.detail}</p>
          <p className="muted">{native} ↔ {english} · Revision {reference.revision}</p>
        </li>)}
      </ul>
    </div>
    <p className="muted">These examples show a repeated structure. They cannot establish when it applies or whether it has exceptions.</p>
    {mode === 'edit' && <form className="registration grid gap-3" onSubmit={event => {
      event.preventDefault()
      setMode('review')
      setConfirmed(false)
    }}>
      {Object.entries(draft).map(([key, value]) => <label key={key}>
        {({ title: 'Rule title', pattern: 'Pattern', meaning: 'English pattern', explanation: 'Explanation' } as Record<string, string>)[key]}
        <textarea value={value} rows={key === 'explanation' ? 3 : 1} maxLength={key === 'title' ? 120 : 2000}
          required onChange={event => setDraft({ ...draft, [key]: event.target.value })} />
      </label>)}
      <button className="button primary justify-self-start" disabled={Object.values(draft).some(value => !value.trim())}>Review rule</button>
    </form>}
    {mode === 'review' && <div className="grid gap-3">
      <h3>{draft.title}</h3>
      <label><input type="checkbox" checked={confirmed} disabled={busy}
        onChange={event => setConfirmed(event.target.checked)} />
        {' '}I speak this language and confirm that this rule matches my usage.</label>
      <button className="button primary justify-self-start" disabled={!confirmed || busy} onClick={save}>
        {busy ? 'Saving…' : 'Confirm and Save'}
      </button>
    </div>}
    {error && <p className="error" role="alert">{error}</p>}
    <div className="flex flex-wrap gap-3">
      {mode === 'suggestion' && <button className="button primary" onClick={() => setMode('review')}>Accept</button>}
      {mode !== 'edit' && <button className="button secondary" disabled={busy} onClick={() => setMode('edit')}>Edit</button>}
      <button className="inline-link" disabled={busy} onClick={reject}>Reject</button>
    </div>
  </article>
}

function analyze(path: string) {
  return request<Candidate[]>(path)
}

export function Discovery({ language }: { language: Language }) {
  const { data, error, retry } = useRegistryResource('/languages/' + language.id + '/discovery', analyze)
  const [rejected, setRejected] = useState<string[]>([])
  const items = data?.filter(item => !rejected.includes(item.id))
  if (error) return <LoadError message={error} retry={retry} />
  if (!items) return <p role="status">Comparing confirmed sentences…</p>
  return <div className="grid gap-5">
    <p>Pattern analysis compares confirmed sentence pairs in the same script and context.</p>
    {!items.length && <div className="panel">
      <h2>{rejected.length ? 'No remaining suggestions' : 'More examples needed'}</h2>
      <p>Teach two or more sentences with the same structure and one different word in each language. Add their English meanings and confirm both lessons.</p>
      <Link className="inline-link mt-3" to={'/languages/' + language.id + '/teach/sentences'}>Teach a sentence</Link>
    </div>}
    {items.map(item => <Rule key={item.id} item={item} language={language} reject={() => setRejected([...rejected, item.id])} />)}
  </div>
}
