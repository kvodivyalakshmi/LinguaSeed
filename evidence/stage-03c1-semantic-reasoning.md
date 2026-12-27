# Stage 03C.1 Semantic reasoning

**Verification date** 2026-12-27

## Understand

The speaker reported five failures during manual testing. The original model completions were unavailable. The review below describes the routing paths found in Stage 03C and the observed behavior of fictional equivalents. No private thread was sent for testing.

| Reported behavior | Cause in the previous implementation | Change |
| --- | --- | --- |
| A request to frame a sentence around one word missed the word. | The sentence parser captured a count and gender but had no requested-word field. Some phrasings bypassed the generation path altogether. | The model identifies the target form. The server verifies its presence in every result and asks for a bilingual example when support is missing. |
| A request to learn one sentence lost the previous goal. | The last request was not stored as structured constraints. | The thread retains the goal, and the model can repeat, adapt or request another example. |
| A mistyped translation request missed its intent. | The prior parser required a narrow English question form. | The prompt distinguishes an English phrase to translate from a request to compose a new example. |
| A why question was treated as a correction. | Feedback detection matched a contrast word before the model saw the question. | Explanation is a separate intent with a prediction index and source selection. It does not create a correction draft. |
| A request for five produced repetitive substitutions. | The generator filled the first template before considering other sources. | The model can propose varied constructions in the same turn. The server groups candidates by supporting structure and takes one from each group before repeating a structure. |

## Plan

Use one structured Groq request for an ordinary turn. Keep exact known matches, recall and explicit review local. Preserve the existing knowledge service, scoped revision checks and confirmation transaction. Test the model with fictional examples and the application with a disposable database.

## Build

- `backend/app/conversation/provider.py` combines conversational intent, objective, entities, requested words, count, context, gender, source indexes, follow-up action, teaching candidates and predictions in the Pydantic turn result. The prompt uses fictional examples and omits schema display metadata. The first response is capped at 1,400 tokens. A recoverable output error allows one retry capped at 2,000 tokens.
- `service.py` retains the previous goal and sends up to ten recent messages, five recent predictions, supporting indexes, recent confirmed corrections, active clarification, draft summaries and relevant confirmed excerpts. The knowledge budget is 12,000 UTF-8 bytes. A question about a prediction uses the stored card, its references and matching rule explanation. The learner identifies uncertainty around alternatives.
- `prediction.py` checks source indexes, scripts, token support, confirmed sentence or grammar evidence, requested words, gender and context. It retains local construction for supported rules. Exact matches have priority. A model suggestion backed only by isolated words is rejected.
- `recall.py` narrows shortcuts to direct lookup requests. `feedback.py` handles edits after the intent decision. `api.py` reports intent and origin without message bodies. The response origin is `llm`, `retrieval`, `rules` or `fallback`, with individual card origins retained.
- No model response can confirm a lesson. Existing review controls and revision history remain in use.

## Test

| Command | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short` | 108 passed, including 19 new semantic cases. One existing Starlette deprecation warning. |
| Frontend `npm.cmd test` | 9 passed. |
| `npm.cmd run typecheck` and `npm.cmd run build` | Passed. |
| `npm.cmd run test:e2e` | 5 Edge workflows passed. |
| `npm.cmd run evidence:capture -- stage-03c1.spec.ts` | One fictional workflow passed. Four 1440 × 900 PNGs published. |

The new cases cover paraphrases, word constraints, omitted information, follow-up after a shortfall, repeated and new examples, a gender-specific variant, explanation during an open correction, invalid sources and diversity across three confirmed patterns. The earlier prediction tests now mock a single semantic turn and still check confirmation, correction and failure recovery.

### Live Groq verification

The configured `openai/gpt-oss-120b` was tested with fictional vocabulary and one confirmed fictional pattern. The first specific-word request produced a matching card. Its follow-up changed the requested word. A mistyped translation was initially classified as generation. The explanation request cited the correct rule and produced no draft.

The revised prompt preserved the requested word in the repeated sentence and correctly classified the mistyped translation, producing a card with the requested English meaning. Two requests hit HTTP 429 during the checks. The runs stopped at the rate limit. Later checks used separate requests. There was no automatic rate-limit retry. These checks establish behavior for individual examples. Paraphrase coverage and the five-sentence diversity check used mocked responses.

## Review

An early regression run found a missing count in a legacy prediction response. Direct numeric requests now retain their count when the provider omits it. A screenshot assertion also matched hidden reference links. Scoping the assertion to the latest assistant message resolved it.

The database was backed up using the SQLite backup API before implementation at `local-data/backups/pre-03c1-20261227T052758033497Z.sqlite3`. The existing JSON column accommodated the new fields without a migration. All rows matched the backup. Integrity and foreign-key checks passed.

| Table | Preserved rows |
| --- | ---: |
| languages | 1 |
| knowledge_entries | 20 |
| knowledge_revisions | 21 |
| knowledge_contributions | 21 |
| knowledge_forms | 1 |
| knowledge_attributes | 41 |
| conversations | 2 |

The two threads loaded with 34 and 27 messages. The database held nine words, ten sentences and one grammar rule. The tests and screenshots used disposable records.

## Document

The [architecture](../docs/architecture.md), [roadmap](../docs/roadmap.md), [README](../README.md), [evidence index](README.md) and [model log](model-usage.md) record the change. The [Stage 03C report](stage-03c-active-learning.md) describes the preceding workflow.

## Ship

Restart the backend and refresh the frontend. Ask for a sentence using a known word, ask for the same one again, and ask why the learner selected a form. Check that the explanation cites a lesson and leaves the cards unchanged. Then ask for an English phrase with a typo in the request. Confirm a prediction only after reviewing the wording.

Semantic interpretation can still fail. The server checks evidence and constraints but cannot establish fluency. A single supported template can still yield similar examples. Gender and context require matching evidence. Unrecognized requests depend on Groq availability. Exact lookup and manual forms remain local, and direct generation commands can use supported rules when the provider is unavailable.

## Automate

The [Edge scenario](../frontend/evidence-capture/stage-03c1.spec.ts) uses the shared capture helper, a fictional provider and a temporary database. It checks the repeated card, explanation without feedback, exact retrieval and the unchanged count before publishing.

### Automated gallery

![Requested word](screenshots/stage-03c1/01-specific-word.png)

![Contextual follow-up](screenshots/stage-03c1/02-follow-up.png)

![Explanation with confirmed evidence](screenshots/stage-03c1/03-explanation.png)

![Translation from a confirmed lesson](screenshots/stage-03c1/04-translation.png)

## Stage 03C.2 free-tier reliability refinement

**Verification date** 2026-12-27

### Test and review

Manual testing exposed a rate limit on “How many words are available in the knowledge base now?” The earlier lookup accepted only a narrow set of literal count phrases, so the request reached Groq. A read-only check with no provider returned **11 confirmed words** for that exact question. The local path uses the selected language’s current eligible revisions. It handles normalized counts, lists, saved-word checks and exact meanings. Qualified questions still use semantic routing.

The Groq adapter honors positive Retry-After seconds and future HTTP dates. The API exposes the remaining seconds to the browser. During the cooldown the provider rejects new inference attempts locally, while database lookups, direct rule construction and forms remain available. The chat retains the failed message and displays a countdown only for a valid delay. A different local query can be sent while waiting, and Restore message brings back the original. The countdown never resends automatically. The browser and provider guard against overlapping submissions. An unsupported sentence request now names the word and asks for a relevant example.

| Verification | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short` | 120 passed, including 12 new reliability cases. Existing Starlette deprecation warning. |
| Frontend `npm.cmd test` | 12 passed, including countdown, message recovery and overlapping submissions. |
| `npm.cmd run typecheck` and `npm.cmd run build` | Passed. |
| `npm.cmd run test:e2e` | 5 Edge workflows passed. |

All provider responses in this refinement were mocked. The pre-change SQLite backup is `local-data/backups/pre-03c2-20261227T093321980117Z.sqlite3`. Every existing row matched after verification, including 24 entries (11 words, 12 sentences and one rule), 25 revisions, 25 contributions, one form, 55 attributes, and three conversations with 84 messages. Integrity and foreign-key checks passed. No schema change was needed.

The cooldown is local to the running API process. If Groq supplies no reliable retry time, the learner displays a manual retry message. The failed input is retained in the open chat.

## Original Stage 03C.1 request

Private language forms and the language name in the examples are omitted.

```text
Project: LinguaSeed AI
Stage 03C.1: Semantic Understanding and
Conversational Intelligence Refinement

Read AGENTS.md, existing conversation services,
prediction.py, feedback.py, recall.py, provider.py,
knowledge services and Stage 03C evidence.

Preserve all existing data and functionality.

OBJECTIVE

Improve conversational intelligence by allowing
the LLM to understand user intent semantically.

The current implementation relies too heavily on
regular expressions, keyword matching, fixed
responses and deterministic conversation routing.

Do not solve these issues by expanding keyword
lists or adding more hardcoded responses.

1. REAL USER FAILURES

The following queries failed during manual testing.

A. "Can you frame sentence with [private word] and with
existing db?"

Expected: Understand sentence generation involving
a specific word. If knowledge is insufficient,
explain what is missing and ask a relevant question.

B. "I wanted to learn one sentence"

Expected: Understand the previous conversational
context and continue the requested activity.

C. "how to i say I want milk in [language]"

Expected: Understand translation intent despite
the grammatical mistake.

D. "why did you use [private word] instead of [private word] in the
previous sentence"

Expected: Explain the previous prediction using
supporting knowledge. Do not mistake this for
a correction request.

E. Asking for five new sentences produced four
mechanical substitutions of the same pattern.

Expected: Diverse, meaningful sentences wherever
supported by available knowledge.

Use these as regression scenarios without
hardcoding the answers.

2. SEMANTIC INTENT UNDERSTANDING

Use Groq to understand ambiguous and natural
language requests before routing application logic.

Support intents including:

- General conversation
- Teaching
- Translation
- Sentence generation
- Knowledge recall
- Explanation
- Grammar discussion
- Correction
- Confirmation
- Clarification
- Contextual follow-up

Return structured intent information including
relevant entities, requested words, sentence count,
referenced previous prediction and user objective.

Use deterministic shortcuts only for unambiguous
operations where they cannot override user intent.

Do not assume that mentioning a previous sentence
means the user wants to correct it.

3. NATURAL CONVERSATION

Allow the LLM to generate natural responses.

The assistant should behave like an intelligent,
curious language learner.

The user is the native speaker and expert.

Understand informal English, spelling mistakes,
abbreviations and conversational follow-ups.

Avoid repetitive generic fallback responses.

Do not force every conversation into a lesson.

Answer the actual question before asking another.

Do not ask for information already available.

4. CONTEXTUAL MEMORY

Provide relevant recent conversation messages,
current topic, previous predictions, supporting
knowledge, active drafts and confirmed corrections.

For small knowledge bases, include relevant
confirmed vocabulary, sentences and grammar.

Resolve references such as:

- previous sentence
- that word
- why did you use this
- another example
- same sentence
- instead of that
- what about female speakers

Preserve conversation continuity while keeping
API token consumption bounded.

5. EXPLANATION AND REASONING

When asked why a word or grammatical construction
was used, explain using the actual supporting
knowledge and previous prediction.

Distinguish confirmed grammar from inferred patterns.

If evidence is insufficient, acknowledge uncertainty
and ask the native speaker for clarification.

Never present unsupported linguistic claims as facts.

6. IMPROVED SENTENCE GENERATION

Respect user constraints such as specific words,
gender, context and requested sentence count.

Combine confirmed grammar, vocabulary, examples
and LLM reasoning.

Prefer meaningful everyday sentences.

Avoid mechanically substituting every available
noun into the same template.

Prioritize sentence diversity and naturalness.

If a requested word lacks sufficient grammatical
context, explain the limitation naturally.

Return fewer predictions when necessary.

Preserve supporting references and feedback cards.

7. RESPONSIBILITY SEPARATION

LLM responsibilities:
- Semantic understanding
- Conversational reasoning
- Contextual explanations
- Language knowledge extraction
- Candidate generation

Python responsibilities:
- Database retrieval
- Validation
- Duplicate detection
- Confirmation and persistence
- Revision history
- Knowledge isolation
- Reference verification

Never allow model output to directly execute
database operations or bypass confirmation.

8. FREE-TIER OPTIMIZATION

Continue using existing Groq configuration.

Prefer a single structured LLM call per ordinary
conversation turn where practical.

Avoid unnecessary repeated inference requests.

Retain local exact knowledge lookup, manual
teaching and supported rule-based fallback.

Handle rate limits gracefully.

No paid API services.

9. TESTING AND EVIDENCE

Test all five reported failures and additional
paraphrased variations.

Verify that different phrasings of the same
request produce consistent intent.

Test explanation versus correction classification,
conversation continuity and specific-word requests.

Use mocked tests and limited live Groq verification
with fictional language data.

Add privacy-safe diagnostic information showing
whether a response originated from the LLM,
local retrieval, rules or fallback.

Run existing regression tests and frontend build.

Reuse automated evidence screenshots.

Create evidence/stage-03c1-semantic-reasoning.md.

Document actual failures, root causes,
architectural changes and verification results.

Preserve private data and existing knowledge.

Do not commit or push automatically.

Complete implementation and provide actual
test results, remaining limitations and manual
retesting instructions.
```
