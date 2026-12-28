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

Revision `0001` creates the `languages` table. It stores UUIDs as strings, a unique Unicode slug, name, optional native name, code, country, region, optional description, an ordered JSON list of writing scripts, and UTC timestamps formatted as ISO 8601 strings. The API requires at least one distinct script. Stage 03A replaces the initial zero-valued knowledge counts with totals from current knowledge revisions.

## Stage 03A structured knowledge

Alembic revision `0002` adds these relations. The Stage 02 language table provides language identity and scripts.

| Table | Responsibility |
| --- | --- |
| `knowledge_entries` | Stable entry ID, language, kind, current revision number, timestamps, and a unique content fingerprint per language and kind. |
| `knowledge_revisions` | Original Unicode content, normalized search text, script, meaning, category, context, pronunciation, grammar description, notes, review state, and optional predecessor and correction reason. Each entry and revision number pair is unique. |
| `knowledge_contributions` | Source type, contributor reference, source name and URL, licence, dataset version, original imported value, and import batch reference. Each revision links to its submission. |
| `knowledge_forms` | Ordered additional meanings, bilingual examples, and typed spelling, expression, transliteration, synonym, or inflection relationships. |
| `knowledge_attributes` | Optional key-value pairs, unique per revision and key. |

The duplicate key normalizes primary text, script, meanings, category, usage context, formality, dialect, and grammatical attributes. Grammar rules also include their explanation, pattern, and exceptions in the duplicate key. Distinct meanings and contexts can coexist. Add alternatives and examples to an existing entry using a correction.

Stage 03A recorded draft, pending review, approved, rejected, and superseded states. The Stage 03A.1 migration adds personal confirmation below. Contributor drafts live in the form, and counts use the current revision of each logical entry.

## Stage 03A.1 personal confirmation

Migration `0003` extends the revision status constraint with `self_confirmed` and adds nullable `confirmed_at` and `superseded_from_status` columns. Legacy rows retain their previous content, source, status and relationships. The online SQLite batch migration copies the referenced revision table in a transaction with foreign-key enforcement suspended on the migration connection. Foreign-key validation runs before commit.

Manual saves and corrections write `self_confirmed` with a UTC timestamp. Corrections retain the predecessor’s prior state and timestamp in history. A confirmation of a current pending or draft revision records the timestamp on that revision and preserves its source and revision number. Conditional revision updates reject stale operations.

AI eligibility comprises current revisions in either `self_confirmed` or `approved` state. `ready_count` counts them. `needs_confirmation_count` counts current pending or draft revisions. Legacy `pending_count` and `approved_count` remain separate compatibility fields. Approved knowledge and self-confirmed personal knowledge have distinct stored states.


## Stage 03B local conversation storage

Revision `0004` adds `conversations` with a UUID, language foreign key, UTC update timestamp, integer version and JSON state. The language and timestamp index supports recent history. The JSON document stores ordered user and assistant messages, partial extraction, missing information and an optional active draft. Each turn replaces the document using a conditional version update. This design suits a local single-speaker prototype with short threads.

A confirmation flushes the contribution and revision through the original knowledge repository and consumes the draft in one transaction. A stale thread version rolls back the knowledge write. Corrections also check the expected revision. The new contribution source type is `conversation`. Personal knowledge retains the existing self-confirmation and history rules.

The database and its backups are under Git-ignored local-data by default. The migration adds a table without rewriting existing knowledge. The downgrade removes the conversation table and its history.


## Stage 03B.1 JSON state

The same conversation table now holds a list of ready drafts with stable IDs, pending clarifications, intent, last question, requested meaning and recent word reference. Older JSON with a single draft or partial lesson is read through a compatibility validator. The next successful write uses the new format. The existing version guard covers individual and bulk confirmation. No schema migration is required.

## Stage 03C prediction history

Revision `0004` stores the additional state in the existing conversation JSON. Predictions carry stable IDs, the originating message index, origin, content and supporting entry IDs with revision numbers. Feedback records the action, optional note, draft ID and any confirmed entry and revision. The original prediction stays in the thread. Older threads load with an empty prediction list.

A prediction or hypothesis has no effect on knowledge counts until the speaker confirms its draft. Confirmation and correction use the existing version guard and knowledge transaction. The confirmed revision and its feedback record commit together.

## Stage 04 portable releases

Alembic `0005` adds two tables. Existing language, knowledge and conversation rows stay intact.

- `pack_releases` uses language_id, pack_id, version and direction as its key. It stores the digest of the manifest excluding creation time, UTC creation time and the trust decision. The digest covers the six member hashes. Import and export are distinct directions.
- `pack_members` maps language_id, pack_id and portable_id to a local knowledge entry and revision number. This mapping stays in SQLite. It enables stable exports and detection of changes to a previously imported lesson.

Each new contribution records source_type `language_pack`, import_batch_ref for the pack UUID, dataset_version for the release and source_name for public credit. The original_imported_value field retains the portable ID, author and attribution as JSON. The licence field carries the source terms. A pending lesson has no confirmation timestamp. Trust grants self-confirmation only.

The import transaction uses `BEGIN IMMEDIATE` before checking the reviewed snapshot. Language registration, lesson creation, trust changes and both pack tables share one session. A failure rolls back the entire batch. The database stores no uploaded ZIP. Repeated imports reuse release and membership keys.
