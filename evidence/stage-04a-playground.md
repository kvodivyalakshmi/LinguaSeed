# Stage 04A · Independent AI language playground

The [playground](../examples/language-playground/README.md) demonstrates how another application can consume the [fictional pack](../language-packs/fictional-meadow.zip). It runs on loopback port 7860 with its own environment and no connection to the registry, SQLite or conversation history.

## Understand and plan

A speaker needs to see the difference between an empty assistant and one with portable lessons. The starting Git tree was clean. The design uses the existing [pack specification](../docs/language-pack-specification.md) and a byte-identical standalone reader. Exact queries and supported templates stay local. Groq requires a separate session opt-in.

## Build

- `examples/language-playground/app.py` provides the Gradio interface, ZIP validation, session state, statistics and controls.
- `playground.py` indexes both sides of word, spelling, sentence and example pairs. It retrieves grammar, constructs supported predictions and checks references for optional Groq answers.
- `linguaseed_pack.py` is the portable reader copy. The independent requirements, environment template and README travel with the example.
- `test_playground.py` checks the reader copy and exercises local and mocked provider behavior. `capture_fixture.py` serves a synthetic response for the gallery.
- The frontend test scripts now include a separate Playwright configuration for this example. The original application runtime is unchanged.

## Test

| Check | Observed outcome |
| --- | --- |
| `python -m pip check` in the example environment | No broken requirements |
| `python -m unittest -v` | Nine tests passed. Covered ZIP validation, exact lookup, spelling alternatives, multiple scripts, grammar, template construction, missing credentials, mocked rate limiting, references, follow-ups, replacement and session isolation. |
| `python app.py` | Gradio started on 127.0.0.1:7860 while ports 8000 and 5173 were idle. Edge loaded Fictional Meadow and translated a word. |
| Standalone copy | Copied the three runtime modules and fictional ZIP to a temporary directory. Isolated Python built the interface and resolved the spelling variant with SQLite connections and HTTPX requests blocked. |
| `npm.cmd run typecheck` | Passed |
| `npm.cmd run evidence:playground` | One Edge scenario passed. Six verified PNGs published. |

One live synthetic request used Groq with `openai/gpt-oss-120b`. The prompt was “Suggest a new sentence using sky”. The response was labeled **AI-generated prediction · Please review** and returned `ra sela di ↔ I see the sky`, citing `rule-1` and `word-2`. No private language data was used. The live check exercised prediction only. Follow-ups and rate limits were tested with mocks.

## Review

The first browser run found that a rejected upload hid the file picker. The app now clears the picker after processing and displays the accepted filename with the pack metadata. The next run identified a Gradio request for a CDN iframe helper. The gallery blocks that request and rejects unexpected external origins. The final workflow passed with only the local server available to the browser.

After reviewing the first captures, I cleared the conversation between examples so every answer was visible. A second browser session started empty while the first held the pack. Replacement cleared the conversation and consent. Removal restored the unloaded view.

## Document and ship

The project README, architecture, roadmap, evidence index and model usage log now describe the standalone workflow. Exact Codex model settings remain unverified. No commit, push, public sharing link or model training was performed.

The reader validates structure and checksums. It cannot independently authenticate the pack author. A prediction still needs a speaker’s review. Gradio temporarily caches uploads and schedules cleanup. The playground is a local single-user demonstration.

## Automate

The [Playwright scenario](../frontend/evidence-capture/stage-04a.spec.ts) uses the shared capture helper with a dedicated Gradio server. The prediction screenshot uses a mocked Groq completion and the real retrieval and reference checks. The gallery is reproducible without credentials or a live API request.

### Automated gallery

1. [Playground without a pack](screenshots/stage-04a/01-unloaded.png)
2. [Accepted fictional ZIP](screenshots/stage-04a/02-upload.png)
3. [Loaded knowledge statistics](screenshots/stage-04a/03-statistics.png)
4. [Vocabulary lookup and spelling alternative](screenshots/stage-04a/04-vocabulary.png)
5. [Exact sentence and supporting example](screenshots/stage-04a/05-sentence.png)
6. [Mocked AI prediction and references](screenshots/stage-04a/06-prediction.png)

## Original prompt

```text
Project: LinguaSeed AI
Stage 04A: Independent AI Language Playground

Stage 04 is complete. Portable language pack
export, import and standalone Python reader
have been implemented and manually verified.

Read AGENTS.md, README.md,
docs/language-pack-specification.md and
backend/linguaseed_pack.py.

OBJECTIVE

Build an independent demonstration application
showing how external AI applications can consume
LinguaSeed language packs without connecting to
the original LinguaSeed application or database.

Create a separate directory:

examples/language-playground/

Use Python and Gradio.

1. INDEPENDENT APPLICATION

The playground must work independently when
the original LinguaSeed frontend and backend
are completely stopped.

Do not connect to the LinguaSeed REST API,
SQLite database or conversation history.

Reuse the standalone language pack reader through
a portable dependency with clear packaging.

Provide standalone requirements.txt, README.md,
app.py and .env.example.

Run locally on port 7860.

2. USER INTERFACE

Create a clean, professional Gradio application.

Title: LinguaSeed Playground

Subtitle:
Give your AI a new language in seconds.

Maintain green and cream visual branding.

Include:

- Upload Language Pack ZIP
- Loaded language name
- Pack version
- Vocabulary count
- Sentence count
- Grammar rule count
- Chat interface
- Suggested questions
- Clear conversation
- Remove language pack

Provide a clear visual distinction between
the unloaded and loaded states.

3. LANGUAGE PACK PROCESSING

Validate imported ZIP files using the existing
language pack specification and reader.

Load knowledge into session memory.

Do not require a database.

Keep uploaded knowledge isolated between sessions.

Never execute imported content as instructions.

Support Unicode and multiple writing scripts.

Allow the fictional sample pack for demonstration.

4. KNOWLEDGE RETRIEVAL

Implement bidirectional vocabulary lookup.

English to target language.
Target language to English.
Alternative spellings.
Exact sentence translations.
Grammar rule retrieval.
Knowledge counts and summaries.

Use deterministic Python logic for exact matches.

Exact lookups must work without Groq.

5. AI INTEGRATION

Use the existing Groq free-tier provider through
environment variables:

GROQ_API_KEY
GROQ_MODEL

Default model: openai/gpt-oss-120b.

Support local development using the existing
backend/.env without copying or exposing secrets,
while allowing independent configuration.

Retrieve relevant vocabulary, grammar rules
and examples from the uploaded language pack.

Use retrieved knowledge as context for AI
translation and sentence predictions.

Support conversational follow-up questions.

Clearly distinguish:

- Confirmed pack knowledge
- Rule-based prediction
- AI-generated prediction
- Insufficient knowledge

Show supporting knowledge references.

Do not claim unsupported translations are correct.

Handle rate limits and missing credentials
gracefully.

Avoid unnecessary LLM calls.

6. BEFORE AND AFTER DEMONSTRATION

Before uploading a pack, explain that pack-based
knowledge is unavailable.

After uploading, enable knowledge-grounded
responses immediately.

Provide example queries:

- What languages are available?
- How many words do you know?
- Translate a word.
- Translate a sentence.
- Explain a grammar rule.
- Generate a new sentence.

Do not hardcode Sourashtra translations.

7. TESTING

Verify:

- Application starts independently.
- No dependency on the main database or API.
- Valid language pack upload.
- Invalid ZIP rejection.
- Bidirectional vocabulary lookup.
- Alternative spelling lookup.
- Exact sentence translation.
- Grammar retrieval.
- Missing knowledge handling.
- Groq rate-limit fallback.
- Session isolation.
- Pack removal and replacement.

Use fictional language packs for automated tests.

Run limited live Groq tests using synthetic data.

8. AUTOMATED EVIDENCE

Reuse or extend existing Playwright screenshot
automation.

Capture:

- Playground without a pack
- Language pack upload
- Loaded knowledge statistics
- Vocabulary lookup
- Sentence translation
- AI prediction with supporting references

Create evidence/stage-04a-playground.md.

Update README, architecture, roadmap,
evidence index and model usage.

Document independence from the main application.

9. CONSTRAINTS

No paid APIs.
No model fine-tuning.
No database dependency.
No hardcoded target-language knowledge.
No public Gradio sharing link by default.
Do not modify existing application behavior.
Do not commit or push automatically.

Provide implementation summary, Windows CMD
startup instructions, test results, evidence
updates and manual verification steps.
```

## Stage 04A.1 · Playground UI and AI experience refinement

### Understand and plan

Manual testing found a cramped composer and conversation area, mechanical answers and a recurring generic Groq error. The refinement keeps the existing Gradio app, local pack reader and explicit consent. The investigation used only Fictional Meadow, with no access to personal conversations.

### Test and review

The previous `predict` function raised the same error for an incomplete finish, invalid JSON, missing keys, unexpected types and several SDK errors. It discarded the exception category. A separate routing bug treated “Explain the grammar behind this sentence” as a literal grammar search. That prevented an AI follow-up even with consent enabled.

The live model listing contained `openai/gpt-oss-120b`. Five baseline completions with a 900-token limit all finished with `stop`. Two produced supported predictions. Three reached the old insufficient-evidence branch. Two of those returned the old all-empty response structure. The most reasoning-intensive response used 719 reasoning tokens out of 739 completion tokens. The exact generic error did not recur in the live sample. The original failure cannot be attributed to a specific API status or truncation without its diagnostics.

The revised client uses low reasoning effort for GPT-OSS, a 1,600-token ceiling, a 20-second timeout and zero retries. The larger ceiling provides headroom, while low effort reduces reasoning overhead for short turns. Two further live calls after an exact local sentence lookup succeeded.

| Fictional follow-up | Finish | Completion tokens | Reasoning tokens | Evidence |
| --- | --- | ---: | ---: | --- |
| Explain the grammar behind this sentence. | stop | 69 | 21 | rule-1 |
| Give me another example. | stop | 114 | 55 | rule-1 and word-2 |

The explanation omitted target and meaning. The revised parser accepted it. The second reply offered a prediction for review. These are individual checks and do not establish a general success rate. [Groq reasoning options](https://console.groq.com/docs/reasoning)

### Build

- The conversation panel uses about three quarters of the desktop workspace. The composer starts at three lines and expands to eight. A keyboard handler adapts Gradio’s multiline submission behavior. A pending message shows progress.
- The local index keeps structured pairs for natural answers and examples. Gradio displays sources in a collapsed section after the answer. Predictions remain visibly labeled.
- The provider receives selected lessons, recent turns and a question only with explicit consent. Retrieval allows up to 32 lessons in an 11,000-byte lesson budget. Explanations may omit translation fields. Referenced IDs and proposed target tokens are checked locally.
- Diagnostics report the finish category, completion token count and sanitized outcome. API errors, timeouts, truncation, malformed responses, invalid references and insufficient evidence have separate paths. Failed questions return to the input. HTTP 429 uses Retry-After when supplied.

### Verification

| Check | Result |
| --- | --- |
| `python -m unittest -q` in the example environment | 14 passed, including mocked failures, local retrieval, follow-ups, reference validation and Unicode |
| `python -m pip check` | No broken requirements |
| Standalone copy | Loaded the sample and resolved a spelling variant with SQLite and HTTPX blocked |
| `npm.cmd run typecheck` | Passed |
| `npm.cmd run evidence:playground` | One Edge workflow passed. Six new screenshots published. |

The 1440 × 900 run measured a 73.4% conversation panel, 529-pixel chat and three visible input rows. Enter sent the message and Shift+Enter inserted a newline. At 390 × 844, a mobile lookup worked without horizontal overflow. A mocked 429 displayed a 15-second delay and retained the question. The browser also checked replacement, consent reset and session isolation.

### Document, ship and automate

The [playground guide](../examples/language-playground/README.md) describes the revised controls and diagnostics. The existing browser script now publishes a separate gallery. The original screenshots remain available above. The new prediction screenshot uses a fixture to conserve quota. No pack format, original application runtime or database changes were needed. No commit or push was performed.

The model can still misunderstand a question. Citation and vocabulary checks cannot prove that the grammar or meaning of a new sentence is correct. The reader and local retrieval work without Groq.

### Refinement gallery

1. [Empty playground](screenshots/stage-04a1/01-unloaded.png)
2. [Loaded pack and composer](screenshots/stage-04a1/02-upload.png)
3. [Knowledge count](screenshots/stage-04a1/03-statistics.png)
4. [Natural word lookup with an example](screenshots/stage-04a1/04-vocabulary.png)
5. [Sentence translation](screenshots/stage-04a1/05-sentence.png)
6. [AI prediction with expanded sources](screenshots/stage-04a1/06-prediction.png)

### Original refinement prompt

```text
Project: LinguaSeed AI
Stage 04A.1: Playground UI and AI Experience Refinement

Read AGENTS.md and the existing implementation
under examples/language-playground/.

The independent Playground is working, but
manual testing identified three major concerns.

1. Chat input and conversation area are too small.
2. Responses feel programmatic and unnatural.
3. Groq frequently returns:
"Insufficient knowledge - Groq could not provide
a usable answer. Local lookups still work."

Improve the existing implementation without
rebuilding the application.

1. USER INTERFACE ENHANCEMENT

Create a polished conversational AI interface
using the existing Gradio framework.

Maintain LinguaSeed green and cream branding.

Improve the layout:

- Use available desktop screen width.
- Keep a compact language pack sidebar.
- Give the conversation area approximately
  70-75% of desktop width.
- Increase chat history height from 305px to
  approximately 550px or responsive equivalent.
- Increase message input to 3 visible lines
  and allow expansion up to 8 lines.
- Use comfortable readable typography.
- Improve spacing and message bubbles.
- Add a clear Send button.
- Support Enter to send and Shift+Enter for
  multiline input where supported.
- Add a loading indicator.
- Maintain mobile responsiveness.

Show compact language statistics.

Rename Enable Groq predictions to
AI-assisted conversation.

Explain the difference between local knowledge
and AI-assisted conversation in simple language.

2. NATURAL RESPONSE GENERATION

Avoid robotic responses and unnecessary
technical labels in the main answer.

Present direct answers in natural English.

Example:

Instead of:
"Confirmed knowledge: word -> meaning"

Respond:
"In [language], [meaning] is called [word]."

When relevant, include an existing sentence
example from the uploaded pack.

Display knowledge sources in a separate,
collapsible section where supported.

Keep clear but subtle indicators for:

- Confirmed knowledge
- Rule-based prediction
- AI-generated prediction

Avoid unnecessary follow-up questions.

Do not hardcode language-specific examples.

3. AI-ASSISTED CONVERSATION

When enabled, use Groq for semantic understanding,
natural explanations, contextual follow-ups,
translation attempts and sentence generation.

Allow users to ask natural questions such as:

- Can you teach me an everyday expression?
- How would a female speaker say this?
- Why is this word used?
- Give me another example.
- Can you construct a sentence using these words?
- Explain the grammar behind this sentence.

Use relevant language pack knowledge and
recent conversation context.

Preserve deterministic exact lookups to save
API usage, but format them naturally.

Use one LLM request per ordinary AI turn
where practical.

Never invent unsupported translations.

4. GROQ ERROR DIAGNOSIS

Investigate the actual root cause of:

"Groq could not provide a usable answer."

Inspect:

- API exceptions
- Model availability
- JSON parsing
- Missing fields
- Completion finish_reason
- Token truncation
- Supporting reference validation
- Response schema compatibility

Review whether max_completion_tokens=900
is sufficient for GPT-OSS 120B.

Adjust intelligently within free-tier limits.

Distinguish API errors from insufficient
language knowledge.

Provide actionable, user-friendly messages
for each failure category.

Support HTTP 429 Retry-After information.

Preserve failed user messages.

Add privacy-safe diagnostics without logging
credentials or private language content.

5. KNOWLEDGE GROUNDING

Retrieve relevant vocabulary, sentences and
grammar from the loaded pack.

For small packs, include more relevant knowledge
within a bounded token budget.

Validate supporting references.

If information is insufficient, respond naturally:

"I know this word, but the language pack does
not yet contain enough examples to construct
that sentence confidently."

Never expose raw JSON to the user.

6. TESTING AND EVIDENCE

Preserve independent application operation.

Test offline and AI-assisted modes.

Verify conversational follow-ups, exact lookup,
prediction generation, error handling, mobile
layout and desktop usability.

Perform limited live Groq tests with synthetic
data to identify actual integration issues.

Capture updated UI screenshots automatically.

Update Stage 04A evidence with user feedback,
root causes, changes and verification results.

7. CONSTRAINTS

Continue using Groq Free Tier.
No paid APIs.
No dependency on the original LinguaSeed backend
or SQLite database.
No changes to the language pack format.
Preserve session isolation and explicit Groq consent.
Do not commit or push automatically.

Provide implementation summary, actual Groq
error diagnosis, test results, screenshots,
startup commands and remaining limitations.
```

## Stage 04A.2 · Natural language understanding and usability

### Understand and plan

A loaded pack produced inconsistent replies to “What languages do you know?” The previous summary branch compared the entire normalized question against a short tuple. None of the five reported phrasings matched. The offline path reported missing knowledge and all five AI-enabled requests reached a patched provider. This explains why the same metadata question could receive varying answers. The original private exchanges were not needed for reproduction.

### Build and review

The playground now recognizes common phrasing, subjects and operations after normalization. Direct pack matches and explicit translation requests are separated from metadata questions. Counts, lists, language summaries, greetings and capabilities use local data. Unresolved questions can use a single consented Groq request that classifies ambiguity or unrelated topics and answers grounded follow-ups. The previous reference and prediction checks remain in place.

The header shows an accessible, keyboard-operable toggle and a visible mode indicator. The default is offline. Replacing or removing a pack resets consent. Singular labels now match the counts. The playground stays on port 7860. The mocked browser fixture uses 7861 because 7860 was occupied during testing.

### Test

The first evaluation included 43 fictional local questions. Two missed their intended routes. A script question containing “use” was treated as a follow-up, and curly single quotes prevented a word lookup. Checking script metadata earlier and accepting curly quotes fixed these cases. Eight additional paraphrases expanded the regression set.

| Check | Result |
| --- | --- |
| 18 summary paraphrases and 33 other local requests | 51 of 51 matched expectations in both modes. All 102 responses were checked in pairs for equality. Zero calls to the patched prediction function. |
| Ambiguous, unrelated, missing and contextual requests | Four mocked responses exercised distinct paths. Three explicit translation requests for metadata terms bypassed the summary. |
| `python -m unittest -q` | 18 tests passed, including the previous 14 |
| `npm.cmd run typecheck` | Passed |
| `npm.cmd run evidence:playground` | One Edge workflow passed, including keyboard toggle, both modes, 390-pixel mobile lookup, pack replacement and simulated rate limiting. Six screenshots published. |

The [test cases](../examples/language-playground/test_intents.py) measure routing and expected answer content on the fictional pack. These results describe the tested prompts only. The semantic fallback used mocks, so this stage does not measure live Groq classification accuracy. Local lists display up to 12 entries and grammar summaries up to eight rules. Unusual phrasings can still require clarification or AI assistance.

### Document, ship and automate

The [playground guide](../examples/language-playground/README.md), evidence index and model usage log describe the changes. The [browser workflow](../frontend/evidence-capture/stage-04a.spec.ts) uses an isolated Gradio fixture. The main application and pack format are unchanged. No commit or push was made.

### Stage 04A.2 gallery

1. [Default offline mode](screenshots/stage-04a2/01-unloaded.png)
2. [Pack with singular labels](screenshots/stage-04a2/02-upload.png)
3. [Language summary](screenshots/stage-04a2/03-statistics.png)
4. [Vocabulary lookup](screenshots/stage-04a2/04-vocabulary.png)
5. [Sentence translation](screenshots/stage-04a2/05-sentence.png)
6. [AI mode with mocked prediction and references](screenshots/stage-04a2/06-prediction.png)

### Original Stage 04A.2 prompt

```text
Project: LinguaSeed AI
Stage 04A.2: Natural Language Understanding
and Playground Usability

Read AGENTS.md and inspect the existing
examples/language-playground implementation.

PROBLEM

The same question "What languages do you know?"
returned three different insufficient-knowledge
responses despite a valid language pack being loaded.

The current implementation relies excessively
on exact question matching.

Improve the existing playground.

1. INTENT UNDERSTANDING

Replace brittle exact question matching with
flexible intent recognition.

Support natural variations, capitalization,
punctuation and common conversational phrasing.

Recognize these intents:

- Available languages
- Current language pack
- Knowledge summary
- Vocabulary counts and lists
- Sentence counts and lists
- Grammar rules
- Translation in both directions
- Sentence generation
- Grammar explanation
- Conversational follow-ups
- Greetings and capability questions

Avoid implementing this as an ever-growing
list of exact questions.

Use reusable intent patterns and semantic
classification when AI is enabled and needed.

2. LOCAL KNOWLEDGE PRIORITY

Questions about the loaded pack must always
use actual pack metadata and knowledge.

For example, all these questions should return
consistent answers:

What languages do you know?
Which language can you speak?
What language have you learnt?
Which languages are available?
Tell me about your language knowledge.

Never send straightforward metadata questions
to Groq.

Do not confuse questions about the application
with requests to translate individual words.

3. NATURAL RESPONSES

Use friendly, conversational English.

Example response:

"I currently know Sourashtra through the
language pack you uploaded. It contains
13 words, 12 sentences and 1 grammar rule.
You can ask me to translate words or explore
how sentences are formed."

Generate all names and counts dynamically.

Avoid technical IDs in normal conversation.

Keep references inside expandable sections.

4. GROQ INTEGRATION

When enabled, use Groq for contextual
understanding, explanations, ambiguous questions
and grounded predictions.

Keep exact lookups local.

Maintain conversation context.

Distinguish missing knowledge, unrecognized
questions and provider errors.

Never invent unsupported translations.

5. UI IMPROVEMENT

Replace the nearly invisible checkbox with
a prominent accessible toggle.

Display clearly:

AI Mode ON - Groq
Offline Mode - Local knowledge

Make the current mode visible near the chat
header, including on smaller screens.

Keep AI disabled by default and preserve
the privacy disclosure.

Fix singular/plural labels such as "1 Rules".

6. TESTING

Create at least 30 varied natural-language
queries across supported intents.

Include paraphrases not used during development
to evaluate generalization.

Verify consistent answers with AI enabled
and disabled for local knowledge requests.

Test ambiguous questions, unrelated questions,
follow-ups and missing knowledge.

Use fictional data for automated tests.

Report actual intent recognition results,
failures and limitations.

7. EVIDENCE

Automatically capture updated screenshots.
Update Stage 04A evidence and model usage.
Document the root cause and improvements.

CONSTRAINTS

No paid APIs.
No additional heavy ML dependencies.
No hardcoded language-specific knowledge.
Preserve standalone operation.
Do not modify the main LinguaSeed application.
Do not commit or push automatically.

Provide test results and manual verification steps.
```

## Final closure for Stage 04 through 04A.2

The project owner reported successful manual verification of Sourashtra pack export, standalone Python lookup and playground functionality. The owner confirmed that the refined playground worked satisfactorily. These are user-reported checks. The automated evidence uses Fictional Meadow and other synthetic fixtures.

The [Stage 04 record](stage-04-language-packs.md) covers the pack format, migration, preservation checks and transfer workflow committed in `9e780c9`. The sections above preserve the original playground, the UI and Groq diagnostics refinement, and the local intent fixes. The [model log](model-usage.md) distinguishes earlier live checks from the mocked closure run.

| Closure check | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short` | 140 passed. One Starlette/AnyIO deprecation warning. |
| Playground `python -m unittest -q` | 18 passed. The packaged reader matched the backend reader byte for byte. |
| Frontend `npm.cmd test` and `npm.cmd run build` | 14 passed. TypeScript and production build passed. |
| `npm.cmd run test:e2e` | Six Edge workflows passed. |
| `npm.cmd run evidence:playground` | One isolated Edge workflow passed. Six Stage 04A.2 captures refreshed. |

The local evidence links resolved and all 68 screenshot files decoded. The four Stage 04 galleries contain 24 fictional captures. The review found no unexpected files or credential matches in the proposed changes. The sole ZIP in the reviewed stages is the fictional sample. The playground uses its own environment and keeps private uploads and conversations out of the repository.

The closure changed documentation and refreshed the latest evidence. It made no application changes, live Groq requests, commits or pushes.

### Original closure request

```text
Project: LinguaSeed AI
Stage 04 and 04A – Final closure

Manual verification of Stage 04A.2 is complete.
The user has confirmed the playground is working
satisfactorily.

Perform final stage closure without adding new
features.

1. Review all changes from Stage 04, 04A,
   04A.1 and 04A.2.

2. Consolidate the evidence documentation,
   preserving the development history, reported
   issues, fixes, screenshots and test results.

3. Record user-reported manual verification of
   Sourashtra pack export, standalone Python
   lookup and playground functionality.

4. Verify README, architecture, roadmap,
   evidence index and model usage documentation.

5. Verify all evidence links and screenshots.

6. Check that no API keys, .env files, private
   language packs, databases, backups, virtual
   environments or personal conversation data
   are included in the proposed commit.

7. Run relevant regression tests and builds.
   Avoid unnecessary live Groq calls.

8. Review git status and identify files safe
   to commit. Flag any unexpected files.

9. Mark Stage 04 through 04A.2 as completed
   in the roadmap, subject to successful checks.

Do not change application functionality.
Do not commit or push automatically.

Provide a concise closure report and exact
Windows CMD commands for committing and pushing
the verified files.
```
