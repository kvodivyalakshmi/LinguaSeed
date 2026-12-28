# Stage 04 · Portable and reusable language packs

The [fictional sample](../language-packs/fictional-meadow.zip) demonstrates a complete transfer. The [specification](../docs/language-pack-specification.md) documents the seven files, fields, limits and independent reader. The [model log](model-usage.md) records the available attribution.

## Understand

The speaker needs to move confirmed lessons to another installation or program while keeping private conversations and contributor details local. The starting Git tree was clean at `b29a3cc`. Existing eligibility, revision and confirmation logic supplied the basis for the workflow.

## Plan

Use a single standard-library reader for independent consumers, exports and uploads. Give each language export a stable pack UUID and each lesson a portable ID. Preview against current local lessons, then validate the same archive again within a SQLite transaction. Make personal trust an explicit choice.

## Build

- `backend/linguaseed_pack.py` validates and reads archives. `backend/app/packs/` implements the REST endpoints, release tracking, preview and import.
- Migration `0005_language_packs.py` adds release and membership tables. The knowledge and registry repositories support transaction-scoped writes. The existing knowledge service records pending or self-confirmed lessons and pack provenance.
- `frontend/src/packs/` provides the import and export dialogs. The registry refreshes counts after confirmation. Language details show confirmed export counts and default to private sharing.
- The ZIP includes the manifest, four UTF-8 JSON arrays, licence notice and README. Nested examples and linked alternatives retain their parents. Exports omit private notes, contributor references, source URLs, local IDs, private source labels by default, chats and historical revisions.

## Test

The backend tests use disposable SQLite databases. Browser workflows run on isolated servers with a fictional provider. No pack operation invoked Groq.

| Command | Result |
| --- | --- |
| `python -m pytest -q` in the backend virtual environment | 140 passed, including 20 pack tests. Starlette emitted one AnyIO deprecation warning. |
| `python -m alembic check` | No pending schema operations |
| `python -m pip check` | No broken requirements |
| `npm.cmd test` | 14 passed across four files |
| `npm.cmd run typecheck` | Passed |
| `npm.cmd run build` | TypeScript and Vite production build passed |
| `npm.cmd run test:e2e` | Six Edge workflows passed, including mobile ZIP drag-and-drop and download |
| `npm.cmd run evidence:capture -- stage-04.spec.ts` | One Edge scenario passed and published six PNGs |
| `python -I -S -X utf8 backend/linguaseed_pack.py language-packs/fictional-meadow.zip --word noru` | Loaded the sample without site packages and resolved the spelling variant to the fictional word nóru |

The backend suite exercised confirmed-only export, exclusion of private metadata, Unicode, alternatives, round trips, pending review, explicit trust, existing destinations, idempotence, stale previews, conflicts, version changes, malformed archives and rollback after a simulated second-entry failure.

## Review

The initial round trip retained attribution but dropped the author when both fields were present. The revised import keeps both in the original source record and re-export projects both as public credits. A regression test checks both fields. The standalone reader capture shows the same credits in the downloaded ZIP.

Before upgrading from `0004` to `0005`, a SQLite backup was created in the ignored local backup directory. The backup passed integrity and foreign-key checks. After migration and testing, a read-only comparison matched every prior row in all seven data tables.

| Data | Matched rows |
| --- | ---: |
| Languages | 1 |
| Knowledge entries | 26 |
| Revisions | 27 |
| Contributions | 27 |
| Forms | 1 |
| Attributes | 55 |
| Conversations | 4 |

The knowledge comprised 13 words, 12 sentences and one grammar rule. The four restored threads contained 34, 27, 23 and 9 messages, totaling 93. SQLite integrity and foreign-key checks passed. Both new pack tables remained empty in the permanent database. All transfers used fictional data.

## Document

The README covers the speaker workflow and reader. Architecture and database notes describe the REST contract, transaction and provenance. The roadmap, evidence index and model log record Stage 04. Exact Codex model settings remain unverified.

## Ship

The local implementation, reader, sample and gallery are available in the working tree. No commit, push or public upload was performed. Only the fictional sample is exempt from the ZIP ignore rule.

The reader accepts schema 1.0.0 and stable three-part content versions. Conflicting changes require manual review. The 4 MiB ZIP and 12 MiB expanded limits suit small personal collections. File hashes detect corruption without authenticating the author. Pack permissions are declared terms and do not encrypt the archive.

## Automate

The [capture scenario](../frontend/evidence-capture/stage-04.spec.ts) uses the existing gallery helper. It checks the expected validation error, imports the sample into an empty registry, verifies the refreshed dashboard and downloads an export. The final two screens render actual standard-library command output in a browser page. The scenario checks the downloaded file before publishing the gallery.

### Automated gallery

1. [Invalid ZIP rejected](screenshots/stage-04/01-validation.png)
2. [Import preview and explicit trust](screenshots/stage-04/02-preview.png)
3. [Successful import and updated registry](screenshots/stage-04/03-import.png)
4. [Export preview and private default](screenshots/stage-04/04-export.png)
5. [Downloaded ZIP structure](screenshots/stage-04/05-archive.png)
6. [Standalone reader with vocabulary, sentence and grammar](screenshots/stage-04/06-reader.png)

## Original prompt

```text
Project: LinguaSeed AI
Stage 04: Portable and Reusable Language Packs

Stages 01 through 03C.2 are complete and committed.

Read AGENTS.md, README.md, architecture, database
design, roadmap, knowledge services and existing
evidence documentation.

Preserve all existing functionality and data.

OBJECTIVE

Allow native speakers to export their confirmed
language knowledge as a portable, versioned
language pack.

Another LinguaSeed installation or independent
AI application should be able to consume this
knowledge without retraining an LLM.

Language packs must be provider-independent,
human-readable and machine-readable.

1. LANGUAGE PACK FORMAT

Create a documented ZIP-based format containing:

- manifest.json
- vocabulary.json
- sentences.json
- grammar.json
- alternative_forms.json
- LICENSE.txt
- README.md

Use UTF-8 encoding.

Manifest should contain:

- Pack identifier
- Language name
- Optional language code
- Native name where available
- Supported writing scripts
- Pack version using semantic versioning
- Schema version
- Creation timestamp in UTC
- Entry counts
- Optional author and attribution
- Licence information
- LinguaSeed format identifier

Use portable entry identifiers independent of
local database primary keys.

Preserve relationships between vocabulary,
sentences, examples, grammar and alternative forms.

2. EXPORT FUNCTIONALITY

Add Export Language Pack to the existing
language details page.

Display an export preview containing:

- Language name
- Vocabulary count
- Sentence count
- Grammar rule count
- Alternative forms count
- Pack version
- Optional author
- Licence selection

Allow the user to choose sharing permissions.
Do not automatically assign an open licence.

Export only current confirmed knowledge through
existing eligible_for_ai() services.

Exclude:

- Unconfirmed predictions
- Pending contributions
- Historical revisions
- Rejected entries
- Conversation history
- API credentials
- Internal database identifiers
- Private contributor metadata

Preserve linguistic attributes, writing scripts,
translations, contexts, examples, spelling variants,
grammar patterns and relevant licence attribution.

Generate a downloadable ZIP without an LLM call.

3. IMPORT FUNCTIONALITY

Add Import Language Pack to the language registry.

Allow ZIP upload with drag-and-drop support.

Before modifying the database, display:

- Language and pack details
- Version and licence
- Vocabulary, sentence and grammar counts
- New entries
- Duplicate entries
- Conflicting entries
- Validation errors and warnings

Support importing into a new language or an
existing compatible language.

Allow users to confirm the import explicitly.

Preserve original source attribution.

Track import provenance and pack version.

Do not automatically mark imported entries as
independently verified.

Allow the user to explicitly trust a reviewed
pack for personal use.

Skip exact duplicates.
Preserve legitimate alternative expressions.
Never silently overwrite existing knowledge.

Make repeated imports idempotent.

Use a transaction and roll back on failure.

4. VALIDATION AND SAFETY

Validate schema versions, required fields,
Unicode, entry relationships and manifest counts.

Reject unsafe ZIP paths, unsupported file types,
duplicate archive members, malformed JSON and
oversized or excessively compressed archives.

Set reasonable upload and decompression limits.

Treat imported content as untrusted data.
Never execute imported patterns or instructions.

Keep private language packs and uploads outside Git.

5. VERSIONING

Support pack versions such as:

1.0.0 - Initial export
1.1.0 - Additional vocabulary or sentences
1.1.1 - Corrections

Keep pack schema version separate from content
version.

Detect conflicting versions and prevent accidental
data loss.

Avoid introducing a complex publishing platform.

6. EXTERNAL DEVELOPER SUPPORT

Create docs/language-pack-specification.md.

Document every JSON structure with fictional
examples and field descriptions.

Provide a standalone Python language pack reader
using standard Python libraries where practical.

The reader must work without running LinguaSeed,
connecting to SQLite or calling Groq.

Demonstrate:

- Loading and validating a pack
- Reading language metadata
- Looking up vocabulary
- Retrieving sentence examples
- Accessing grammar rules

Provide a small fictional sample pack suitable
for public GitHub demonstration.

Do not publish real Sourashtra data automatically.

7. USER INTERFACE

Maintain existing LinguaSeed branding.

Provide professional export and import dialogs,
progress indicators, validation messages and
success notifications.

Refresh dashboard counts after import.

Make the workflow simple for non-technical users.

8. TESTING

Verify:

- Export of confirmed knowledge
- Exclusion of private and unconfirmed data
- Unicode preservation
- Alternative forms
- Export and import round trip
- Import into an empty database
- Import into an existing language
- Duplicate and conflict handling
- Repeated imports
- Invalid and unsafe archives
- Transaction rollback
- Version compatibility
- Standalone Python reader

Use disposable databases and synthetic fixtures.

Preserve existing registered languages,
knowledge entries, revisions and conversations.

Back up the database before migrations.

Run backend tests, frontend tests, TypeScript
checks, production build and browser workflows.

9. CODEX EVIDENCE PACK

Reuse automated evidence screenshot capture.

Capture export dialog, downloaded pack structure,
import preview, validation, successful import and
standalone reader demonstration using synthetic data.

Create evidence/stage-04-language-packs.md.

Update README, architecture, database design,
roadmap, model usage and evidence index.

Document relevant competition lifecycle stages
and actual verification results.

10. CONSTRAINTS

No paid APIs.
No LLM calls required for export or import.
No model training or weight generation.
No hardcoded Sourashtra-specific logic.
Do not implement MCP or external chatbot yet.
Do not commit or push automatically.

Complete the working implementation.

Provide implementation summary, pack format,
database preservation results, actual test results,
Windows CMD instructions, standalone reader usage,
evidence updates and known limitations.
```
