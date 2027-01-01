import { ArrowLeft } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { registry } from '../api'
import { LoadError, useRegistryResource } from '../Languages'
import { Dataset } from './Dataset'
import { Discovery } from './Discovery'
import { Playground } from './Playground'
import './tools.css'

const tools = {
  playground: ['Translation Playground', Playground],
  datasets: ['Import Dataset', Dataset],
  discovery: ['AI Grammar Discovery', Discovery],
} as const

export function Tools({ tool }: { tool: keyof typeof tools }) {
  const { id = '' } = useParams()
  const { data, error, retry } = useRegistryResource(id, registry.get)
  const [title, Tool] = tools[tool]
  return <section className="shell page tools">
    <Link to={'/languages/' + id} className="inline-link mb-5"><ArrowLeft size={17} /> Language dashboard</Link>
    <h1>{title}</h1>
    {error && <LoadError message={error} retry={retry} />}
    {!data && !error && <p role="status">Loading language…</p>}
    {data && <>
      <p className="muted mt-2 mb-6">{data.name} · {data.scripts.join(', ')}</p>
      <Tool key={id} language={data} />
    </>}
  </section>
}
