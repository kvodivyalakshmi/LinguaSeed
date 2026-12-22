import { request } from '../api'

export const kinds = ['vocabulary', 'sentences', 'grammar'] as const
export type Kind = typeof kinds[number]
export type Status = 'draft' | 'pending_review' | 'self_confirmed' | 'approved' | 'rejected' | 'superseded'
export type FormKind = 'spelling' | 'expression' | 'transliteration' | 'synonym' | 'inflection'
export type Variant = { kind: FormKind; text: string; script?: string | null; meaning?: string | null }
export type Example = { text: string; meaning: string; script?: string | null }
export type Source = {
  source_name?: string | null
  source_url?: string | null
  contributor_ref?: string | null
  licence?: string | null
}
export type Content = {
  text: string
  script: string
  meaning?: string | null
  meaning_language: string
  category?: string | null
  pronunciation?: string | null
  context?: string | null
  formality?: string | null
  dialect?: string | null
  explanation?: string | null
  pattern?: string | null
  exceptions?: string | null
  notes?: string | null
  attributes: Record<string, string>
  additional_meanings: string[]
  variants: Variant[]
  examples: Example[]
  source: Source
}
export type Revision = Content & {
  id: string
  number: number
  status: Status
  confirmed_at: string | null
  superseded_from_status: Status | null
  created_at: string
  previous_revision_id: string | null
  correction_reason: string | null
  source: Source & { source_type: string; dataset_version?: string; import_batch_ref?: string }
}
export type Entry = { id: string; language_id: string; kind: Kind; revision: Revision }
type Page = { items: Entry[]; total: number; page: number; page_size: number }

export const info = {
  vocabulary: { label: 'Vocabulary', teach: 'Teach a Word', singular: 'word' },
  sentences: { label: 'Sentences', teach: 'Teach a Sentence', singular: 'sentence' },
  grammar: { label: 'Grammar Rules', teach: 'Teach a Grammar Rule', singular: 'rule' },
} satisfies Record<Kind, { label: string; teach: string; singular: string }>

export const statusLabels: Record<Status, string> = {
  draft: 'Draft', pending_review: 'Needs confirmation', self_confirmed: 'Self-confirmed', approved: 'Independently approved',
  rejected: 'Rejected', superseded: 'Superseded',
}
export function needsConfirmation(status: Status) {
  return status === 'pending_review' || status === 'draft'
}

export const formLabels: Record<FormKind, string> = {
  spelling: 'Alternative spelling', expression: 'Alternative expression',
  transliteration: 'Transliteration', synonym: 'Synonym', inflection: 'Inflected form',
}

export const knowledgePath = (id: string, kind: Kind) => '/languages/' + encodeURIComponent(id) + '/knowledge/' + kind

export const knowledge = {
  list: (path: string) => request<Page>(path),
  entry: (path: string) => request<Entry>(path),
  history: (path: string) => request<Revision[]>(path + '/revisions'),
  confirm: (path: string, expected_revision: number) => request<Entry>(path + '/confirm', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ expected_revision }),
  }),
  save: (path: string, content: Content, correction?: { expected_revision: number; correction_reason?: string }) =>
    request<Entry>(correction ? path + '/revisions' : path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...content, ...correction }),
    }),
}
