import { Brand, Home } from './Home'
import { useEffect, useRef } from 'react'
import { Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { LanguageDashboard, LanguageDetails } from './Languages'
import { RegisterLanguage } from './RegisterLanguage'
import { Conversation } from './Conversation'
import { KnowledgeWorkspace } from './knowledge/Workspace'
import { hosted } from './api'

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
    </div>{hosted && <div className="bg-[#e3ebdd] py-3"><div className="shell">
      <strong>Temporary workspace.</strong> Your session expires after one hour or when the service restarts.
      Export your confirmed lessons before leaving. Use only material you have permission to share.
    </div></div>}</header>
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
