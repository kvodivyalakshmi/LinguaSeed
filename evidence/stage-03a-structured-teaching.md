# Stage 03A Structured Language Teaching and Extensible Linguistic Knowledge Management

## Objective and decisions

Enable speakers to contribute words, sentences, and grammar observations using a writing script they already know. Scope contributions and queries to the registered language. Store original Unicode text and a separate normalized search value.

Translation is a meaning in a named language. Transliteration is a linked representation in a different configured script. Spellings keep the original script, and expressions, synonyms, and inflections have separate types. Optional grammatical attributes distinguish the speaker from the subject and support custom observations. Grammar patterns remain plain text. The application contains no speaker-provided fixtures.

The contributor reviews an unsaved local draft before saving. The API records pending review and displays pending grammar rules as proposed. Corrections use the expected revision number and preserve the previous revision and optional reason. The database enforces uniqueness of normalized identities within each language and type. Distinct meanings, grammatical attributes, and contexts can coexist. The knowledge browser queries the current revisions using pagination and filters, and the dashboard counts logical entries.

## Migration and preservation

SQLite's backup API created a consistent copy of revision 0001 under Git-ignored `local-data/backups/`. The backup passed integrity and foreign-key checks. Revision 0002 added five knowledge tables. After migration, all columns of the sole existing language row matched the backup, and the API returned Sourashtra with Latin, Tamil, and Sourashtra scripts. SQLite integrity and foreign-key checks passed, Alembic reported no schema drift, and the actual knowledge entry count was zero. Synthetic fixtures ran in disposable databases.

## Files

Created

- `backend/app/knowledge/api.py`, `models.py`, `repository.py`, `schemas.py`, and `service.py`
- `backend/migrations/versions/0002_add_structured_knowledge.py`
- `backend/tests/test_knowledge.py`
- `frontend/src/knowledge/api.ts`, `Summary.tsx`, `TeachingForm.tsx`, and `Workspace.tsx`
- `frontend/tests/teaching.test.tsx`
- `evidence/stage-03a-structured-teaching.md`

Updated

- `backend/app/api.py`, `backend/app/main.py`, `backend/app/schemas.py`, and `backend/migrations/env.py`
- `frontend/src/App.tsx`, `frontend/src/Languages.tsx`, `frontend/src/api.ts`, and `frontend/src/styles.css`
- `frontend/tests/registry.test.tsx` and `frontend/tests/workflow.spec.ts`
- `README.md`, `docs/architecture.md`, `docs/database-design.md`, and `docs/roadmap.md`
- `evidence/README.md` and `evidence/model-usage.md`

The supplied model-selection screenshot predated implementation. The backup and complete original prompt are local artifacts.

## Dependencies and model

The existing Python and npm environments were reused. No dependencies were added or upgraded. The [supplied model-selection screenshot](screenshots/stage-03/01-model-selection.png) shows Codex switching to GPT-6.2-Sol with high reasoning effort. Per-turn attribution would require session logs. [Model usage](model-usage.md)

## Verification

| Command or check | Observed result |
| --- | --- |
| `python -m pytest -q` using the backend virtual environment | 25 passed. Included previous-stage registration tests, data isolation, Unicode and alternate forms, review status and approval rejection, revision history, migration preservation, counts, and filters. Starlette reported a dependency deprecation warning. |
| `npm.cmd test` | 5 passed. Covered the existing registry and checked editing before confirmation, explicit save, and cancellation without POST. |
| `npm.cmd run typecheck` and `npm.cmd run build` | Passed. |
| `npm.cmd run test:e2e` | 2 passed in Microsoft Edge. Covered prior registration behavior and mobile layout, vocabulary with alternatives, cancel without save, search, correction and refreshed history, bilingual sentences, grammar examples, and database-backed counts. |
| SQLite backup API, `alembic upgrade head`, `alembic check`, row comparison, and API read | Passed. Existing Sourashtra registration and scripts verified. The real database remained empty of knowledge entries. |

The first PowerShell patch used a relative .NET file path and failed before writing. Absolute repository resolution corrected it. Pytest initially encountered a repository method name shadowing Python's `list` type. The method was renamed to `browse`. An ambiguous Playwright locator was made exact. The next browser run exposed a stale entry view after correction, which was fixed by remounting the detail loader when changing between correction and detail routes. The final browser assertion verifies the new text in the main entry and the prior text in revision history. A combined documentation write exceeded Windows command length and was split into smaller operations.

## Limitations and manual evidence

Drafts are local to the open form. The last successfully used script is remembered per language in the same browser. Independent approval and correction of already approved records require a future authorized workflow. The prototype uses paginated substring search. Physical-device and assistive-technology checks remain pending.

For submission, capture the language profile and counts, the three teaching options, a review preview showing alternatives and grammatical information, the pending confirmation, filtered knowledge results, the corrected entry beside its history, a mobile viewport, and terminal output for the automated checks. Use cleared or fictional material in an isolated database for public captures. Crop workstation paths from any public copy of the Codex capture if desired.

## Supplemental automated screenshots

Captured on 2026-12-22 against the current Stage 03A.1 implementation. These images illustrate the structured teaching features created in Stage 03A alongside their later personal-confirmation state. All visible linguistic examples belong to a fictional fixture in a disposable database. The original Stage 03A evidence and test results above remain the historical record.

![Three structured teaching options.](screenshots/stage-03a1/02-teaching-options.png)

*Three structured teaching options.*

![Filled word form with an additional meaning and alternative spelling.](screenshots/stage-03a1/03-teach-word.png)

*Filled word form with an additional meaning and alternative spelling.*

![Review and Save preview showing the original value, meaning, variant and synthetic source.](screenshots/stage-03a1/04-review-contribution.png)

*Review and Save preview showing the original value, meaning, variant and synthetic source.*

![Vocabulary browser showing five self-confirmed fictional words.](screenshots/stage-03a1/05-vocabulary-list.png)

*Vocabulary browser showing five self-confirmed fictional words.*

![Sentence browser showing five fictional bilingual entries, including paired expressions.](screenshots/stage-03a1/06-sentence-list.png)

*Sentence browser showing five fictional bilingual entries, including paired expressions.*

![Grammar rule detail with a plain-text pattern, examples, context and exception.](screenshots/stage-03a1/07-grammar-rule.png)

*Grammar rule detail with a plain-text pattern, examples, context and exception.*

![Sentence detail showing separate speaker and subject gender and an alternative expression.](screenshots/stage-03a1/09-gender-variation.png)

*Sentence detail showing separate speaker and subject gender and an alternative expression.*

![Corrected active word alongside its expanded superseded original revision.](screenshots/stage-03a1/10-revision-history.png)

*Corrected active word alongside its expanded superseded original revision.*

[Complete Stage 03A.1 gallery](stage-03a1-personal-learning.md#automated-screenshot-gallery) · [Automated verification report](stage-03a1-test-results.md)

## Original task prompt

The public copy redacts speaker-provided examples. The full prompt is preserved in Git-ignored `local-data/stage-03a-original-prompt.txt`.

```text
Project: LinguaSeed AI
Stage 03A: Structured Language Teaching and
Extensible Linguistic Knowledge Management

Stages 01 and 02 have been implemented.

The application currently supports a React frontend,
FastAPI backend, SQLite database, language registration,
language dashboard and language details.

A real language named Sourashtra has already been
registered with Latin, Tamil and Sourashtra scripts.

IMPORTANT:
Preserve all existing application functionality,
language registrations, database records and evidence.

Before implementation, read:

- AGENTS.md
- README.md
- docs/architecture.md
- docs/database-design.md
- docs/roadmap.md
- Existing backend and frontend source code
- Existing evidence documentation

Review the current Git status before making changes.

==================================================
1. PRODUCT VISION
==================================================

LinguaSeed AI is a human-teachable language
extension platform for underrepresented languages.

Native speakers should be able to teach their
mother tongue even if they cannot read or write
its original script.

For example, a native Sourashtra speaker may
communicate using English characters.

The platform must eventually support:

- Structured teaching
- Conversational teaching
- External dataset imports
- AI-assisted grammar discovery
- Human validation
- Sentence prediction
- Feedback-driven improvements
- Reusable language packs
- REST API and MCP integration

Implement only the structured knowledge collection
foundation in this stage.

==================================================
2. REAL-WORLD LINGUISTIC REQUIREMENTS
==================================================

The following examples were obtained through
discussion with a native Sourashtra speaker.

Use them to understand the design requirements.

Do not hardcode these values into application
logic or automatically insert them into the
production database.

[Speaker-provided vocabulary, sentences, and spelling examples withheld from public evidence.]

Observed grammatical patterns:

- Gender-dependent verb forms.
- Location suffixes [speaker-provided example withheld].
- Alternative spellings.
- Colloquial expressions.
- Context-dependent word forms.
- Subject-object-verb sentence patterns.

These are language-specific observations that
require flexible representation. Do not implement
them as universal linguistic rules.

==================================================
3. DATABASE ARCHITECTURE
==================================================

Extend the existing database using SQLAlchemy
and Alembic migrations.

Follow the existing architectural design.

Create a clean, maintainable and extensible
relational data model.

Support these conceptual entities:

- Contributions
- Vocabulary entries
- Sentence entries
- Grammar rules
- Alternative spellings
- Alternative expressions
- Grammatical attributes
- Entry revisions
- Source references
- Review status

Choose an appropriate normalized schema without
unnecessary complexity.

Keep linguistic knowledge separate from its
submission, source and review history.

COMMON ENTRY INFORMATION

- Unique ID
- Language ID
- Entry type
- Original entered text
- Normalized search text
- Writing script
- Meaning language, defaulting to English
- Contribution source
- Review status
- Created timestamp
- Updated timestamp
- Contributor reference when available
- Optional notes

SOURCE TRACKING

Support extensible source types:

- Manual form
- Conversational teaching
- Imported dataset
- AI-generated suggestion

Support optional source information:

- Source name
- Source URL
- Dataset version
- Licence
- Original imported value
- Import batch reference

Only manual form submission is enabled in
the current stage.

Do not implement dataset importing yet.

==================================================
4. VOCABULARY MANAGEMENT
==================================================

Implement vocabulary creation and browsing.

Support:

- Target language word (required)
- English meaning (required)
- Writing script (required)
- Alternative spellings
- Additional meanings
- Pronunciation or transliteration
- Part of speech
- Usage example
- English translation of usage example
- Dialect or regional variation
- Formality or usage context
- Optional notes

Provide common part-of-speech options:

- Noun
- Verb
- Pronoun
- Adjective
- Adverb
- Preposition
- Postposition
- Conjunction
- Interjection
- Other

Allow custom values where appropriate.

Allow multiple meanings for the same word.

Allow multiple target-language words for the
same English meaning.

Distinguish spelling variants from synonyms,
grammatical inflections and contextual expressions.

Do not automatically merge similar spellings.

==================================================
5. SENTENCE MANAGEMENT
==================================================

Implement bilingual sentence creation and browsing.

Support:

- English sentence
- Target language sentence
- Writing script
- Alternative expressions
- Sentence category
- Context
- Formality
- Pronunciation
- Optional explanation
- Optional notes

Provide optional grammatical attributes:

- Speaker gender
- Subject gender
- Person
- Singular or plural
- Tense
- Aspect
- Sentence type

Distinguish speaker gender from subject gender.

For example, a female speaker describing her
father may use a masculine verb form because
the subject is male.

These attributes must remain optional and
extensible because languages express grammatical
concepts differently.

Do not require the contributor to understand
technical grammar terminology.

Provide beginner-friendly labels and explanations.

==================================================
6. GRAMMAR RULE MANAGEMENT
==================================================

Implement structured grammar contribution.

Support:

- Rule title
- Rule category
- Simple explanation
- Optional grammatical pattern
- Multiple examples
- Corresponding English meanings
- Exceptions
- Applicable context
- Notes

Grammar categories should include:

- Word order
- Gender
- Tense
- Pronouns
- Singular and plural
- Prefixes
- Suffixes
- Location expressions
- Questions
- Negation
- Formal and informal speech
- Other

Allow contributors to express observed patterns
without writing programming expressions.

Example pattern:

[Speaker-provided pattern withheld from public evidence.]

The system must treat grammatical patterns as
linguistic data, not executable code.

Allow grammar rules to be marked as proposed
or confirmed according to the review workflow.

Do not implement automatic grammar inference yet.

==================================================
7. TRANSLATION AND TRANSLITERATION
==================================================

The system must distinguish:

- Translation: expressing the meaning in another
  language.
- Transliteration: representing text using another
  writing system.
- Alternative spelling: another spelling of an
  expression in the same writing system.
- Alternative expression: another natural way
  of expressing a meaning.

Support relationships between these forms.

Preserve the original Unicode text.

Do not assume that text written using Latin
characters belongs to the English language.

A Sourashtra sentence written using Latin
characters is still Sourashtra.

==================================================
8. HUMAN VALIDATION AND REVISION HISTORY
==================================================

Implement an initial contribution workflow.

Supported states:

- Draft
- Pending review
- Approved
- Rejected
- Superseded

Implement submission and correction functionality.

Before saving, display a review screen with:

- Original contribution
- Meaning
- Writing script
- Alternative forms
- Optional grammatical information

Provide actions:

- Confirm and Save
- Edit
- Cancel

A submission confirmed by its contributor should
remain pending independent review.

Allow saved contributions to be corrected.

Preserve previous revisions when editing.

Store:

- Previous revision
- New revision
- Optional correction reason
- Timestamp
- Contributor reference when available

Do not silently overwrite historical knowledge.

Do not implement fake authentication or allow
anonymous users to approve contributions.

Reserve independent approval functionality for
the later authorized review stage.

==================================================
9. BACKEND API
==================================================

Implement consistent REST endpoints for:

- Creating vocabulary
- Listing vocabulary
- Creating sentences
- Listing sentences
- Creating grammar rules
- Listing grammar rules
- Retrieving individual entries
- Creating corrected revisions
- Viewing revision history
- Retrieving language knowledge statistics

Support:

- Pagination
- Search
- Filtering by contribution type
- Filtering by writing script
- Filtering by review status
- Category filtering
- Duplicate detection

Use FastAPI, Pydantic, SQLAlchemy and the
existing service and repository architecture.

Ensure all entries are isolated by language.

Prevent accidental duplicate submission.

Allow legitimate alternate translations and
different grammatical contexts.

Keep business logic reusable for future chat,
dataset import and MCP integrations.

==================================================
10. FRONTEND USER EXPERIENCE
==================================================

Maintain the existing LinguaSeed visual identity,
colour palette, typography and navigation.

Enable the following capabilities within the
existing Language Details page:

- Teach through Forms
- Vocabulary
- Sentences
- Grammar Rules

Keep the following marked Coming Soon:

- Teach through Conversation
- Translation Playground
- Import Dataset
- AI Grammar Discovery

Create a friendly teaching workspace.

Provide three primary teaching options:

1. Teach a Word
2. Teach a Sentence
3. Teach a Grammar Rule

The interface should feel like teaching someone
a language rather than filling out a complex
technical database form.

Use the selected language name dynamically.

For example:

How do you say this in Sourashtra?

What does this word mean in English?

Is there another way to spell this?

When would you normally use this expression?

Display only essential fields initially.

Place advanced linguistic fields inside optional
expandable sections.

Allow users to add and remove alternative
spellings and examples dynamically.

Populate writing script choices from the selected
language configuration.

Remember the user's last selected writing script
for convenience within that language.

Provide:

- Inline validation
- Clear error messages
- Success notifications
- Keyboard navigation
- Mobile responsiveness
- Review before saving
- Teach Another button
- View Knowledge Base button

==================================================
11. KNOWLEDGE BROWSER
==================================================

Create a knowledge browsing page for each language.

Include separate sections for:

- Vocabulary
- Sentences
- Grammar Rules

Provide:

- Search
- Filters
- Pagination
- Entry details
- Review status badges
- Writing script labels
- Alternative spellings
- Source information
- Edit and correction functionality
- Revision history

Show meaningful empty states.

Clearly distinguish pending submissions from
approved knowledge.

Do not implement permanent deletion.

==================================================
12. DASHBOARD INTEGRATION
==================================================

Update existing dashboard statistics using
actual database values.

Display:

- Vocabulary count
- Sentence count
- Grammar rule count
- Pending contribution count
- Approved contribution count

Count logical entries rather than historical
revisions.

Update the dashboard after saving contributions.

Do not introduce fabricated learning scores,
translation accuracy or AI confidence percentages.

==================================================
13. DATABASE SAFETY
==================================================

Before applying migrations:

- Identify the existing SQLite database.
- Create a consistent local backup.
- Keep the backup outside Git.
- Verify existing registered language records.

Apply Alembic migrations.

After migration, verify that all existing
language records remain intact.

Do not reset or recreate the user's database.

Use isolated disposable databases for tests.

==================================================
14. AUTOMATED TESTING
==================================================

Implement and run tests covering:

- Vocabulary creation
- Sentence creation
- Grammar rule creation
- Alternative spellings
- Multiple meanings
- Gender-dependent sentence variants
- Context-dependent expressions
- Translation versus transliteration
- Unicode preservation
- Duplicate detection
- Required field validation
- Language data isolation
- Database migration
- Existing record preservation
- Review before saving
- Cancel without saving
- Correction and revision history
- Pending review state
- Prevention of unauthorized approval
- Knowledge statistics
- Search and filtering
- Existing Stage 02 functionality

Use fictional test language fixtures.

Do not insert real or generated Sourashtra
translations into the application database.

Run:

- Backend pytest
- Frontend tests
- TypeScript checks
- Production build
- Browser workflow tests when available

==================================================
15. CODEX EVIDENCE PACK
==================================================

Create:

evidence/stage-03a-structured-teaching.md

Update:

- evidence/README.md
- evidence/model-usage.md
- docs/database-design.md
- docs/architecture.md where required
- docs/roadmap.md
- README.md

Document:

- Original task prompt
- Development objectives
- Linguistic design considerations
- Model and reasoning effort when verifiable
- Implementation decisions
- Database migration summary
- Files created and modified
- Dependencies installed
- Actual test results
- Errors and resolutions
- Known limitations
- Screenshots required for manual evidence

Preserve previous stage evidence.

Do not publish private speaker contributions,
database backups or sensitive information in
public evidence.

Mark stages 03B through 03F as future work:

03B - Dataset import and guided teaching
03C - Conversational AI teaching
03D - AI-assisted grammar discovery
03E - Sentence prediction and human feedback
03F - Knowledge dashboard and learning progress

==================================================
16. IMPLEMENTATION CONSTRAINTS
==================================================

- No LLM integration yet.
- No paid API keys.
- No automatic translation.
- No vector database.
- No embeddings.
- No MCP implementation.
- No automatic grammar discovery.
- No dataset import implementation yet.
- No hardcoded language-specific grammar.
- No fabricated translations.
- No unnecessary architectural rewrites.
- No automatic Git commit or push.

==================================================
17. FINAL OUTPUT
==================================================

Complete the working implementation.

Provide:

1. Implementation summary.
2. Updated project structure.
3. Database schema summary.
4. Migration and backup confirmation.
5. Existing language preservation results.
6. Windows Command Prompt startup instructions.
7. Automated test results.
8. Browser verification results.
9. Evidence pack updates.
10. Manual testing checklist.
11. Known limitations.
12. Recommended next stage.

Ensure the implementation is functional and
maintainable before reporting completion.
```
