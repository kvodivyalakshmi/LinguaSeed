import { ArrowRight, BookOpen, MessagesSquare, Network } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { LanguageDashboard, LanguageDetails } from './Languages'
import { RegisterLanguage } from './RegisterLanguage'
import { Conversation } from './Conversation'
import { KnowledgeWorkspace } from './knowledge/Workspace'

function Brand() {
  return <Link to="/" className="brand">
    <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none">
      <path d="M16 25v-9m0 3C9 19 6 15 6 9c6 0 10 3 10 9m0-3c1-6 5-9 11-9 0 6-4 10-11 10M12 25h8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg></span>LinguaSeed <span className="brand-ai">AI</span>
  </Link>
}

const concepts = [
  { title: 'Teach', icon: MessagesSquare, copy: 'Share your language knowledge naturally through conversations and guided forms.' },
  { title: 'Learn', icon: BookOpen, copy: 'Build a language knowledge base with examples and rules validated by people who speak it.' },
  { title: 'Connect', icon: Network, copy: 'Make language knowledge available to AI applications through APIs and MCP.' },
]

function Home() {
  return <>
    <section className="shell hero">
      <div>
        <h1>Every language deserves a place <em>in AI.</em></h1>
        <p>LinguaSeed AI helps native speakers teach AI their languages, starting with a registry built for every language and writing system.</p>
        <div className="flex flex-wrap gap-3">
          <Link to="/languages?intent=teach" className="button primary">Start Teaching <ArrowRight size={18} /></Link>
          <Link to="/languages" className="button secondary">Explore Languages</Link>
        </div>
      </div>
      <img className="hero-art" src="/language-seed.png" width="1254" height="1254" alt="A seedling surrounded by connected speech bubbles and seeds" />
    </section>
    <section className="concepts"><div className="shell">
      <h2>How LinguaSeed works</h2>
      <p className="muted">Teach through conversation or use a guided form to add words, sentences and grammar rules.</p>
      <div className="grid gap-4 md:grid-cols-3 mt-8">
        {concepts.map(({ title, icon: Icon, copy }) => <article className="panel" key={title}>
          <Icon className="feature-icon" aria-hidden="true" /><h3>{title}</h3><p>{copy}</p>
        </article>)}
      </div>
    </div></section>
  </>
}

export function App() {
  const { pathname } = useLocation()
  const main = useRef<HTMLElement>(null)
  useEffect(() => {
    main.current?.focus({ preventScroll: true })
    window.scrollTo(0, 0)
  }, [pathname])

  return <>
    <a href="#main-content" className="skip-link">Skip to content</a>
    <header className="topbar"><div className="shell header-inner">
      <Brand />
      <nav aria-label="Main navigation"><NavLink to="/" end>Home</NavLink><NavLink to="/languages">Languages</NavLink></nav>
    </div></header>
    <main id="main-content" ref={main} tabIndex={-1}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/languages" element={<LanguageDashboard />} />
        <Route path="/languages/new" element={<RegisterLanguage />} />
        <Route path="/languages/:id" element={<LanguageDetails />} />
        <Route path="/languages/:id/conversation" element={<Conversation />} />
        <Route path="/languages/:id/teach" element={<KnowledgeWorkspace mode="choose" />} />
        <Route path="/languages/:id/teach/:kind" element={<KnowledgeWorkspace mode="teach" />} />
        <Route path="/languages/:id/knowledge/:kind" element={<KnowledgeWorkspace mode="browse" />} />
        <Route path="/languages/:id/knowledge/:kind/:entryId" element={<KnowledgeWorkspace mode="entry" />} />
        <Route path="/languages/:id/knowledge/:kind/:entryId/correct" element={<KnowledgeWorkspace mode="correct" />} />
        <Route path="*" element={<section className="shell page"><h1>Page not found</h1><Link to="/languages">Explore languages</Link></section>} />
      </Routes>
    </main>
    <footer><div className="shell"><Brand /></div></footer>
  </>
}
