import { BookOpen } from 'lucide-react'
import { Content, formLabels, Kind, Revision, Status, statusLabels } from './api'

export const grammaticalLabels: Record<string, string> = {
  speaker_gender: 'Gender of the person speaking',
  subject_gender: 'Gender of the person being described',
  person: 'Who the sentence is about',
  number: 'One or more than one',
  tense: 'When it happens',
  aspect: 'How the action unfolds',
  sentence_type: 'Sentence type',
}

export function StatusBadge({ status }: { status: Status }) {
  return <span className={'status-badge status-' + status}>{statusLabels[status]}</span>
}

export function Summary({ value, kind, conversation }: { value: Content | Revision; kind: Kind; conversation?: boolean }) {
  const details = [
    [kind === 'vocabulary' ? 'Part of speech' : 'Category', value.category],
    ['Pronunciation or transliteration', value.pronunciation], ['Context', value.context],
    ['Formality or usage', value.formality], ['Dialect or region', value.dialect],
    ['Explanation', value.explanation], ['Pattern', value.pattern], ['Exceptions', value.exceptions],
    ['Notes', value.notes],
  ].filter(([, detail]) => Boolean(detail))

  return <div className="knowledge-summary">
    <p className="knowledge-text">{value.text}</p>
    <dl className="metadata">
      <div><dt>Writing script</dt><dd>{value.script}</dd></div>
      {value.meaning && <div><dt>Meaning ({value.meaning_language})</dt><dd>{value.meaning}</dd></div>}
      {details.map(([label, detail]) => <div key={label}><dt>{label}</dt><dd>{detail}</dd></div>)}
      {Object.entries(value.attributes).map(([key, detail]) =>
        <div key={key}><dt>{grammaticalLabels[key] || key.replaceAll('_', ' ')}</dt><dd>{detail}</dd></div>
      )}
    </dl>
    {value.additional_meanings.length > 0 && <div><h3>Additional meanings</h3>
      <ul className="knowledge-list">{value.additional_meanings.map((meaning, index) => <li key={index}>{meaning}</li>)}</ul>
    </div>}
    {value.variants.length > 0 && <div><h3>Alternative forms</h3>
      <ul className="knowledge-list">{value.variants.map((variant, index) =>
        <li key={index}>{variant.text} <span className="muted">({formLabels[variant.kind]}{variant.script && ', ' + variant.script})</span>
          {variant.meaning && <p>{variant.meaning}</p>}
        </li>
      )}</ul>
    </div>}
    {value.examples.length > 0 && <div><h3>Examples</h3>
      <ul className="knowledge-list">{value.examples.map((example, index) =>
        <li key={index}>{example.text}{example.script && <span className="muted"> ({example.script})</span>}<p>{example.meaning}</p></li>
      )}</ul>
    </div>}
    <div className="knowledge-source">
      <h3><BookOpen size={17} aria-hidden="true" /> Source</h3>
      <p>{conversation ? 'Conversation' : 'source_type' in value.source ? String(value.source.source_type).replaceAll('_', ' ') : value.source.licence ? 'Language pack' : 'Manual form'}
        {value.source.source_name && ' · ' + value.source.source_name}
      </p>
      {'source_type' in value.source && value.source.source_type === 'language_pack' &&
        <p>Pack {value.source.import_batch_ref} · Version {value.source.dataset_version}</p>}
      {value.source.licence && <p>Licence {value.source.licence}</p>}
      {value.source.contributor_ref && <p>Personal reference {value.source.contributor_ref}</p>}
      {value.source.source_url && <p><a className="inline-link" href={value.source.source_url}>Source reference</a></p>}
    </div>
  </div>
}
