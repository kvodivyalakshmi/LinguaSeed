import { ArrowRight, BookOpen, MessagesSquare, Network, Languages, Sprout, Download } from 'lucide-react'
import { Link } from 'react-router-dom'

export function Brand() {
  return <Link to="/" className="brand">
    <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none">
      <path d="M16 25v-9m0 3C9 19 6 15 6 9c6 0 10 3 10 9m0-3c1-6 5-9 11-9 0 6-4 10-11 10M12 25h8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg></span>LinguaSeed <span className="brand-ai">AI</span>
  </Link>
}

const concepts = [
  { title: 'Teach', icon: MessagesSquare, copy: 'Share words and sentences in conversation with AI, use a form or import a dataset. Speakers review each lesson.' },
  { title: 'Discover', icon: Sprout, copy: 'Compare confirmed sentences to spot recurring grammar patterns. Edit and confirm the rules that fit.' },
  { title: 'Translate', icon: Languages, copy: 'Ask the playground for a translation, an explanation or a new sentence. Check the sources behind each answer.' },
  { title: 'Export', icon: Download, copy: 'Keep your confirmed knowledge in a portable language pack.', guide: 'docs/language-pack-specification.md' },
  { title: 'Connect', icon: Network, copy: 'Use a language pack in another application through the Model Context Protocol (MCP).', guide: 'integrations/mcp-server' },
]

export const repository = 'https://github.com/kvodivyalakshmi/LinguaSeed'

export function Home({ demo = false }: { demo?: boolean }) {
  return <>
    <section className="shell hero">
      <div>
        <h1>Every language deserves a place <em>in AI.</em></h1>
        <p>{demo
          ? 'Speakers teach words, sentences and grammar. They check each lesson before other apps can use it. Try it with an invented language in your browser.'
          : 'Native speakers teach AI their languages and decide what to keep. Build a collection of trusted lessons, explore translations and share a language pack with other apps.'}</p>
        {demo ? <div className="flex flex-wrap gap-3">
          <Link to="/languages/new" className="button primary">Try Interactive Demo <ArrowRight size={18} /></Link>
          <Link to="/languages/meadow" className="button secondary">Explore Sample Language</Link>
          <a className="inline-link mr-3" href={repository}>View GitHub</a>
          <a className="inline-link" href={repository + '#windows-command-prompt'}>Run Full Application</a>
        </div> : <div className="flex flex-wrap gap-3">
          <Link to="/languages?intent=teach" className="button primary">Start Teaching <ArrowRight size={18} /></Link>
          <Link to="/languages" className="button secondary">Explore Languages</Link>
        </div>}
      </div>
      <img className="hero-art" src="/language-seed.png" width="1254" height="1254" alt="A seedling surrounded by connected speech bubbles and seeds" />
    </section>
    <section className="concepts"><div className="shell">
      {demo ? <>
        <h2>Teach → Confirm → Export → Integrate</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 mt-6">
          <Link className="panel" to="/conversation"><MessagesSquare className="feature-icon" /><h3>Teach</h3><p>Try a guided conversation with a fictional learner.</p></Link>
          <Link className="panel" to="/languages"><BookOpen className="feature-icon" /><h3>Confirm</h3><p>Review a draft and save it to your language.</p></Link>
          <a className="panel" download href="/fictional-meadow.zip"><ArrowRight className="feature-icon" /><h3>Export</h3><p>Download the Fictional Meadow ZIP.</p></a>
          <Link className="panel" to="/integrate"><Network className="feature-icon" /><h3>Integrate</h3><p>See how an assistant looks up a word using MCP.</p></Link>
        </div>
      </> : <>
      <h2>Teach → Discover → Translate → Export → Connect</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5 mt-8">
        {concepts.map(({ title, icon: Icon, copy, guide }) => <article className="panel" key={title}>
          <Icon className="feature-icon" aria-hidden="true" /><h3>{title}</h3><p>{copy}</p>
          {guide && <a className="inline-link mt-3" href={repository + '/tree/main/' + guide}>{title === 'Export' ? 'Pack format' : 'MCP setup'} <ArrowRight size={16} /></a>}
        </article>)}
      </div>
      </>}
    </div></section>
  </>
}
