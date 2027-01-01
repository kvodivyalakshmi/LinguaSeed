import { ArrowLeft, Check, Plus, X } from 'lucide-react'
import { FormEvent, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { hosted, Language } from '../api'
import { Content, Entry, FormKind, formLabels, info, Kind, knowledge, knowledgePath, Source } from './api'
import { grammaticalLabels, Summary } from './Summary'

const partsOfSpeech = ['Noun', 'Verb', 'Pronoun', 'Adjective', 'Adverb', 'Preposition', 'Postposition', 'Conjunction', 'Interjection', 'Other']
const grammarCategories = ['Word order', 'Gender', 'Tense', 'Pronouns', 'Singular and plural', 'Prefixes', 'Suffixes', 'Location expressions', 'Questions', 'Negation', 'Formal and informal speech', 'Other']
const sentenceCategories = ['Greeting', 'Request', 'Question', 'Statement', 'Everyday conversation', 'Other']
const suggestions: Record<string, string[]> = {
  speaker_gender: ['Female', 'Male', 'Nonbinary', 'Varies'], subject_gender: ['Female', 'Male', 'Varies'],
  person: ['I or we', 'You', 'Someone else'], number: ['Singular', 'Plural'],
  tense: ['Past', 'Present', 'Future'], aspect: ['Ongoing', 'Completed', 'Habitual'],
  sentence_type: ['Statement', 'Question', 'Request', 'Exclamation'],
}

type FieldProps = {
  label: string; value?: string | null; change: (value: string) => void
  required?: boolean; long?: boolean; choices?: string[]; id?: string; url?: boolean
}

function Field({ label, value, change, required, long, choices, id, url }: FieldProps) {
  return <label>{label}{required && <span className="field-note"> (required)</span>}
    {long
      ? <textarea rows={3} value={value ?? ''} onChange={(event) => change(event.target.value)} required={required} maxLength={2000} />
      : <input value={value ?? ''} onChange={(event) => change(event.target.value)} required={required}
          type={url ? 'url' : 'text'} list={choices && id} maxLength={url ? 2083 : 120} />}
    {choices && <datalist id={id}>{choices.map((choice) => <option key={choice} value={choice} />)}</datalist>}
  </label>
}

function ScriptSelect({ label, value, change, scripts, required }: {
  label: string; value: string; change: (value: string) => void; scripts: string[]; required?: boolean
}) {
  return <label>{label}<select value={value} onChange={(event) => change(event.target.value)} required={required}>
    <option value="">{required ? 'Choose a writing script' : 'Same as main writing script'}</option>
    {scripts.map((script) => <option key={script}>{script}</option>)}
  </select></label>
}

function blank(language: Language): Content {
  let previous = ''
  if (!hosted) {
    try { previous = localStorage.getItem('linguaseed.script.' + language.id) ?? '' } catch { /* Storage may be disabled. */ }
  }
  return {
    text: '', script: language.scripts.includes(previous) ? previous : (language.scripts.length === 1 ? language.scripts[0] : ''),
    meaning_language: 'English', additional_meanings: [], variants: [], examples: [], attributes: {}, source: {},
  }
}

function initialContent(language: Language, entry?: Entry): Content {
  if (!entry) return blank(language)
  const { id, number, status, confirmed_at, superseded_from_status, created_at, previous_revision_id, correction_reason, source, ...content } = entry.revision
  const { source_name, source_url, contributor_ref, licence } = source
  return { ...content, source: { source_name, source_url, contributor_ref, licence } }
}

function clean(value: Content): Content {
  const {
    meaning, category, pronunciation, context, formality, dialect, explanation, pattern, exceptions, notes, ...base
  } = value
  const optional = Object.fromEntries(Object.entries({
    meaning, category, pronunciation, context, formality, dialect, explanation, pattern, exceptions, notes,
  }).filter(([, text]) => text?.trim()))
  return {
    ...base, ...optional, meaning_language: base.meaning_language.trim() || "English",
    source: Object.fromEntries(Object.entries(value.source).filter(([, text]) => text?.trim())),
    variants: value.variants.map((variant) => ({ ...variant, script: variant.script || undefined, meaning: variant.meaning?.trim() ? variant.meaning : undefined })),
    examples: value.examples.map((example) => ({ ...example, script: example.script || undefined })),
    attributes: Object.fromEntries(Object.entries(value.attributes).filter(([, text]) => text.trim())),
  }
}

type ConversationReview = {
  content: Content
  busy: boolean
  confirm: (content: Content) => void
  onReview: (content: Content | null) => void
  multiple: boolean
  cancel: () => void
}

export function TeachingForm({ language, kind, entry, conversation }: {
  language: Language; kind: Kind; entry?: Entry; conversation?: ConversationReview
}) {
  const [value, setValue] = useState(() => conversation?.content ?? initialContent(language, entry))
  const [customAttributes, setCustomAttributes] = useState(() =>
    Object.keys(value.attributes).filter((key) => !Object.hasOwn(grammaticalLabels, key)).map((key) => ({
      key, value: value.attributes[key] ?? '',
    })),
  )
  const [reason, setReason] = useState('')
  const [review, setReview] = useState<Content | undefined>(conversation?.content)
  const [saved, setSaved] = useState<Entry>()
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const submitting = useRef(false)
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    if (review || saved) heading.current?.focus({ preventScroll: Boolean(conversation) })
  }, [review, saved, conversation?.content])
  const path = knowledgePath(language.id, kind)
  const cancel = entry ? path + '/' + entry.id : '/languages/' + language.id + '/teach'
  const grammar = kind === 'grammar'
  const categories = grammar ? grammarCategories : kind === 'vocabulary' ? partsOfSpeech : sentenceCategories
  const attributes = Object.entries(grammaticalLabels)

  function update<Key extends keyof Content>(key: Key, next: Content[Key]) {
    setValue((current) => ({ ...current, [key]: next }))
  }

  function updateRow<Key extends 'variants' | 'examples' | 'additional_meanings'>(key: Key, index: number, row: Content[Key][number]) {
    update(key, value[key].map((item, position) => position === index ? row : item) as Content[Key])
  }

  function remove(key: 'variants' | 'examples' | 'additional_meanings', index: number) {
    const remaining = value[key].filter((_, position) => position !== index)
    setValue((current) => ({ ...current, [key]: remaining }))
  }

  function preview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    const extra = customAttributes.map(({ key, value }) => [key.trim(), value.trim()] as const)
    if (extra.some(([key, value]) => !key || !value)) {
      return setError('Enter both a name and a value for each custom attribute, or remove the empty row.')
    }
    const keys = [...attributes.map(([key]) => key), ...extra.map(([key]) => key)]
    if (new Set(keys.map((key) => key.normalize('NFKC').toLowerCase())).size !== keys.length) {
      return setError('Use each grammatical attribute name only once.')
    }
    const payload = clean({ ...value, attributes: {
      ...Object.fromEntries(attributes.map(([key]) => [key, value.attributes[key] ?? ''])),
      ...Object.fromEntries(extra),
    } })
    if (!payload.text.trim() || (grammar ? !payload.explanation?.trim() : !payload.meaning?.trim())) {
      return setError(grammar ? 'Enter a title and a simple explanation.' : 'Enter both the language text and its meaning.')
    }
    if (payload.variants.some((row) => !row.text.trim())
      || payload.additional_meanings.some((text) => !text.trim())
      || payload.examples.some((row) => !row.text.trim() || !row.meaning.trim())) {
      return setError('Complete each alternative, meaning, or example, or remove its empty row.')
    }
    if (payload.variants.some((row) => row.kind === 'transliteration' && (!row.script || row.script === payload.script))) {
      return setError('Choose a different writing script for each transliteration.')
    }
    if (payload.variants.some((row) => row.kind === 'spelling' && row.script && row.script !== payload.script)) {
      return setError('Keep alternative spellings in the main writing script.')
    }
    setReview(payload)
    conversation?.onReview(payload)
  }

  async function save() {
    if (!review || submitting.current) return
    if (conversation) return conversation.confirm(review)
    submitting.current = true
    setSaving(true)
    setError('')
    try {
      const saved = await knowledge.save(entry ? path + '/' + entry.id : path, review, entry && {
        expected_revision: entry.revision.number,
        correction_reason: reason.trim() ? reason : undefined,
      })
      if (!hosted) {
        try { localStorage.setItem('linguaseed.script.' + language.id, review.script) } catch { /* Storage may be disabled. */ }
      }
      setSaved(saved)
    } catch (failure) {
      setError((failure as Error).message)
    } finally {
      submitting.current = false
      setSaving(false)
    }
  }

  if (saved) return <section className="panel teaching-panel">
    <h2 ref={heading} tabIndex={-1}>Contribution saved</h2>
    <p className="success mt-4" role="status">{kind === 'vocabulary' ? 'Word' : kind === 'sentences' ? 'Sentence' : 'Grammar rule'} saved successfully. It is now available in your knowledge base.</p>
    <div className="flex flex-wrap gap-3 mt-4">
      <Link className="button primary" to={'/languages/' + language.id + '/teach'}>Teach Another</Link>
      <Link className="button secondary" to={path}>My Knowledge Base</Link>
      <Link className="inline-link" to={path + '/' + saved.id}>View saved entry</Link>
    </div>
  </section>

  if (review) return <section className="panel teaching-panel">
    {!conversation?.multiple && <h2 ref={heading} tabIndex={-1}>Review and Save</h2>}
    {!conversation?.multiple && <p className="muted mb-5">{conversation ? 'Check my notes before saving them to your knowledge base.' : 'Check what you entered. When you confirm, it is ready to use in your personal knowledge base.'}</p>}
    <Summary value={review} kind={kind} conversation={Boolean(conversation)} />
    {reason.trim() && <p className="mt-3">Correction reason: {reason}</p>}
    {error && <p className="error mt-4" role="alert">{error}</p>}
    <div className="flex flex-wrap gap-3 mt-5">
      <button className="button primary" type="button" disabled={saving || conversation?.busy} onClick={save}><Check size={17} />{saving || conversation?.busy ? 'Saving…' : conversation?.multiple ? 'Confirm individually' : 'Confirm and Save'}</button>
      <button className="button secondary" type="button" disabled={saving || conversation?.busy} onClick={() => { setReview(undefined); conversation?.onReview(null); setError('') }}>Edit</button>
      {conversation ? <button type="button" className="inline-link" disabled={conversation.busy} onClick={conversation.cancel}>Cancel</button>
        : !saving && <Link className="inline-link" to={cancel}>Cancel</Link>}
    </div>
  </section>

  const fields = [
    ['category', kind === 'vocabulary' ? 'Part of speech' : 'Sentence category'],
    ['pronunciation', 'Pronunciation or transliteration'],
    ['context', 'When would you normally use this?'],
    ['formality', 'Formality or usage context'], ['dialect', 'Dialect or regional variation'],
    ['explanation', 'Optional explanation'],
    ['pattern', 'Pattern you notice'], ['exceptions', 'Exceptions'], ['notes', 'Notes'],
  ] as const

  return <form className="panel registration teaching-panel grid gap-5" onSubmit={preview}>
    {grammar ? <>
      <Field label="Rule title" value={value.text} change={(text) => update('text', text)} required />
      <Field label="English pattern (optional)" value={value.meaning} change={text => update('meaning', text)} />
      <Field label="Rule category" value={value.category} change={(text) => update('category', text)} choices={grammarCategories} id="rule-categories" required />
      <Field label="Explain the rule in everyday language" value={value.explanation} change={(text) => update('explanation', text)} required long />
    </> : <>
      <Field label={kind === 'vocabulary' ? `How do you say this in ${language.name}?` : `Sentence in ${language.name}`}
        value={value.text} change={(text) => update('text', text)} required long={kind === 'sentences'} />
      <Field label={kind === 'vocabulary' ? `What does this word mean in ${value.meaning_language || 'English'}?` : `${value.meaning_language || 'English'} sentence`}
        value={value.meaning} change={(text) => update('meaning', text)} required long={kind === 'sentences'} />
    </>}
    <ScriptSelect label="Writing script (required)" value={value.script} change={(script) => update('script', script)} scripts={language.scripts} required />
    <p className="muted">Choose the script you actually used. You can teach in any writing script registered for {language.name}.</p>

    <details className="teaching-options"><summary>Alternative forms and examples</summary>
      <div className="grid gap-4 mt-4">
        {kind === 'vocabulary' && <>
          <h3>Additional meanings</h3>
          {value.additional_meanings.map((meaning, index) => <div className="teaching-row" key={index}>
            <Field label={`Meaning ${index + 2}`} value={meaning} change={(text) => updateRow('additional_meanings', index, text)} />
            <button type="button" className="button secondary" aria-label={`Remove meaning ${index + 2}`} onClick={() => remove('additional_meanings', index)}><X size={16} /></button>
          </div>)}
          <button className="button secondary justify-self-start" type="button" disabled={value.additional_meanings.length >= 20} onClick={() => update('additional_meanings', [...value.additional_meanings, ''])}><Plus size={16} /> Add another meaning</button>
        </>}
        <h3>{kind === 'vocabulary' ? 'Is there another way to spell this?' : 'Alternative expressions and spellings'}</h3>
        <p className="muted">A transliteration changes the writing script. An alternative expression changes the wording.</p>
        {value.variants.map((variant, index) => <fieldset className="teaching-group" key={index}>
          <legend>Alternative {index + 1}</legend>
          <label>Type of alternative<select value={variant.kind} onChange={(event) => updateRow('variants', index, { ...variant, kind: event.target.value as FormKind })}>
            {Object.entries(formLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select></label>
          <Field label="Alternative text" value={variant.text} change={(text) => updateRow('variants', index, { ...variant, text })} long />
          <ScriptSelect label="Alternative script" value={variant.script ?? ''} change={(script) => updateRow('variants', index, { ...variant, script })} scripts={language.scripts} />
          <Field label="Meaning or nuance (optional)" value={variant.meaning} change={(meaning) => updateRow('variants', index, { ...variant, meaning })} long />
          <button type="button" className="inline-link" onClick={() => remove('variants', index)}><X size={16} /> Remove alternative {index + 1}</button>
        </fieldset>)}
        <button className="button secondary justify-self-start" type="button" disabled={value.variants.length >= 20} onClick={() => update('variants', [...value.variants, { kind: kind === 'vocabulary' ? 'spelling' : 'expression', text: '' }])}><Plus size={16} /> Add alternative form</button>
        <h3>Examples in use</h3>
        {value.examples.map((example, index) => <fieldset className="teaching-group" key={index}>
          <legend>Example {index + 1}</legend>
          <Field label={`Example in ${language.name}`} value={example.text} change={(text) => updateRow('examples', index, { ...example, text })} long />
          <Field label={`Example meaning in ${value.meaning_language || 'English'}`} value={example.meaning} change={(meaning) => updateRow('examples', index, { ...example, meaning })} long />
          <ScriptSelect label="Example script" value={example.script ?? ''} change={(script) => updateRow('examples', index, { ...example, script })} scripts={language.scripts} />
          <button type="button" className="inline-link" onClick={() => remove('examples', index)}><X size={16} /> Remove example {index + 1}</button>
        </fieldset>)}
        <button className="button secondary justify-self-start" type="button" disabled={value.examples.length >= 20} onClick={() => update('examples', [...value.examples, { text: '', meaning: '' }])}><Plus size={16} /> Add example</button>
      </div>
    </details>
    <details className="teaching-options"><summary>More about how it is used</summary>
      <div className="grid gap-4 mt-4">
        <Field label="Meaning language" value={value.meaning_language} change={(text) => update('meaning_language', text)} />
        {fields.filter(([key]) => grammar
          ? !['category', 'pronunciation', 'explanation', 'dialect'].includes(key)
          : !['pattern', 'exceptions'].includes(key) && (kind === 'sentences' || key !== 'explanation'))
          .map(([key, label]) => <Field key={key} label={label} value={value[key]} change={(text) => update(key, text)}
            choices={key === 'category' ? categories : undefined} id={key === 'category' ? 'entry-categories' : undefined}
            long={!['category', 'formality', 'dialect'].includes(key)} />)}
        {(kind === 'sentences' || conversation) && <><h3>Optional grammar clues</h3>
          <p className="muted">The speaker and the person they describe can be different people. Answer only what you know.</p>
          <div className="grid gap-4 sm:grid-cols-2">{attributes.map(([key, label]) =>
            <Field key={key} label={label} value={value.attributes[key]} choices={suggestions[key]} id={'attribute-' + key}
              change={(text) => update('attributes', { ...value.attributes, [key]: text })} />
          )}</div>
        </>}
        {customAttributes.map((item, index) => <fieldset className="teaching-group" key={index}>
          <legend>Custom attribute {index + 1}</legend>
          <Field label="Attribute name" value={item.key} change={(key) => setCustomAttributes(customAttributes.map((row, i) => i === index ? { ...row, key } : row))} />
          <Field label="Attribute value" value={item.value} change={(value) => setCustomAttributes(customAttributes.map((row, i) => i === index ? { ...row, value } : row))} />
          <button className="inline-link" type="button" onClick={() => setCustomAttributes(customAttributes.filter((_, i) => i !== index))}>Remove attribute {index + 1}</button>
        </fieldset>)}
        <button className="button secondary justify-self-start" type="button" disabled={customAttributes.length >= 13}
          onClick={() => setCustomAttributes([...customAttributes, { key: '', value: '' }])}><Plus size={16} /> Add grammar attribute</button>
      </div>
    </details>
    {!conversation && <details className="teaching-options"><summary>Source information</summary>
      <div className="grid gap-4 mt-4">
        {([['source_name', 'Source name'], ['source_url', 'Source URL'], ['licence', 'Licence'], ['contributor_ref', 'Personal reference']] as const).map(([key, label]) =>
          <Field key={key} label={label} value={value.source[key]} url={key === 'source_url'}
            change={(text) => update('source', { ...value.source, [key]: text } satisfies Source)} />
        )}
      </div>
    </details>}
    {entry && <Field label="Why are you correcting this? (optional)" value={reason} change={setReason} long />}
    {error && <p className="error" role="alert">{error}</p>}
    <div className="flex flex-wrap gap-3">
      <button type="submit" className="button primary">Review and Save</button>
      {conversation ? <button type="button" className="inline-link" onClick={conversation.cancel}>Cancel</button>
        : <Link to={cancel} className="inline-link"><ArrowLeft size={16} /> Cancel</Link>}
    </div>
  </form>
}
