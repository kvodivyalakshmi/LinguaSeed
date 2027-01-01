import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUp, LoaderCircle, Sprout } from 'lucide-react'
import { Language, RateLimitError, request } from '../api'
import { info, knowledgePath } from '../knowledge/api'
import { Prediction } from '../PredictionCard'

type Answer = {
  text: string
  generated?: string
  origin: 'retrieved' | 'rule' | 'llm' | 'insufficient'
  references: Prediction['references']
}
type Turn = { question: string; answers: Answer[] }
function count(value: number, label: string) {
  return value + ' ' + label + (value === 1 ? '' : 's')
}
const labels = {
  retrieved: 'Confirmed knowledge',
  rule: 'Rule-based prediction',
  llm: 'AI prediction',
  insufficient: 'Insufficient knowledge',
}
const prompts = ['What do you know?', 'Explain the grammar rules', 'Create a new sentence', 'Give me another example']

function Result({ answer, id }: { answer: Answer; id: string }) {
  return <div className="play-answer">
    <div className="flex gap-2 items-center flex-wrap">
      <span className={'prediction-label ' + answer.origin}>{labels[answer.origin]}</span>
      {(answer.origin === 'llm' || answer.origin === 'rule') && <span className="muted">Check with a speaker</span>}
    </div>
    <p className="whitespace-pre-wrap my-2">{answer.text}</p>
    {answer.references.length > 0 && <details onToggle={event => {
      if (event.currentTarget.open) event.currentTarget.scrollIntoView({ block: 'nearest' })
    }}>
      <summary>Supporting knowledge ({answer.references.length})</summary>
      {answer.references.map(ref => <div className="mt-2" key={ref.entry_id}>
        <Link className="inline-link" to={knowledgePath(id, ref.kind) + '/' + ref.entry_id}>
          {info[ref.kind].singular} · {ref.text}
        </Link>
        <span className="muted"> · Revision {ref.revision}</span>
        {ref.detail && <p>{ref.detail}</p>}
      </div>)}
    </details>}
  </div>
}

export function Playground({ language }: { language: Language }) {
  const [turns, setTurns] = useState<Turn[]>([])
  const [text, setText] = useState('')
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [retryUntil, setRetryUntil] = useState(0)
  const input = useRef<HTMLTextAreaElement>(null)
  const log = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!retryUntil) return
    const timer = setTimeout(() => setRetryUntil(0), Math.max(0, retryUntil - Date.now()))
    return () => clearTimeout(timer)
  }, [retryUntil])
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [turns, busy])

  async function ask() {
    if (!text.trim() || busy || (consent && retryUntil)) return
    setBusy(true)
    setError('')
    try {
      const answers = await request<Answer[]>('/languages/' + language.id + '/playground', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text, history: turns.slice(-4).map(turn => turn.question), groq_consent: consent,
          previous: turns.flatMap(turn => turn.answers.flatMap(answer => answer.generated ? [answer.generated] : [])).slice(-10),
        }),
      })
      setTurns(previous => [...previous.slice(-29), { question: text, answers }])
      setText('')
    } catch (failure) {
      setError((failure as Error).message)
      if (failure instanceof RateLimitError && failure.retryAfter) {
        setRetryUntil(Date.now() + failure.retryAfter * 1000)
      }
    } finally {
      setBusy(false)
    }
  }

  return <div className="play-layout">
    <aside className="panel">
      <h2>Confirmed lessons</h2>
      <p className="text-3xl font-semibold">{language.ready_count}</p>
      <p className="muted">All lessons · {count(language.vocabulary_count, 'word')} · {count(language.sentence_count, 'sentence')} · {count(language.grammar_rule_count, 'rule')}</p>
      {language.needs_confirmation_count > 0 && <p>{language.needs_confirmation_count} awaiting review</p>}
      <h3 className="mt-6">Try a question</h3>
      {prompts.map(prompt => <button key={prompt} className="suggestion" disabled={busy}
        onClick={() => { setText(prompt); input.current?.focus() }}>{prompt}</button>)}
    </aside>
    <div className="panel play-chat">
      <div className="flex justify-between gap-3 items-center">
        <h2>Ask about {language.name}</h2>
        <button className="inline-link shrink-0" disabled={busy} onClick={() => {
          setTurns([]); setText(''); setError(''); setConsent(false)
        }}>Clear conversation</button>
      </div>
      <div ref={log} className="play-log" role="log" aria-label="Translation conversation">
        {!turns.length && <div className="play-welcome">
          <Sprout size={36} aria-hidden="true" />
          <h3>Start with a word or sentence</h3>
          <p>Ask in English or use a form you’ve taught. I’ll check confirmed lessons first.</p>
        </div>}
        {turns.map((turn, index) => <div key={index}>
          <p className="play-question">{turn.question}</p>
          {turn.answers.map((answer, i) => <Result key={i} id={language.id} answer={answer} />)}
        </div>)}
        {busy && <p role="status"><LoaderCircle className="inline animate-spin" size={18} /> Checking lessons…</p>}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <form onSubmit={event => { event.preventDefault(); void ask() }}>
        <label className="flex gap-2 items-start text-sm muted mb-3">
          <input type="checkbox" className="mt-1" disabled={busy} checked={consent}
            onChange={event => setConsent(event.target.checked)} />
          Allow Groq to process my question, recent questions, language details and confirmed lesson excerpts when local knowledge is insufficient.
        </label>
        {retryUntil > 0 && <p role="status">AI is cooling down. Uncheck Groq to keep using local retrieval.</p>}
        <div className="chat-input">
          <textarea aria-label="Translation question" ref={input} rows={3} maxLength={2000} disabled={busy}
            placeholder="Ask for a translation or a new sentence…" value={text}
            onChange={event => setText(event.target.value)}
            onKeyDown={event => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault()
                void ask()
              }
            }} />
          <button className="button primary" aria-label="Send question" disabled={busy || !text.trim() || (consent && !!retryUntil)}>
            <ArrowUp size={20} />
          </button>
        </div>
      </form>
    </div>
  </div>
}
