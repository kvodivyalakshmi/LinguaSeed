import { Check, ChevronDown, PencilLine, Repeat2, SkipForward } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Content, info, Kind, knowledgePath } from './knowledge/api'
import { grammaticalLabels } from './knowledge/Summary'

export type FeedbackAction = 'correct' | 'correction' | 'alternative' | 'skip'
export type Prediction = {
  id: string
  origin: 'retrieved' | 'rule' | 'llm' | 'hypothesis'
  kind: Kind
  content: Content
  message_index: number
  references: { entry_id: string; revision: number; kind: Kind; text: string; detail?: string }[]
  feedback: { action: FeedbackAction; saved_text?: string; saved_revision?: number; draft_id?: string }[]
}

const labels = {
  retrieved: 'Confirmed lesson',
  rule: 'Rule-based prediction',
  llm: 'AI prediction',
  hypothesis: 'Grammar hypothesis',
}

export function PredictionCard({ prediction, languageId, busy, onFeedback }: {
  prediction: Prediction
  languageId: string
  busy: boolean
  onFeedback: (action: FeedbackAction, text?: string) => void
}) {
  const [editing, setEditing] = useState<FeedbackAction>()
  const [text, setText] = useState('')
  const { content, origin, references, feedback } = prediction
  const latest = feedback.at(-1)
  const hypothesis = origin === 'hypothesis'
  const skipped = latest?.action === 'skip'
  const saved = latest?.saved_revision
  const completed = skipped || saved
  return <article className="prediction-card">
    <header>
      <span className={'prediction-label ' + origin}>{labels[origin]}</span>
      {origin !== 'retrieved' && !completed && <span className="muted">Needs your review</span>}
    </header>
    <p className="prediction-text">{hypothesis ? content.pattern : content.text}</p>
    <p className="prediction-gloss">{content.meaning}</p>
    {content.context && <p className="muted">{content.context}</p>}
    {content.variants.map((form, index) =>
      <p key={index} className="muted">Alternative · {form.text}{form.meaning && ' — ' + form.meaning}</p>)}
    {Object.entries(content.attributes).map(([key, value]) =>
      <p className="muted" key={key}>{grammaticalLabels[key] ?? key} · {value}</p>)}
    <details>
      <summary><ChevronDown size={16} /> Supporting knowledge ({references.length})</summary>
      <ul>{references.map((ref, index) =>
        <li key={index}>
          <Link className="inline-link" to={knowledgePath(languageId, ref.kind) + '/' + ref.entry_id}>
            {info[ref.kind].singular} · {ref.text}
          </Link>
          <span className="muted"> · Revision {ref.revision}</span>
          {ref.detail && <p>{ref.detail}</p>}
        </li>)}</ul>
    </details>
    {saved && <p className="success">Confirmed in revision {saved} · {latest.saved_text}</p>}
    {skipped && <p className="muted">Skipped</p>}
    {!completed && !editing && <div className="prediction-actions">
      {origin !== 'retrieved' && <button disabled={busy} onClick={() => onFeedback('correct')}>
        <Check size={16} /> Correct
      </button>}
      <button disabled={busy} onClick={() => setEditing('correction')}>
        <PencilLine size={16} /> Needs correction
      </button>
      {!hypothesis && <button disabled={busy} onClick={() => setEditing('alternative')}>
        <Repeat2 size={16} /> Alternative expression
      </button>}
      <button disabled={busy} onClick={() => onFeedback('skip')}><SkipForward size={16} /> Skip</button>
    </div>}
    {editing && <form className="registration mt-3" onSubmit={event => {
      event.preventDefault()
      if (!text.trim() || busy) return
      onFeedback(editing, text)
      setEditing(undefined)
    }}>
      <label>{editing === 'alternative' ? 'Alternative expression' : 'Your correction'}
        <textarea required maxLength={2000} rows={2} value={text} onChange={event => setText(event.target.value)}
          placeholder={editing === 'alternative' ? 'Write another way to say this' : 'Write the corrected form or explain the change'} />
      </label>
      <div className="flex gap-3 mt-3">
        <button className="button primary" disabled={busy || !text.trim()}>Review feedback</button>
        <button type="button" className="inline-link" onClick={() => setEditing(undefined)}>Cancel</button>
      </div>
    </form>}
  </article>
}
