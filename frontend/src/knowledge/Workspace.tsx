import { ArrowLeft, ArrowRight, BookOpen, BookText, Braces, Search, Sprout } from 'lucide-react'
import { FormEvent, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { Language, registry } from '../api'
import { LoadError, useRegistryResource } from '../Languages'
import { info, Kind, kinds, knowledge, knowledgePath, needsConfirmation, statusLabels } from './api'
import { StatusBadge, Summary } from './Summary'
import { TeachingForm } from './TeachingForm'

type Mode = 'choose' | 'teach' | 'browse' | 'entry' | 'correct'
const icons = { vocabulary: BookOpen, sentences: BookText, grammar: Braces }

export function KnowledgeWorkspace({ mode }: { mode: Mode }) {
  const { id = '', kind, entryId } = useParams()
  const { data: language, error, retry } = useRegistryResource(id, registry.get)
  const selected = kinds.find((item) => item === kind)
  if (!language) return <section className="shell page">
    <Link className="inline-link mb-5" to="/languages"><ArrowLeft size={16} /> Language registry</Link>
    {error ? <LoadError message={error} retry={retry} /> : <p role="status">Loading language…</p>}
  </section>

  const base = '/languages/' + language.id
  const title = mode === 'choose' ? `Teach in ${language.name}`
    : mode === 'teach' && selected ? info[selected].teach
    : mode === 'correct' ? 'Correct an entry'
    : `${language.name} · My Knowledge Base`

  return <section className="shell page">
    <Link to={base} className="inline-link mb-5"><ArrowLeft size={16} /> {language.name}</Link>
    <div className="page-heading"><h1>{title}</h1>
      {mode === 'browse' && <Link to={base + '/teach'} className="button primary">Teach through Forms <ArrowRight size={17} /></Link>}
    </div>
    {mode === 'choose' ? <TeachingChoices language={language} /> : selected ? <>
      {mode === 'teach' && <TeachingForm key={language.id + selected} language={language} kind={selected} />}
      {mode === 'browse' && <Browser key={language.id + selected} language={language} kind={selected} />}
      {(mode === 'entry' || mode === 'correct') && entryId &&
        <EntryDetails key={mode + ":" + language.id + ":" + selected + ":" + entryId} language={language} kind={selected} id={entryId} correct={mode === 'correct'} />}
    </> : <p role="alert">Choose a teaching option or knowledge section from the language page.</p>}
  </section>
}

function TeachingChoices({ language }: { language: Language }) {
  const descriptions = {
    vocabulary: 'Share a word, what it means, and other ways to write it.',
    sentences: 'Share a complete thought and when you would say it.',
    grammar: 'Describe a pattern you notice and show it with examples.',
  }
  return <>
    <p className="muted mb-5">Use the writing script you know best. Add details when they help explain what you say.</p>
    <div className="grid gap-4 md:grid-cols-3">
      {kinds.map((kind) => {
        const Icon = icons[kind]
        return <article className="panel" key={kind}>
          <Icon className="feature-icon" aria-hidden="true" /><h2>{info[kind].teach}</h2><p>{descriptions[kind]}</p>
          <Link className="inline-link mt-4" to={`/languages/${language.id}/teach/${kind}`}>{info[kind].teach} <ArrowRight size={17} /></Link>
        </article>
      })}
    </div>
    <Link className="button secondary mt-6" to={knowledgePath(language.id, 'vocabulary')}>My Knowledge Base</Link>
  </>
}

function Browser({ language, kind }: { language: Language; kind: Kind }) {
  const [params, setParams] = useSearchParams()
  const path = knowledgePath(language.id, kind)
  const query = new URLSearchParams()
  for (const key of ['search', 'script', 'status', 'category', 'page']) {
    const value = params.get(key)
    if (value) query.set(key, value)
  }
  query.set('page_size', '12')
  const { data, error, retry } = useRegistryResource(path + '?' + query, knowledge.list)

  function filter(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const next = new URLSearchParams()
    for (const [key, value] of fields) {
      if (typeof value === 'string' && value.trim()) next.set(key, value.trim())
    }
    setParams(next)
  }

  function changePage(page: number) {
    const next = new URLSearchParams(params)
    next.set('page', String(page))
    setParams(next)
  }

  return <>
    <nav className="knowledge-nav mb-6" aria-label="Knowledge sections">
      {kinds.map((key) => <Link key={key} to={knowledgePath(language.id, key)} aria-current={key === kind ? 'page' : undefined}>{info[key].label}</Link>)}
    </nav>
    <form className="panel registration grid gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-6" key={params.toString()} onSubmit={filter}>
      <label>Search {info[kind].label.toLowerCase()}<input name="search" type="search" defaultValue={params.get('search') ?? ''} maxLength={200} placeholder="Search text or meanings" /></label>
      <label>Writing script<select name="script" defaultValue={params.get('script') ?? ''}>
        <option value="">All scripts</option>{language.scripts.map((script) => <option key={script}>{script}</option>)}
      </select></label>
      <label>Knowledge status<select name="status" defaultValue={['draft', 'pending_review'].includes(params.get('status') ?? '') ? 'needs_confirmation' : params.get('status') ?? ''}>
        <option value="">All statuses</option>
        <option value="ready">Ready to use</option>
        <option value="needs_confirmation">Needs confirmation</option>
        {Object.entries(statusLabels).filter(([status]) => !['superseded', 'draft', 'pending_review'].includes(status)).map(([key, label]) => <option value={key} key={key}>{label}</option>)}
      </select></label>
      <label>{kind === 'vocabulary' ? 'Part of speech' : 'Category'}<input name="category" defaultValue={params.get('category') ?? ''} maxLength={120} /></label>
      <div className="flex flex-wrap gap-3 sm:col-span-2">
        <button className="button primary" type="submit"><Search size={16} /> Apply filters</button>
        {params.size > 0 && <Link to={path} className="inline-link">Clear filters</Link>}
      </div>
    </form>
    {error && <LoadError message={error} retry={retry} />}
    {!data && !error && <p role="status">Loading entries…</p>}
    {data && <>
      <p className="muted mb-4" role="status">{data.total} {data.total === 1 ? 'entry' : 'entries'}</p>
      {data.items.length === 0 && <div className="panel empty">
        <Sprout aria-hidden="true" />
        <h2>{params.size ? 'No entries match these filters' : `No ${info[kind].label.toLowerCase()} yet`}</h2>
        <Link className="inline-link mt-3" to={params.size ? path : `/languages/${language.id}/teach/${kind}`}>{params.size ? 'Clear filters' : info[kind].teach}</Link>
      </div>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data.items.map(({ id, revision }) => <article className="panel grid gap-3" key={id}>
          <div className="flex flex-wrap items-center gap-2"><StatusBadge status={revision.status} /><span className="muted">{revision.script}</span></div>
          <h2>{revision.text}</h2>
          <p>{revision.meaning || revision.explanation}</p>
          <Link className="inline-link" to={path + '/' + id} aria-label={`View entry: ${revision.text}`}>View entry <ArrowRight size={16} /></Link>
        </article>)}
      </div>
      {(data.page > 1 || data.total > data.page_size) && <nav className="flex flex-wrap gap-4 items-center mt-5" aria-label="Result pages">
        <button className="button secondary" disabled={data.page === 1} onClick={() => changePage(data.page - 1)}>Previous</button>
        <span>Page {data.page}</span>
        <button className="button secondary" disabled={data.page * data.page_size >= data.total} onClick={() => changePage(data.page + 1)}>Next</button>
      </nav>}
    </>}
  </>
}

function EntryDetails({ language, kind, id, correct }: { language: Language; kind: Kind; id: string; correct: boolean }) {
  const path = knowledgePath(language.id, kind) + '/' + encodeURIComponent(id)
  const { data, error, retry } = useRegistryResource(path, knowledge.entry)
  const [confirming, setConfirming] = useState(false)
  const [confirmationError, setConfirmationError] = useState('')
  const [confirmed, setConfirmed] = useState(false)

  async function confirmEntry() {
    if (!data || confirming) return
    setConfirming(true)
    setConfirmationError('')
    try {
      await knowledge.confirm(path, data.revision.number)
      setConfirmed(true)
      retry()
    } catch (failure) {
      setConfirmationError((failure as Error).message)
    } finally {
      setConfirming(false)
    }
  }

  if (error) return <LoadError message={error} retry={retry} />
  if (!data) return <p role="status">Loading entry…</p>
  if (correct) return <TeachingForm key={id + ':' + data.revision.number} language={language} kind={kind} entry={data} />
  return <>
    <Link className="inline-link mb-4" to={knowledgePath(language.id, kind)}><ArrowLeft size={16} /> {info[kind].label}</Link>
    <article className="panel teaching-panel">
      <div className="flex justify-between flex-wrap items-center gap-3 mb-4">
        <StatusBadge status={data.revision.status} />
        <div className="flex flex-wrap gap-2">
          {needsConfirmation(data.revision.status) && <button className="button primary" disabled={confirming} onClick={confirmEntry}>{confirming ? 'Confirming…' : 'Confirm Entry'}</button>}
          <Link className="button secondary" to={path + '/correct'}>Correct entry</Link>
        </div>
      </div>
      {confirmed && <p role="status" className="success">Entry confirmed. It is now ready to use.</p>}
      {confirmationError && <p role="alert" className="error">{confirmationError} <button className="inline-link" onClick={retry}>Reload entry</button></p>}
      <Summary value={data.revision} kind={kind} />
    </article>
    <History key={data.revision.status} path={path} kind={kind} />
  </>
}

function History({ path, kind }: { path: string; kind: Kind }) {
  const { data, error, retry } = useRegistryResource(path, knowledge.history)
  return <section className="teaching-panel mt-6">
    <h2 className="mb-4">Revision history</h2>
    {error && <LoadError message={error} retry={retry} />}
    {!error && !data && <p role="status">Loading revisions…</p>}
    {data?.map((revision) => <details className="panel mb-3" key={revision.id}>
      <summary>Revision {revision.number} · <time dateTime={revision.created_at}>{new Date(revision.created_at).toLocaleString()}</time> <StatusBadge status={revision.status} /></summary>
      {revision.superseded_from_status && <p className="mt-3">Previous status: {statusLabels[revision.superseded_from_status]}</p>}
      {revision.confirmed_at && <p className="muted mt-3">Self-confirmed <time dateTime={revision.confirmed_at}>{new Date(revision.confirmed_at).toLocaleString()}</time></p>}
      {revision.correction_reason && <p className="mt-3">Correction reason: {revision.correction_reason}</p>}
      <div className="mt-3"><Summary value={revision} kind={kind} /></div>
    </details>)}
  </section>
}


