# Stage 03B.1 Conversation improvements

**Run date** 2026-12-26

For the subsequent prediction and feedback workflow, see [Stage 03C](stage-03c-active-learning.md).

## Understand

Real user testing exposed three practical problems. Teaching three words resulted in one saved entry. The learner asked the same question repeatedly, and a request to recall prior lessons did not produce a list. The previous Groq incomplete-response failure also needed continued regression coverage.

A read-only check of the existing data found one thread with 18 messages. The same stock question appeared four times. The database contained two conversational contributions and twelve manual contributions across 13 current entries and 14 revisions. There was no open draft in that thread. These aggregate observations avoid publishing any private conversation or vocabulary.

## Plan

Keep the existing confirmation and provenance rules. Let Groq handle conversational phrasing and propose structured material. Use the database for recall and the knowledge service for validation. Keep the JSON storage format compatible with existing threads and test all writes in disposable SQLite databases.

## Build

- `backend/app/conversation/provider.py` introduces an intent, conversational reply and a validated array of candidates. It accepts the old flat response format and preserves the Stage 03B optional-field handling, JSON error classification and bounded retry.
- `backend/app/conversation/service.py` retains ordered drafts with stable IDs, a queue of clarifications, the requested English meaning and the last question. It checks target forms and glosses against speaker material and keeps the active lesson separate from confirmed knowledge. A bare reply to a specific teaching question can be bound locally.
- `backend/app/conversation/recall.py` handles counts, lists and exact vocabulary lookups using the current confirmed revisions of the selected language. A new conversation can recall lessons from earlier conversations or forms. Unknown meanings trigger an explicit absence message.
- `backend/app/conversation/api.py` supports individual review and atomic confirmation of all ready drafts. A failed validation rolls back the whole batch. Version checks and the existing duplicate rules protect against repeated submissions.
- `frontend/src/Conversation.tsx`, `conversation.css` and the shared teaching form provide multiple cards, editing, individual confirmation, cancellation and Confirm All. An open editor disables bulk confirmation until the speaker reviews their changes.

## Test

| Check | Result |
| --- | --- |
| Backend virtual environment `python -m pytest -q --tb=short` | 75 passed. One existing Starlette deprecation warning. |
| Frontend `npm.cmd test` | 9 passed. |
| `npm.cmd run typecheck` | Passed. |
| `npm.cmd run build` | Passed. |
| `npm.cmd run test:e2e` | 4 Edge scenarios passed. The new 375-pixel workflow reviewed three words, edited one, confirmed one individually and saved the rest together. |
| `npm.cmd run evidence:capture -- stage-03b1.spec.ts` | One Edge scenario passed and published six verified screenshots. |

The 12 added backend tests cover multiple and consecutive teaching turns, retained drafts, mixed lesson types, duplicate handling, late duplicate detection, atomic rollback, short answers, greetings, review commands, repeated questions, unsupported translations, recall and legacy state. Existing mocked Groq error cases remain in the suite. Playwright emitted the existing terminal-color warning.

### Live verification

Two synthetic requests to the configured Groq model `openai/gpt-oss-120b` used a fictional language with one registered script. The first produced a start intent, one question and a requested meaning. A local short answer preserved the exact fictional spelling and bound the requested meaning. The second returned a multiple intent and all three supplied word and meaning pairs. Four drafts were available in the same in-memory thread, with no outstanding clarifications. No live test wrote to SQLite or sent private material.

## Review

The earlier provider prompt explicitly required one lesson. The service reset its single draft whenever it processed a new lesson. This explains how a speaker could see only one reviewable entry after several teachings. Prior responses from the provider were unavailable, so the sequence of individual extractions in the reported session cannot be established.

The fixed question came from the fallback for a missing lesson kind. Greetings and questions could take that path. Retrieval also ranked a few entries for Groq without implementing a database answer to recall questions. The new intent and reply fields let the learner respond naturally, while common recall requests bypass the provider. The learner asks one clarification at a time and retains other pending lessons.

### Preservation

The SQLite backup API created `local-data/backups/pre-03b1-20261226T162517947524Z.sqlite3` before implementation. The backup and permanent database passed integrity and foreign-key checks. No migration was needed. Revision `0004` already supports JSON state. Every row in the existing tables matched the backup.

| Table | Rows |
| --- | ---: |
| languages | 1 |
| knowledge_entries | 13 |
| knowledge_revisions | 14 |
| knowledge_contributions | 14 |
| knowledge_forms | 1 |
| knowledge_attributes | 34 |
| conversations | 1 |

The old thread loaded with all 18 messages. The current knowledge counts were six words, six sentences and one grammar rule. No synthetic data was inserted into the permanent database.

## Document

The [roadmap](../docs/roadmap.md), [architecture](../docs/architecture.md), [database design](../docs/database-design.md), [README](../README.md), [evidence index](README.md) and [model usage](model-usage.md) describe the revised workflow. The [Stage 03B report](stage-03b-conversational-ai.md) retains the original errors and verification.

## Ship

Restart the local API and refresh the frontend. Start a conversation and teach several distinct pairs. Check the cards, confirm them and ask for the lesson list from a new thread. The changes remain in the working tree without a commit or push.

A turn accepts up to 20 candidates. The model can miss information in ambiguous or complex input. Exact local recall covers supported English phrasings and confirmed entries. A missing referent can require clarification. The model sees up to six recent messages, four ready draft summaries, one active clarification and four relevant confirmed excerpts. The backend persists extracted drafts. In-progress form edits remain in the browser until confirmed. Typed requests to save or cancel direct the speaker to the review controls.

## Automate

The [capture scenario](../frontend/evidence-capture/stage-03b1.spec.ts) reuses the shared gallery helper, Edge and the disposable API with a fictional provider. It validates the count before confirmation, the three saved entries, recall in a new conversation and the updated dashboard.

### Automated screenshot gallery

![Teaching question](screenshots/stage-03b1/01-teaching-question.png)

![Short answer bound to the requested meaning](screenshots/stage-03b1/02-short-answer.png)

![Multiple review cards](screenshots/stage-03b1/03-multiple-drafts.png)

![Confirmed entries](screenshots/stage-03b1/04-confirmed.png)

![Recall in a new conversation](screenshots/stage-03b1/05-recall.png)

![Updated dashboard](screenshots/stage-03b1/06-dashboard.png)

## Original Stage 03B.1 prompt

```text
Project: LinguaSeed AI
Stage 03B.1: Improve Conversational Intelligence

Stage 03B has been implemented but real user
testing revealed important usability issues.

Read AGENTS.md, existing conversation services,
Groq provider, API, frontend and knowledge services.

Preserve existing data and functionality.

REPORTED ISSUES

1. User taught three words but only one appeared
   in the knowledge base.

2. The chatbot repeatedly responds:
   "What word would you like to teach me?"

3. When asked "What have I taught you so far?",
   the assistant fails to recall saved knowledge.

4. Conversations feel scripted and repetitive.

5. Earlier Groq incomplete response error should
   remain covered by regression tests.

Investigate the actual root causes and implement
the following improvements.

1. CONVERSATION INTENT

Distinguish between:

- Greeting and general conversation
- Starting a teaching session
- Teaching vocabulary
- Teaching sentences
- Teaching grammar
- Teaching multiple entries
- Knowledge recall
- Correcting previous knowledge
- Answering a previous question
- Confirmation and cancellation

Do not treat every message as a new lesson.

2. NATURAL CONVERSATION

Use the LLM to generate contextual, natural
conversational responses.

Avoid repetitive hardcoded questions.

Allow the LLM to respond conversationally even
when there is no structured lesson to extract.

Retain deterministic validation and safe fallback
messages for errors.

Remember what the user is currently teaching,
the last question asked, recent relevant messages,
active drafts and selected language.

Do not repeatedly ask for information that the
user has already supplied.

Ask one meaningful follow-up question at a time.

Never invent target language translations.

3. MULTIPLE KNOWLEDGE EXTRACTION

Remove the one-lesson-only limitation.

Support extracting multiple vocabulary entries,
sentences or grammar rules from a single message.

Return structured candidate arrays validated
through Pydantic.

Display multiple editable confirmation cards.

Provide:
- Confirm All
- Confirm individually
- Edit
- Cancel

Detect duplicates individually.

Preserve unconfirmed drafts across turns.

Do not silently discard previously extracted
entries when another message arrives.

Report how many entries were saved, already
existed or require clarification.

Ensure repeated confirmation cannot duplicate data.

4. KNOWLEDGE RECALL

Implement database-grounded responses for questions
such as:

- What have I taught you?
- What words do you know?
- Show me all the sentences.
- How many words have you learned?
- What does this word mean?
- What grammar rules do you know?

Retrieve actual current confirmed knowledge from
the selected language database.

Use deterministic database queries for counts,
lists and exact lookups.

Do not depend on the LLM's internal memory for
these answers.

Support knowledge recall across new conversations.

Do not hallucinate missing information.

5. CONTEXT MANAGEMENT

Support conversations such as:

User: I want to teach you a new word.
AI: How do you say food in your language?
User: [native speaker answer]

The AI must associate the answer with food,
without asking for the English meaning again.

Maintain structured conversation state and
use bounded relevant history.

Preserve spelling and grammatical context.

6. GROQ RELIABILITY

Use appropriate JSON response structure with
optional fields and safe defaults.

Handle missing fields, malformed JSON, truncation,
timeouts and rate limits.

Avoid unnecessary API calls for database lookups.

Do not expose credentials or private conversations.

7. TEST AND REVIEW

Add regression tests covering all reported issues.

Test multiple words in one message and multiple
words taught across consecutive messages.

Verify all confirmed entries are persisted.

Test natural follow-ups, short answers, duplicate
handling and knowledge recall across sessions.

Use synthetic data for automated tests.

Run limited live Groq tests with fictional data
to verify actual conversational behaviour.

Preserve existing database records and back up
before any migration.

8. EVIDENCE

Document this as a real user testing and
product refinement stage.

Create:
evidence/stage-03b1-conversation-improvements.md

Update existing evidence, roadmap and model usage.

Reuse automated screenshot capture.

Record actual issues, root causes, fixes and
verification results.

Do not commit or push automatically.

Provide implementation summary, live test results,
known limitations and manual retesting steps.
```
