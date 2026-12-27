# Stage 03C Conversational reasoning and active learning

**Implementation and live checks** 2026-12-26

**Documentation and verification after restart** 2026-12-27

For the subsequent semantic routing and follow-up changes, see [Stage 03C.1](stage-03c1-semantic-reasoning.md).

## Understand

A speaker requested at least five new sentences and received a promise followed by an unrelated clarification. In a second interaction the learner treated an English explanation of a correction as target text. The examples in this report use a fictional language. The original provider replies were unavailable.

## Plan

The speaker decides what becomes knowledge. Route known requests locally and separate conversational intent, teaching, and prediction. Keep predictions and feedback in the conversation until an explicit review saves a contribution. Use existing Groq configuration, current confirmed entries and a disposable database for tests.

## Build

- `backend/app/conversation/prediction.py` resolves requests, retrieves exact matches, substitutes typed slots, validates model proposals and suggests grammar hypotheses. A confirmed pattern needs a matching English template or a bilingual example that aligns on both sides. Only matching words in the same script and category can fill the slot. No pattern is executed.
- `feedback.py` separates replacement forms, English explanations and glosses. It supports removal, spelling alternatives and speaker gender. A feedback record preserves the original text, the teacher's note and the confirmed revision reference.
- `service.py` handles local requests before asking the provider. Context includes the current topic, last question, pending clarification, recent drafts, ten recent messages and five recent predictions. Relevant confirmed excerpts are ranked first within a 12,000-byte knowledge budget.
- `provider.py` uses distinct JSON schemas for conversation and prediction. Pydantic checks shapes. The service checks references, word support, scripts, gender and duplicates. Model outputs remain tentative. Provider failures report a status and processing failures report an exception class without payloads.
- `api.py` adds a language-scoped, versioned feedback route. The existing transaction commits the reviewed entry and conversation update together. Confirmed corrections become available to new sessions through the current-revision query.
- `frontend/src/PredictionCard.tsx` and the chat show the origin, English meaning, supporting revisions and feedback controls. The grammar editor accepts an optional English pattern.

## Test

| Check | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short` | 89 passed. The existing Starlette deprecation warning appeared. |
| `python -m pip check` and `python -m alembic check` | No broken requirements or pending schema changes. |
| Frontend `npm.cmd test` | 9 passed. |
| `npm.cmd run typecheck` and `npm.cmd run build` | Passed. |
| `npm.cmd run test:e2e` | 5 Edge workflows passed, including feedback on a 375-pixel viewport. |
| `npm.cmd run evidence:capture -- stage-03c.spec.ts` | 1 scenario passed. Six screenshots published. |

The 14 new backend cases cover the reported generation request and a fictional equivalent of the correction, including selection from a batch. They check reference validation, grammar hypotheses, gender, cross-language isolation, explicit confirmation, revision history, duplicate prevention, shortfalls, extended context, network failure, rate limits and safe diagnostics. Prior tests cover Groq JSON errors and bounded retry. The browser runner emitted the existing terminal-color warning.

### Live Groq checks

Three fictional requests used the configured `openai/gpt-oss-120b` through the existing SDK. A greeting produced a conversational response without a draft. With one bilingual example and two additional words the learner returned one confirmed example and explained the shortfall. With two aligned examples and a remaining noun the learner returned one AI prediction, with two valid references and the expected fictional target and English gloss. No live check wrote to SQLite or sent private material.

### Local verification

A read-only check of the reported five-sentence request against the permanent database used no provider. The result contained four new rule-based predictions and one confirmed example, with no clarification or draft. A separate disposable fixture with six eligible nouns and one previously taught sentence returned five distinct new predictions without a network call.

## Review

The prior provider could promise sentences in its conversational reply, but its schema had no prediction output. The service prioritized missing fields in a teaching candidate and replaced the reply with a clarification. The new route builds the result before reporting its count.

The previous grounding check accepted any speaker substring as potential target text. It lacked structured predictions to identify the expression being corrected. Feedback now uses the referenced prediction, an explicit form, or a matching English gloss to select the item. A correction can include an explanation without adding it to the target form.

An early test run uncovered a local name collision in the request router. Renaming the parser resolved the error. The final runs passed. Screenshot review also led to a clearer status for confirmed predictions.

### Preservation

SQLite's backup API created `local-data/backups/pre-03c-20261226T170008035750Z.sqlite3` before implementation. Both copies passed integrity and foreign-key checks. Every existing row matched the backup. The existing JSON column allows older threads to load without a migration.

| Table | Preserved rows |
| --- | ---: |
| languages | 1 |
| knowledge_entries | 15 |
| knowledge_revisions | 16 |
| knowledge_contributions | 16 |
| knowledge_forms | 1 |
| knowledge_attributes | 34 |
| conversations | 1 |

All 34 messages loaded. The comparison was repeated on 2026-12-27. The database retained eight words, six sentences and one grammar rule at revision `0004`.

## Document

The [README](../README.md), [architecture](../docs/architecture.md), [database design](../docs/database-design.md), [roadmap](../docs/roadmap.md), [evidence index](README.md) and [model log](model-usage.md) describe the changes.

## Ship

Restart the local API and refresh the frontend. The project uses the existing Groq SDK and local SQLite. No paid dependency, migration, deployment, commit or push was introduced.

The local constructor handles a single noun, verb or adjective slot. It skips unsupported patterns and explicit exceptions. Hypotheses require two aligned examples and speaker confirmation. A generation request can display up to 20 new and retrieved results together. Token support cannot establish grammatical correctness. Ambiguous feedback may need a specific card. Confirmed corrections take priority for matching meanings, but one correction does not rewrite a general rule. Existing unstructured chat messages remain readable without retroactive prediction cards.

## Automate

The [capture scenario](../frontend/evidence-capture/stage-03c.spec.ts) uses the shared gallery helper, a disposable API and fictional data. It verifies five cards, a correction, zero saved sentences before confirmation, persisted history and exact retrieval in a new thread.

### Automated gallery

![Five requested sentences](screenshots/stage-03c/01-predictions.png)

![Supporting knowledge](screenshots/stage-03c/02-references.png)

![Teacher feedback](screenshots/stage-03c/03-correction.png)

![Review before saving](screenshots/stage-03c/04-review.png)

![Original and confirmed correction](screenshots/stage-03c/05-feedback-history.png)

![Retrieval in a new conversation](screenshots/stage-03c/06-retrieval.png)

## Original Stage 03C request

Private target-language examples are omitted from the public copy.

```text
Project: LinguaSeed AI
Stage 03C: Conversational Reasoning and Active Learning

Read AGENTS.md, README.md, architecture, conversation
services, AI provider, knowledge services and evidence.

Stage 03B.1 is complete. Preserve existing data,
conversations, functionality and revision history.

OBJECTIVE

Create a natural conversational AI learner that
understands native speakers, remembers confirmed
knowledge, constructs simple sentences and learns
from human corrections.

The user is the teacher. AI is the learner.

The competition MVP must operate entirely using
Groq Free Tier and existing local infrastructure.

1. REPORTED USER ISSUES

User requested:
"Can you create new sentences with existing
knowledge, at least 5 sentences?"

AI promised five sentences but returned an
unrelated clarification question.

Another example:

[Private language example omitted. The learner treated an English note about removing a word as a target expression.]

Investigate root causes and add regression tests.
Do not hardcode these examples or their answers.

2. CONVERSATIONAL INTELLIGENCE

Separate conversational reasoning from structured
knowledge extraction.

Do not force every message into a teaching workflow.

Support:
- Natural conversation
- Teaching multiple entries
- Knowledge recall
- Sentence generation
- Translation attempts
- Corrections and explanations
- Grammar pattern discussion
- Contextual follow-up questions

Understand informal English, spelling mistakes,
short answers and corrections.

Avoid repetitive hardcoded responses and unrelated
clarification questions.

Remove unnecessarily restrictive response filters
while preserving data integrity.

3. HYBRID INTELLIGENCE ARCHITECTURE

Combine:

- SQLite knowledge retrieval
- Deterministic Python logic
- Confirmed grammar templates
- Rule-based sentence construction
- Groq LLM reasoning
- Human confirmation

Use deterministic logic for exact lookups,
knowledge counts, lists and duplicate detection.

Use the LLM for natural conversation, contextual
understanding and complex predictions.

Keep the AI provider replaceable.

4. CONTEXT AND MEMORY

Maintain relevant conversation history, user intent,
recent predictions, active topics, unresolved
questions and confirmed corrections.

Retrieve confirmed vocabulary, sentences and
grammar through existing knowledge services.

For small knowledge bases, include all relevant
confirmed knowledge within a safe token budget.

Do not rely solely on the last six messages.

Keep languages isolated.

5. SENTENCE GENERATION AND TRANSLATION

Enable AI to construct new sentences using
confirmed vocabulary, examples and grammar.

Support requests for multiple sentences.

Implement safe grammar template substitution
using explicitly confirmed applicable patterns.

Example pattern:

[Private template literals omitted] + [noun] + [omitted]

Treat templates as data, never executable code.

Do not hardcode language-specific rules.

Distinguish:
- Retrieved confirmed knowledge
- Rule-based predictions
- LLM-generated predictions

Return the requested number of distinct sentences
when sufficient knowledge exists.

If insufficient, provide supported results and
explain what additional knowledge is needed.

Show English meaning, target language prediction
and supporting knowledge references.

Never present predictions as verified facts.
Never automatically save predictions.

6. HUMAN FEEDBACK AND LEARNING

Provide prediction feedback controls:

- Correct
- Needs correction
- Alternative expression
- Skip

Understand natural corrections referring to
previous AI responses.

Distinguish English explanations from target
language expressions.

Support feedback such as:

"Remove the first word"
"Both spellings are correct"
"This is used only by female speakers"

Preserve previous predictions and corrections.

Save accepted or corrected knowledge only after
explicit human confirmation.

Apply confirmed corrections in future predictions.

7. BASIC GRAMMAR DISCOVERY

Identify possible grammatical patterns from
confirmed examples where practical.

Present patterns as hypotheses and ask the
native speaker for confirmation.

Do not generalize rules from insufficient data.

Advanced grammar discovery is optional.

8. FREE-TIER OPTIMIZATION

Continue using existing Groq configuration.

- No paid AI services.
- No additional API subscriptions.
- Minimize unnecessary LLM requests.
- Avoid repeated API calls for known answers.
- Limit context and response token usage.
- Handle rate limits and network failures.
- Keep local knowledge retrieval and manual
  teaching operational without Groq.
- Never expose credentials.

9. USER INTERFACE

Preserve existing UI and branding.

Add prediction cards, feedback controls and
collapsible supporting knowledge references.

Keep casual conversations free of unnecessary
forms and confirmation cards.

10. TESTING AND EVIDENCE

Back up the database before migrations.

Test:

- Both reported conversation failures
- Natural conversation and context retention
- Multiple sentence generation
- Grammar template substitution
- Insufficient knowledge handling
- Gender-dependent expressions
- Correction retention across sessions
- Prediction confirmation
- Offline fallback and rate limits
- Existing functionality

Use mocks and limited live Groq tests with
fictional data.

Add privacy-safe diagnostics to distinguish
LLM failures from backend processing failures.

Run regression tests, TypeScript checks,
production build and browser tests.

Reuse automated screenshot collection.

Create evidence/stage-03c-active-learning.md.

Update architecture, roadmap, README, model usage
and competition lifecycle evidence.

Document actual problems, decisions, fixes,
test results and remaining limitations.

11. CONSTRAINTS

Do not reset existing databases.
Do not introduce paid APIs.
Do not fabricate translations or test results.
Do not implement MCP or language pack export yet.
Do not commit or push automatically.

Prioritize reliable basic functionality over
advanced features.

Complete the implementation and provide:

- Implementation summary
- Root causes and fixes
- Database preservation results
- Automated and live test results
- Windows CMD startup commands
- Manual testing checklist
- Evidence updates
- Known limitations
```
