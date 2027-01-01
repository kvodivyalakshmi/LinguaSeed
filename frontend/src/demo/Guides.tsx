import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowDown, BookOpen, Network } from 'lucide-react'
import { repository } from '../Home'
import { confirm, draft, search, type Language } from './memory'
import sample from './sample.json'

const start: Language = { id: 'brook', name: 'Fictional Brook', script: 'Latin', lessons: [] }
const word = draft('lumi', 'light', start.script)
const correction = draft('lumi', 'daylight', start.script)

export function Walkthrough() {
  const [step, setStep] = useState(0)
  const [language, setLanguage] = useState(start)
  const saved = search(language, 'lumi')[0]
  const actions = [
    'Teach this word', 'Confirm and Save', 'Ask what lumi means', 'Correct the meaning',
    'Confirm correction', 'Look up lumi again', 'Restart walkthrough',
  ]
  function advance() {
    if (step === 1) setLanguage(confirm(language, 'vocabulary', word))
    if (step === 4) setLanguage(confirm(language, 'vocabulary', correction, saved.id))
    if (step === 6) {
      setLanguage(start)
      setStep(0)
    } else setStep(step + 1)
  }
  return <section className="shell page form-page">
    <h1>Teach through conversation</h1>
    <p className="my-4 muted">Scripted walkthrough · Fictional Brook. The learner follows a fixed script here. The full local app supports live Groq-powered conversations.</p>
    <div className="panel grid gap-4">
      <div aria-live="polite" className="grid gap-3">
        <p className="bubble"><strong>You</strong> In my language, lumi means light.</p>
        {step >= 1 && <div className="draft">
          <h3>Extracted draft</h3>
          <p>{word.text} · {word.meaning}</p>
          <p>{step === 1 ? 'Waiting for your confirmation' : 'Confirmed'}</p>
        </div>}
        {step >= 3 && <>
          <p className="bubble"><strong>You</strong> What does lumi mean?</p>
          <p><strong>Learner</strong> Your confirmed lesson says lumi means {step === 3 ? saved.value.meaning : word.meaning}.</p>
        </>}
        {step >= 4 && <>
          <p className="bubble"><strong>You</strong> I meant daylight specifically.</p>
          <div className="draft">
            <h3>Review correction</h3>
            <p>{correction.text} · {word.meaning} → {correction.meaning}</p>
            <p>{step === 4 ? 'Waiting for your confirmation' : 'Correction confirmed'}</p>
          </div>
        </>}
        {step === 6 && <p><strong>Learner</strong> Your updated lesson says {saved.value.text} means {saved.value.meaning}.</p>}
      </div>
      <p className="muted">Confirmed words in this walkthrough <strong>{language.lessons.length}</strong></p>
      <button className="button primary" onClick={advance}>{actions[step]}</button>
      <Link to="/languages/new" className="inline-link">Teach your own fictional language →</Link>
    </div>
  </section>
}

const { manifest, vocabulary, sentences, grammar } = sample
const tools = [
  ['get_language_info', '{}', manifest.language.name + ' · ' + manifest.language.scripts.join(', ')],
  ['lookup_word', '{ "word": "tree" }', vocabulary[0].text + ' · ' + vocabulary[0].id],
  ['translate_sentence', '{ "sentence": "I see the tree" }', sentences[0].text + ' · ' + sentences[0].id],
  ['search_knowledge', '{ "query": "sky" }', vocabulary[1].text + ' · ' + vocabulary[1].id],
  ['get_grammar_rules', '{}', grammar[0].pattern + ' · ' + grammar[0].id],
  ['get_examples', '{ "word": "tree" }', vocabulary[0].examples![0].text + ' · ' + vocabulary[0].id],
]

export function Integration() {
  const [index, setIndex] = useState(1)
  const [tool, args, result] = tools[index]
  return <section className="shell page form-page">
    <h1>Take a language to another app</h1>
    <div className="panel my-6">
      <BookOpen className="feature-icon" />
      <h2>Fictional Meadow ZIP</h2>
      <p>Independent apps can check the manifest and checksums, then read the lessons as JSON. The local playground and MCP server both open this ZIP directly.</p>
      <p className="my-3">The download contains only the original fictional sample. Your changes stay in this tab.</p>
      <a className="button primary" download href="/fictional-meadow.zip">Download sample ZIP</a>
    </div>
    <div className="panel">
      <Network className="feature-icon" />
      <h2>Model Context Protocol (MCP)</h2>
      <p>Simulated tool calls · Choose a tool to see a sample request and result. Live MCP runs locally with the full setup.</p>
      <label className="registration block my-4">Tool
        <select value={index} onChange={event => setIndex(Number(event.target.value))}>
          {tools.map(([name], i) => <option value={i} key={name}>{name}</option>)}
        </select>
      </label>
      <div className="draft"><h3>Assistant request</h3><code>{tool}({args})</code></div>
      <ArrowDown className="mx-auto my-3" aria-hidden="true" />
      <div className="draft" aria-live="polite">
        <h3>Pack result · v{manifest.version}</h3><p>{result}</p>
      </div>
      <a className="inline-link mt-4" href={repository + '/tree/main/integrations/mcp-server'}>GitHub integration guide →</a>
    </div>
  </section>
}
