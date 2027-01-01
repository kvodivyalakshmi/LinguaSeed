import { kinds, type Content, type Kind } from '../knowledge/api'
import sample from './sample.json'

export type Lesson = {
  id: string
  kind: Kind
  value: Content
  origin: 'Fictional pack' | 'Self-confirmed'
}

export type Language = {
  id: string
  name: string
  script: string
  lessons: Lesson[]
}

export function draft(text: string, meaning: string, script: string): Content {
  return {
    text, meaning, script, meaning_language: 'English', attributes: {},
    variants: [], examples: [], additional_meanings: [], source: {},
  }
}

export function initialLanguages(): Language[] {
  const { language, version, licence } = sample.manifest
  const lessons = kinds.flatMap(kind => sample[kind].map(item => ({
    id: item.id, kind, origin: 'Fictional pack' as const,
    value: {
      ...draft(item.text, item.meaning, item.script), ...item,
      variants: sample.alternative_forms.filter(form => form.entry_id === item.id)
        .map(form => ({ ...form, kind: 'spelling' as const })),
      source: { source_name: language.name + ' · v' + version, licence },
    },
  })))
  return [{ id: 'meadow', name: language.name, script: language.scripts[0], lessons }]
}

export function confirm(language: Language, kind: Kind, value: Content, correctionId?: string): Language {
  const lesson: Lesson = {
    id: correctionId ?? crypto.randomUUID(), kind, value, origin: 'Self-confirmed',
  }
  const lessons = correctionId
    ? language.lessons.map(item => item.id === correctionId ? lesson : item)
    : [...language.lessons, lesson]
  return { ...language, lessons }
}

export function search(language: Language, query: string) {
  const term = query.trim().normalize().toLowerCase()
  return language.lessons.filter(({ value }) => {
    const fields = [value.text, value.meaning, value.explanation, value.pattern, ...value.additional_meanings,
      ...value.variants.map(form => form.text), ...value.examples.flatMap(example => [example.text, example.meaning])]
    return fields.some(field => field?.normalize().toLowerCase().includes(term))
  })
}
