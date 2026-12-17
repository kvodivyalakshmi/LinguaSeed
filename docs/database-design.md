# Database design

This is a proposed logical SQLite schema. Enable foreign keys on each connection, use stable internal IDs and UTC timestamps, and preserve original Unicode alongside derived search text.

| Entity | Proposed fields |
| --- | --- |
| languages | id, unique slug, display name, optional standardized tag, script and normalization configuration |
| actors and language_roles | actor ID, account reference, language ID, scoped role. Unique language, actor, and role combination. |
| teaching_sessions and teaching_messages | session ID, language ID, contributor ID, ordered messages with author role and text |
| contributions | id, language ID, contributor ID, channel, optional source message, consent, attribution, license |
| entries and entry_revisions | entry ID, language ID, kind, revision ID, revision number, contribution ID, author ID, state, timestamp |
| vocabulary_revisions | revision ID, original and normalized form, gloss, gloss language, script, optional part of speech |
| sentence_revisions | revision ID, source and target language IDs, original texts, optional context |
| grammar_revisions | revision ID, title, rule statement, optional notes |
| review_decisions | id, revision ID, reviewer ID, outcome, reason, timestamp |
| language_packs and pack_entries | pack ID, language ID, content and schema versions, configuration snapshot, checksum, publication timestamp, member entry and revision IDs |
| evaluation_cases | id, source and target language IDs, input, reviewed reference, provenance, dataset version |
| evaluation_runs and evaluation_results | run ID, pack ID, dataset version, provider and retrieval settings, case ID, output, evidence references, outcome, latency, optional reviewer rating |

Use one payload per revision matching its entry kind. Enforce revision numbers unique per entry, message ordinals unique per session, pack versions unique per language, and one revision per entry per pack. Validate that linked source messages and contributions match the entry language. Use explicit source and target languages for sentence retrieval.

Use draft, submitted, approved, and rejected states. Append the review decision and update the state in one transaction. Publish a pack and its approved, same-language revision references atomically. Sort exported records deterministically before hashing. Restrict raw conversation access and exclude private provenance from public packs.

Index revision lookups by entry and state and retrieval by language, direction, and normalized form. Add lexical indexing based on query behavior and supported scripts.

## Stage 02 language table

Revision `0001` creates the `languages` table. It stores UUIDs as strings, a unique Unicode slug, name, optional native name, code, country, region, optional description, an ordered JSON list of writing scripts, and UTC timestamps formatted as ISO 8601 strings. The API requires at least one distinct script. The knowledge counts are zero-valued API fields until the planned knowledge tables exist. The remaining schema above describes later work.
