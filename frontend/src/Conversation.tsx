import { ArrowLeft, ArrowUp, BookOpen, Braces, History, LoaderCircle, MessageCircle, Plus, Sprout } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { hosted, Language, RateLimitError, registry, request } from './api'
import { LoadError, useRegistryResource } from './Languages'
import { Content, info, Kind } from './knowledge/api'
import { TeachingForm } from './knowledge/TeachingForm'
import { Prediction, PredictionCard, FeedbackAction } from './PredictionCard'
import './conversation.css'

type Draft = { id: string; kind: Kind; content: Content; entry_id: string | null; expected_revision: number | null }
type Thread = {
  id: string
  version: number
  messages: { role: 'assistant' | 'user'; text: string }[]
  predictions?: Prediction[]
  focus?: string | null
  drafts?: Draft[]
  draft?: Draft | null
}
type HistoryItem = { id: string; title: string }
const starters = [
  { label: 'Teach a word', icon: BookOpen, prompt: 'A word I use often is ' },
  { label: 'Share a sentence', icon: MessageCircle, prompt: 'In everyday conversation, we say ' },
  { label: 'Explain a rule', icon: Braces, prompt: 'A grammar rule in my language is ' },
  { label: 'Recall lessons', icon: History, prompt: 'What have I taught you so far?' },
  { label: 'Try a sentence', icon: Sprout, prompt: 'Create a new sentence using what I taught you.' },
]

function post(path: string, body?: object) {
  return request<Thread>(path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })
}

async function loadHistory(path: string) {
  const history = await request<HistoryItem[]>(path)
  const current = history.length ? await request<Thread>(path + '/' + history[0].id) : undefined
  return { history, current }
}

export function Conversation() {
  const { id = '' } = useParams()
  const language = useRegistryResource(id, registry.get)
  const path = '/languages/' + id + '/conversations'
  const threads = useRegistryResource(path, loadHistory)
  if (language.error) return <LoadError message={language.error} retry={language.retry} />
  if (threads.error) return <LoadError message={threads.error} retry={threads.retry} />
  if (!language.data || !threads.data) return <p className="shell page" role="status">Loading conversations…</p>
  return <Chat key={id} language={language.data} path={path} initial={threads.data} />
}

function Chat({ language, path, initial }: {
  language: Language; path: string; initial: Awaited<ReturnType<typeof loadHistory>>
}) {
  const [history, setHistory] = useState(initial.history)
  const [current, setCurrent] = useState(initial.current)
  const [text, setText] = useState('')
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const submitting = useRef(false)
  const [retry, setRetry] = useState<{ text: string; deadline: number }>()
  const [remaining, setRemaining] = useState(0)
  const waiting = remaining > 0 && retry?.text === text
  useEffect(() => {
    if (!retry) return
    const tick = () => {
      const seconds = Math.max(0, Math.ceil((retry.deadline - Date.now()) / 1000))
      setRemaining(seconds)
      if (!seconds) window.clearInterval(timer)
    }
    const timer = window.setInterval(tick, 1000)
    tick()
    return () => window.clearInterval(timer)
  }, [retry])
  const [pending, setPending] = useState('')
  const [error, setError] = useState('')
  const [showHistory, setShowHistory] = useState(false)
  const input = useRef<HTMLTextAreaElement>(null)
  const log = useRef<HTMLDivElement>(null)
  const drafts = current?.drafts ?? (current?.draft ? [current.draft] : [])
  const [reviews, setReviews] = useState<Record<string, Content | null>>({})
  const editing = drafts.some(draft => reviews[draft.id] === null)
  useEffect(() => {
    const view = log.current
    if (!view) return
    const latest = view.querySelector<HTMLElement>(':scope > div:last-child .prediction-group')
    if (latest && !pending) {
      const request = latest.parentElement?.previousElementSibling as HTMLElement | null
      view.scrollTop = Math.max(0, (request?.offsetTop ?? latest.offsetTop) - 12)
      return
    }
    const card = view.querySelector('section')
    if (pending || !card || !current?.messages.length) {
      view.scrollTop = view.scrollHeight
      return
    }
    if (drafts.length > 1) {
      const reply = view.querySelectorAll<HTMLElement>('.chat-message')
      view.scrollTop = Math.max(0, (reply[reply.length - 1]?.offsetTop ?? 0) - 12)
      return
    }
    const preceding = view.querySelectorAll<HTMLElement>('.chat-message')
    const lastReply = preceding[preceding.length - 1]
    const lastMessage = preceding[preceding.length - 2] ?? lastReply
    const top = card.offsetTop + card.offsetHeight - view.clientHeight + 12
    view.scrollTop = top <= lastMessage.offsetTop - 12 ? lastMessage.offsetTop - 12 : lastReply.offsetTop - 12
  }, [current, pending])

  async function open(id?: string) {
    if (submitting.current) return
    submitting.current = true
    setBusy(true)
    setError('')
    try {
      setCurrent(id ? await request<Thread>(path + '/' + id) : undefined)
      setReviews({})
      setConsent(false)
      setRetry(undefined)
      setRemaining(0)
      setShowHistory(false)
      setText('')
    } catch (failure) {
      setError((failure as Error).message)
    } finally {
      submitting.current = false
      setBusy(false)
    }
  }

  async function act(action: 'messages' | 'cancel' | 'confirm' | 'confirm-all' | 'feedback',
    draft?: Draft, content?: Content, feedback?: { prediction_id: string; action: FeedbackAction; text?: string }) {
    if (submitting.current || (action === 'messages' && (!text.trim() || waiting))) return
    submitting.current = true
    setBusy(true)
    setError('')
    if (action === 'messages') setPending(text)
    try {
      const thread = current ?? await post(path)
      setCurrent(thread)
      const result = await post(path + '/' + thread.id + '/' + action, {
        version: thread.version,
        ...(action === 'messages' ? { text, ...(hosted && { groq_consent: consent }) } : { draft_id: draft?.id, content }),
        ...feedback,
        ...(action === 'confirm-all' ? {
          reviews: drafts.map(item => ({ draft_id: item.id, content: reviews[item.id] ?? item.content })),
        } : {}),
      })
      setCurrent(result)
      setHistory(previous => [
        { id: result.id, title: result.messages[0].text.slice(0, 70) },
        ...previous.filter(item => item.id !== result.id),
      ])
      if (action === 'messages') {
        setText('')
        if (retry?.text === text) {
          setRetry(undefined)
          setRemaining(0)
        }
      }
    } catch (failure) {
      if (failure instanceof RateLimitError && failure.retryAfter && action === 'messages') {
        setRetry({ text, deadline: Date.now() + failure.retryAfter * 1000 })
        setRemaining(failure.retryAfter)
      } else {
        setError((failure as Error).message)
      }
    } finally {
      submitting.current = false
      setPending('')
      setBusy(false)
    }
  }

  return <div className="shell chat">
    <div className="chat-title">
      <Link to={'/languages/' + language.id} className="inline-link"><ArrowLeft size={16} /> Language details</Link>
      <h1>Teach {language.name}</h1>
      <button className="button secondary chat-toggle" aria-expanded={showHistory} onClick={() => setShowHistory(!showHistory)}>
        <History size={17} /> History
      </button>
    </div>
    <div className="chat-layout">
      <aside className={showHistory ? 'chat-history open' : 'chat-history'}>
        <button className="button primary" disabled={busy} onClick={() => open()}><Plus size={18} /> New conversation</button>
        <h2>Conversations</h2>
        {history.map(item => <button key={item.id} className="chat-thread" disabled={busy}
          aria-current={current?.id === item.id} onClick={() => open(item.id)}>{item.title}</button>)}
        {!history.length && <p className="muted">Your conversations will appear here.</p>}
      </aside>
      <div className="chat-main">
        <div className="chat-log" ref={log} role="log" aria-label="Conversation">
          {!current?.messages.length && !pending && <div className="chat-welcome">
            <span className="chat-icon"><Sprout size={30} /></span>
            <h2>What can you teach me today?</h2>
            <p>I’m learning {language.name} from you. Share a word, a phrase you use at home, or a rule you know by heart.</p>
            <div className="chat-starters">{starters.map(({ label, icon: Icon, prompt }) =>
              <button className="button secondary" key={label} onClick={() => { setText(prompt); input.current?.focus() }}>
                <Icon size={17} /> {label}
              </button>)}</div>
          </div>}
          {current?.messages.map((message, index) => {
            const predictions = current.predictions?.filter(item => item.message_index === index) ?? []
            return <div key={index}>
              <div className={'chat-message ' + message.role}>
                {message.role === 'assistant' && <Sprout size={22} aria-hidden="true" />}
                <p><span className="sr-only">{message.role === 'user' ? 'You' : 'LinguaSeed'} </span>{message.text}</p>
              </div>
              {predictions.length > 0 && <div className="prediction-group">
                {predictions.map(prediction => <PredictionCard key={prediction.id} prediction={prediction}
                  languageId={language.id} busy={busy}
                  onFeedback={(action, text) => act('feedback', undefined, undefined, { prediction_id: prediction.id, action, text })} />)}
              </div>}
            </div>
          })}
          {pending && <div className="chat-message user"><p>{pending}</p></div>}
          {pending && <div className="chat-message assistant" role="status"><LoaderCircle className="animate-spin" size={20} /> Learning…</div>}
          {drafts.length > 0 && <div className="chat-review">
            {drafts.length > 1 && <div className="batch-actions">
              <strong>Review {drafts.length} lessons</strong>
              <button className="button primary" disabled={busy || editing} onClick={() => act('confirm-all')}>
                Confirm All
              </button>
            </div>}
            {drafts.map(draft => <div className="draft-card" key={draft.id ?? current?.version}>
              <p className="chat-kind">{draft.entry_id ? 'Correction to revision ' + draft.expected_revision : 'New ' + info[draft.kind].singular}</p>
              <TeachingForm language={language} kind={draft.kind} conversation={{
                content: draft.content, busy, multiple: drafts.length > 1,
                cancel: () => act('cancel', draft),
                confirm: value => act('confirm', draft, value),
                onReview: value => setReviews(previous => ({ ...previous, [draft.id]: value })),
              }} />
            </div>)}
          </div>}
        </div>
        <div className="chat-bottom">
          {error && <p role="alert" className="error">{error}</p>}
          {retry && <div className="chat-retry" role="status">
            {remaining > 0 ? `${hosted ? 'AI limit reached.' : 'Groq’s request limit was reached.'} Retry in ${remaining} ${remaining === 1 ? 'second' : 'seconds'}.`
              : 'You can retry your message now.'}
            {text !== retry.text && <button type="button" className="inline-link" disabled={busy}
              onClick={() => { setText(retry.text); input.current?.focus() }}>Restore message</button>}
          </div>}
          {hosted && <label className="chat-disclosure">
            <input type="checkbox" checked={consent} disabled={busy} onChange={event => setConsent(event.target.checked)} />
            {' '}Allow Groq to process my messages, recent chat, drafts, predictions, language details and confirmed lesson excerpts.
            Leave unchecked for local recall. Uncheck to stop sharing future turns.
          </label>}
          <form className="chat-input" onSubmit={event => { event.preventDefault(); act('messages') }}>
            <textarea ref={input} aria-label="Message" rows={2} maxLength={2000} value={text}
              disabled={busy} placeholder={current?.focus ? 'Write your correction or alternative…' :
                drafts.length ? 'Continue teaching or ask what I know…' : 'Teach me something in ' + language.name + '…'}
              onChange={event => { setText(event.target.value); setError('') }}
              onKeyDown={event => {
                if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault()
                  act('messages')
                }
              }} />
            <button aria-label="Send" className="button primary" disabled={busy || waiting || !text.trim()}><ArrowUp size={21} /></button>
          </form>
          {!hosted && <p className="chat-disclosure">Chats stay on this device. Groq may process messages, recent context and confirmed lessons.</p>}
        </div>
      </div>
    </div>
  </div>
}
