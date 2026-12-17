import {
  ArrowLeft, ArrowRight, BookOpen, Braces, FileText, Globe2, Languages as Translation,
  MapPin, MessageCircle, Plus, Search, Sprout,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useLocation, useParams, useSearchParams } from 'react-router-dom'
import { Language, registry } from './api'

function useRegistryResource<T>(key: string, load: (key: string) => Promise<T>) {
  const [result, setResult] = useState<{ key: string; data?: T; error?: string }>()
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let current = true
    load(key).then(
      (data) => { if (current) setResult({ key, data }) },
      (error: Error) => { if (current) setResult({ key, error: error.message }) },
    )
    return () => { current = false }
  }, [key, load, attempt])
  return {
    ...(result?.key === key ? result : undefined),
    retry: () => { setResult(undefined); setAttempt((count) => count + 1) },
  }
}

function LoadError({ message, retry }: { message: string; retry: () => void }) {
  return <div className="panel"><p role="alert">{message}</p><button className="button secondary mt-4" onClick={retry}>Try again</button></div>
}

function ScriptTags({ scripts }: { scripts: string[] }) {
  return <ul className="tags" aria-label="Writing scripts">
    {scripts.map((script) => <li key={script}>{script}</li>)}
  </ul>
}

function Counts({ language }: { language: Language }) {
  return <dl className="counts">
    <div><dt>Vocabulary</dt><dd>{language.vocabulary_count}</dd></div>
    <div><dt>Sentences</dt><dd>{language.sentence_count}</dd></div>
    <div><dt>Grammar rules</dt><dd>{language.grammar_rule_count}</dd></div>
  </dl>
}

export function LanguageDashboard() {
  const [query, setQuery] = useState('')
  const [params] = useSearchParams()
  const { data, error, retry } = useRegistryResource('registry', registry.list)
  const term = query.trim().normalize('NFKC').toLowerCase()
  const matches = data?.filter((language) =>
    [language.name, language.native_name, language.country, language.region, language.code, ...language.scripts]
      .some((value) => value?.normalize('NFKC').toLowerCase().includes(term)),
  )

  return <section className="shell page">
    <div className="page-heading">
      <div><h1>Language registry</h1>
        {params.get('intent') === 'teach' && <p>Choose or register a language to get ready to teach. Teaching tools are coming soon.</p>}
        {data && <p>{data.length} registered {data.length === 1 ? 'language' : 'languages'}</p>}
      </div>
      <Link className="button primary" to="/languages/new"><Plus size={18} /> Add New Language</Link>
    </div>
    <label className="search"><Search size={19} aria-hidden="true" />
      <span className="sr-only">Search languages</span>
      <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search languages" />
    </label>
    {error && <LoadError message={error} retry={retry} />}
    {!error && !data && <p role="status">Loading languages…</p>}
    {data?.length === 0 && <div className="panel empty"><Sprout aria-hidden="true" />
      <h2>No languages registered yet</h2><p>Add the first language to the registry.</p>
      <Link className="button secondary mt-4" to="/languages/new">Register a language <ArrowRight size={17} /></Link>
    </div>}
    {!!data?.length && matches?.length === 0 && <p role="status">No languages match your search.</p>}
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {matches?.map((language) => <article key={language.id} className="panel language-card">
        <Globe2 className="feature-icon" aria-hidden="true" /><h2>{language.name}</h2>
        {language.native_name && <p>{language.native_name}</p>}
        {(language.country || language.region) && <p className="location"><MapPin size={16} aria-hidden="true" /> {[language.region, language.country].filter(Boolean).join(', ')}</p>}
        <ScriptTags scripts={language.scripts} />
        <Counts language={language} />
        <Link className="inline-link" to={'/languages/' + language.id} aria-label={`View Language: ${language.name}`}>View Language <ArrowRight size={17} /></Link>
      </article>)}
    </div>
  </section>
}

const features = [
  ['Teach through Conversation', MessageCircle], ['Teach through Forms', FileText],
  ['Vocabulary', BookOpen], ['Sentences', FileText], ['Grammar Rules', Braces],
  ['Translation Playground', Translation],
] as const

export function LanguageDetails() {
  const { id = '' } = useParams()
  const { state } = useLocation()
  const { data, error, retry } = useRegistryResource(id, registry.get)
  return <section className="shell page">
    <Link to="/languages" className="inline-link mb-6"><ArrowLeft size={16} /> Language registry</Link>
    {error && <LoadError message={error} retry={retry} />}
    {!error && !data && <p role="status">Loading language…</p>}
    {data && <>
      {state?.registered && <p role="status" className="success">Language registered successfully.</p>}
      <div className="panel details">
        <Globe2 className="feature-icon" aria-hidden="true" /><h1>{data.name}</h1>
        {data.native_name && <p className="native-name">{data.native_name}</p>}
        {data.description && <p className="description">{data.description}</p>}
        <ScriptTags scripts={data.scripts} />
        <dl className="metadata">
          {data.code && <div><dt>Language code</dt><dd>{data.code}</dd></div>}
          {data.country && <div><dt>Country</dt><dd>{data.country}</dd></div>}
          {data.region && <div><dt>Region</dt><dd>{data.region}</dd></div>}
          <div><dt>Registered</dt><dd><time dateTime={data.created_at}>{new Date(data.created_at).toLocaleDateString()}</time></dd></div>
          <div><dt>Last updated</dt><dd><time dateTime={data.updated_at}>{new Date(data.updated_at).toLocaleDateString()}</time></dd></div>
        </dl>
        <Counts language={data} />
      </div>
      <h2 className="mt-10 mb-4">Teaching and learning</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{features.map(([title, Icon]) =>
        <article className="panel future" key={title}><Icon aria-hidden="true" size={21} /><h3>{title}</h3><span>Coming Soon</span></article>
      )}</div>
    </>}
  </section>
}
