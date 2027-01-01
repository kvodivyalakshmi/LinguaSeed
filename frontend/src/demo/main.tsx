import { StrictMode, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { Brand, Home } from '../Home'
import { info, kinds, type Kind } from '../knowledge/api'
import { Summary } from '../knowledge/Summary'
import { confirm, draft, initialLanguages, search, type Language } from './memory'
import { Walkthrough, Integration } from './Guides'
import '../styles.css'
import './demo.css'

function Counts({ language }: { language: Language }) {
  return <dl className="counts">{kinds.map(kind => <div key={kind}>
    <dt>{info[kind].label}</dt>
    <dd>{language.lessons.filter(item => item.kind === kind).length}</dd>
  </div>)}</dl>
}

function Dashboard({ languages }: { languages: Language[] }) {
  return <section className="shell page">
    <div className="page-heading">
      <h1>Languages</h1>
      <Link className="button primary" to="/languages/new">Register a language</Link>
    </div>
    <div className="grid gap-4 md:grid-cols-2">
      {languages.map(language => <article className="panel" key={language.id}>
        <h2>{language.name}</h2>
        <p>{language.script} · {language.id === 'meadow' ? 'Fictional sample' : 'Temporary language'}</p>
        <Counts language={language} />
        <Link className="inline-link" to={'/languages/' + language.id}>Explore {language.name} →</Link>
      </article>)}
    </div>
  </section>
}

function Register({ languages, add }: { languages: Language[]; add: (language: Language) => void }) {
  const navigate = useNavigate()
  const [error, setError] = useState('')
  return <section className="shell page form-page">
    <h1>Register a language</h1>
    <p className="muted my-4">Invent a language for this session. Use fictional examples and leave out personal details.</p>
    <form className="registration panel grid gap-4" autoComplete="off" onSubmit={event => {
      event.preventDefault()
      const form = new FormData(event.currentTarget)
      const name = String(form.get('name')).trim()
      const script = String(form.get('script')).trim()
      if (!name || !script) return setError('Enter a name and a writing script.')
      if (languages.some(item => item.name.toLowerCase() === name.toLowerCase())) return setError('Choose a different name.')
      const id = crypto.randomUUID()
      add({ name, script, id, lessons: [] })
      navigate('/languages/' + id)
    }}>
      <label>Language name<input name="name" required maxLength={60} placeholder="Fictional Brook" /></label>
      <label>Writing script<input name="script" required maxLength={40} defaultValue="Latin" /></label>
      {error && <p role="alert" className="error">{error}</p>}
      <button className="button primary">Register language</button>
    </form>
  </section>
}

function Teach({ language, kind, save, close }: {
  language: Language; kind: Kind; save: (language: Language) => void; close: () => void
}) {
  const grammar = kind === 'grammar'
  const [text, setText] = useState('')
  const [meaning, setMeaning] = useState('')
  const [review, setReview] = useState(false)
  const value = draft(text.trim(), grammar ? '' : meaning.trim(), language.script)
  if (grammar) value.explanation = meaning.trim()
  return <section className="panel mb-6">
    <h2>{review ? 'Review and Save' : info[kind].teach}</h2>
    {review ? <>
      <Summary value={value} kind={kind} />
      <div className="flex flex-wrap gap-3 mt-4">
        <button className="button primary" onClick={() => {
          save(confirm(language, kind, value))
          close()
        }}>Confirm and Save</button>
        <button className="button secondary" onClick={() => setReview(false)}>Edit</button>
        <button className="inline-link" onClick={close}>Cancel</button>
      </div>
    </> : <form className="registration grid gap-4 mt-4" autoComplete="off" onSubmit={event => {
      event.preventDefault()
      setReview(true)
    }}>
      <label>{grammar ? 'Rule title' : kind === 'vocabulary' ? 'Word' : 'Sentence'}
        <input required maxLength={200} value={text} onChange={event => setText(event.target.value)} />
      </label>
      <label>{grammar ? 'Explanation' : 'English meaning'}
        <textarea required rows={2} maxLength={500} value={meaning} onChange={event => setMeaning(event.target.value)} />
      </label>
      <div className="flex gap-3">
        <button className="button primary" disabled={!text.trim() || !meaning.trim()}>Review and Save</button>
        <button type="button" className="inline-link" onClick={close}>Cancel</button>
      </div>
    </form>}
  </section>
}

function Workspace({ language, save }: { language: Language; save: (language: Language) => void }) {
  const [kind, setKind] = useState<Kind>()
  const [query, setQuery] = useState('')
  const results = search(language, query)
  return <section className="shell page">
    <Link to="/languages" className="inline-link">← All languages</Link>
    <div className="page-heading mt-3">
      <div><h1>{language.name}</h1><p>{language.script} · {language.id === 'meadow' ? 'Fictional sample' : 'Temporary language'}</p></div>
      {language.id === 'meadow' && <a className="button secondary" download href="/fictional-meadow.zip">Download sample ZIP</a>}
    </div>
    <Counts language={language} />
    <div className="flex flex-wrap gap-3 my-6">
      {kinds.map(key => <button key={key} className="button primary" onClick={() => {
        setQuery('')
        setKind(key)
      }}>{info[key].teach}</button>)}
    </div>
    {kind && <Teach key={kind} language={language} kind={kind} save={save} close={() => setKind(undefined)} />}
    <label className="search"><input type="search" aria-label="Search knowledge" placeholder="Search knowledge" autoComplete="off"
      value={query} onChange={event => setQuery(event.target.value)} /></label>
    <div className="grid gap-4 md:grid-cols-2">
      {results.map(item => <article className="panel" key={item.id}>
        <div className="flex flex-wrap items-center gap-3 mb-4">
          <h3>{info[item.kind].label}</h3>
          <span className="status-badge status-self_confirmed">{item.origin}</span>
        </div>
        <Summary value={item.value} kind={item.kind} />
      </article>)}
    </div>
    {!results.length && <p role="status">{query ? 'No matching lessons.' : 'Choose a teaching form to add your first lesson.'}</p>}
  </section>
}

function LanguageRoute({ languages, save }: { languages: Language[]; save: (language: Language) => void }) {
  const { id } = useParams()
  const language = languages.find(item => item.id === id)
  return language ? <Workspace key={id} language={language} save={save} /> :
    <section className="shell page"><h2>This language is unavailable</h2>
      <p className="my-4">Temporary languages expire when you refresh or reset the demo.</p>
      <Link className="button primary" to="/languages">Explore languages</Link>
    </section>
}

function Demo() {
  const [languages, setLanguages] = useState(initialLanguages)
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const main = useRef<HTMLElement>(null)
  useEffect(() => {
    main.current?.focus({ preventScroll: true })
    window.scrollTo(0, 0)
  }, [pathname])
  function reset() {
    setLanguages(initialLanguages())
    navigate('/', { replace: true })
  }
  return <>
    <a href="#main-content" className="skip-link">Skip to content</a>
    <header className="topbar">
      <div className="shell header-inner">
        <Brand />
        <nav className="flex-wrap" aria-label="Main navigation">
          <NavLink to="/" end>Home</NavLink><NavLink to="/languages">Languages</NavLink>
          <NavLink to="/conversation">Conversation</NavLink><NavLink to="/integrate">Integration</NavLink>
        </nav>
      </div>
      <div className="demo-banner"><div className="shell flex items-center justify-between gap-3 py-2">
        <p><strong>Demo mode</strong> · Refreshing or resetting clears your changes.</p>
        <button className="button secondary shrink-0" onClick={reset}>Reset Demo</button>
      </div></div>
    </header>
    <main id="main-content" ref={main} tabIndex={-1}>
      <Routes>
        <Route path="/" element={<Home demo />} />
        <Route path="/languages" element={<Dashboard languages={languages} />} />
        <Route path="/languages/new" element={<Register languages={languages} add={language => setLanguages(current => [...current, language])} />} />
        <Route path="/languages/:id" element={<LanguageRoute languages={languages}
          save={language => setLanguages(current => current.map(item => item.id === language.id ? language : item))} />} />
        <Route path="/conversation" element={<Walkthrough />} />
        <Route path="/integrate" element={<Integration />} />
        <Route path="*" element={<section className="shell page"><h2>Page unavailable</h2><Link to="/">Return home</Link></section>} />
      </Routes>
    </main>
    <footer><div className="shell"><Brand /></div></footer>
  </>
}

createRoot(document.getElementById('root')!).render(<StrictMode><BrowserRouter><Demo /></BrowserRouter></StrictMode>)
