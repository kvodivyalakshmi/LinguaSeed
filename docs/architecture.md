# Architecture

| Component | Planned responsibility |
| --- | --- |
| React and TypeScript | Language registration, teaching chat and forms, vocabulary and grammar management, review queue, translation, and evaluation dashboard |
| FastAPI | REST operations for language registration, teaching, review, packs, translation, and evaluation |
| Application services | Language-scoped authorization, review transitions, publication, and REST retrieval orchestration |
| MCP server | Read-only stdio tools over one validated language pack |
| SQLite repositories | Language configuration, contributions, revisions, review decisions, pack releases, and evaluation runs |
| Provider and retrieval adapters | Replaceable generation and embedding interfaces. Start with exact and lexical retrieval. Evaluate quality before adding a vector database. |

## Teaching and publication

Register languages with internal IDs, configurable scripts and normalization, and optional standardized language tags. Each teaching path produces the same typed records for vocabulary, sentence examples, and grammar. The contributor confirms any draft extracted from a conversation before submitting it.

The speaker confirms personal knowledge at save time. Corrections create new active, self-confirmed revisions. Explicit confirmation is required for legacy unconfirmed entries and future AI or dataset suggestions. Community review and publication of independently approved content are future enhancements. Versioned packs will include a manifest, configuration snapshot, and content checksum with appropriate consent, attribution, and licensing.

## Translation and evaluation

Resolve the language pair and active knowledge before personal retrieval. Return a current confirmed exact match where available. Otherwise retrieve eligible personal examples and rules, attach evidence references, label generated suggestions, and abstain when support is insufficient. Generated suggestions require the speaker’s confirmation before becoming eligible. Future published packs may apply independent review criteria.

Keep speaker-reviewed evaluation cases separate from retrieval content. Record exact-match accuracy where appropriate, human ratings for valid alternatives, coverage, abstention, and latency. Display the evaluation dataset, pack version, and retrieval and provider configuration alongside results.

## Deployment

Start with local SQLite. A Google Cloud SQLite pilot can use a single Compute Engine instance with durable storage and verified backups. Move to a managed relational database before scaling the API horizontally. Keep frontend hosting and provider credentials independent of the database choice.

## Stage 08A.2 integrated tools

Three routes under `/api/languages/{language_id}` resolve the same visitor-scoped workspace as teaching. The playground reads only current confirmed revisions. It reuses recall, sentence construction, reference validation and the Groq gate. The browser holds the conversation and sends up to four recent questions and ten generated forms for follow-ups. The server rechecks its own evidence on every turn. No playground turn creates a lesson. The independent Gradio reader remains separate.

Dataset preview validates a bounded raw CSV or XLSX before mapping columns. The review digest covers the language, file, mapping and row decisions. Import repeats the checks under a SQLite write lock, then saves only explicitly confirmed new rows in one transaction. Each contribution records its dataset format, row and batch. Existing ZIP export reads confirmed lessons through the same knowledge service.

Grammar discovery groups pairs with a single changing word on each side. It uses the script, context, dialect, formality and attributes to separate examples. A confirmed vocabulary category supports a typed slot. Otherwise the suggestion uses `[term]`. The server recalculates evidence before saving a speaker-reviewed rule. Rejection only dismisses the suggestion in the current page.

## Stage 08A.1 full hosted application

The Docker build compiles the regular React entry in hosted mode. FastAPI serves the build and the REST routes on one origin. The server uses a single worker and a temporary directory. Alembic migrates an empty template before the health route becomes available. A browser opening the app receives an opaque cookie and a separate SQLite copy. Request-scoped engines isolate every registry, lesson, revision, conversation and pack operation. The hosted application ignores the local database path.

The visitor boundary limits requests and body sizes. A periodic sweep removes expired databases after active requests finish. Pack previews bind their review digest to the visitor. The existing conversation service resolves local answers first. Only a consented provider turn can use the server-side Groq credentials. The instance shares a rolling budget across anonymous sessions. The [deployment guide](render-full-deployment.md) details the limits and restart behavior.

## Stage 08A static demonstration

Vite selects the demo entry when the build flag is exactly true. The default entry loads the REST application. The demo shares the brand, homepage, knowledge types and lesson summaries. It initializes a registry per React root from Fictional Meadow. Only confirmed form submissions enter the searchable list. Counts derive from that list. Reset restores the fixture and returns home. Refresh discards the entire registry.

The production demo suppresses Vite environment exposure and blocks network connections through its content security policy. The ZIP is an integrity-pinned static asset. The conversational walkthrough uses a separate fictional lesson and the same memory operations. The MCP display uses fixed requests and sample responses. See the [Render guide](render-deployment.md).

## Stage 03A structured teaching

React opens a teaching workspace from language details. The form presents a local draft for contributor review. FastAPI passes confirmed manual submissions and corrections to the knowledge service. The service validates language scripts, form relationships, and content identity. The SQLAlchemy repository scopes every entry lookup by language and type and advances the current revision and supersedes its predecessor in one transaction.

The Stage 03A browsing API returned current entries and a separate revision history. Its original pending workflow is documented in the Stage 03A evidence.

## Stage 03A.1 personal confirmation

The manual create and correction routes represent the speaker’s explicit save action and now persist `self_confirmed` with a confirmation timestamp. Legacy pending or draft entries can be confirmed using the current revision number. The confirmation and correction writes use the same conditional entry update, so old content cannot become active through a stale request.

The repository selects AI-eligible entries using a join to the current revision and the allowed states `self_confirmed` and `approved`. The service exposes the result independently of the transport. The personal prototype is a loopback-only single-speaker workflow. Independent review, authentication, and community publishing require a future access model.


## Stage 03B conversational teaching

The language details page opens the conversation workspace. React loads the most recent thread and offers a new conversation and language-specific history. The chat uses the existing Summary and TeachingForm components for review and editing. The dashboard fetches current counts when opened.

FastAPI delegates a turn to the conversation service. The provider protocol accepts a structured context and returns a validated extraction. The Groq adapter reads backend/.env, requests a JSON object through the official SDK and validates it with Pydantic. The default model is openai/gpt-oss-120b. The browser runner substitutes a fictional provider.

The service calls KnowledgeService.eligible_for_ai for the selected language. Normalized lexical overlap ranks up to four confirmed entries. The provider sees excerpts with no contribution metadata, the last six messages, the current draft and the new message. Unambiguous confirmed vocabulary pairs are recognized locally. Other turns use a 25-second request timeout with SDK retries disabled. The adapter allows one bounded retry for recoverable output errors. The service checks proposed forms and meanings against speaker text or the relevant saved lesson, and chooses one learner question. Missing fields and the partial lesson travel with the thread. Speaker spelling is kept verbatim.

A candidate stays in the conversation until explicit confirmation. A correction references a scoped entry and its expected revision. Confirming uses the original validation, duplicate checks, self-confirmation and revision history. Cancelling clears the active draft. The provider has no write access. Errors return a short message, and the UI keeps the text for retry.

The API base is `/api/languages/{language_id}/conversations`. GET lists history and POST starts a thread. GET `/{id}` loads it. POST `/{id}/messages`, `/{id}/confirm` and `/{id}/cancel` require the current thread version. Confirm also accepts the reviewed knowledge content. The server determines the kind, correction target and contribution channel.


## Stage 03B.1 conversation improvements

The service checks for local recall and exact known pairs before calling Groq. It queries eligible current revisions for the selected language, including lessons confirmed in earlier threads. A provider-classified recall request also uses the database to construct its answer. Counts, lists and exact word meanings come from confirmed records.

Groq returns an intent, a conversational reply and up to 20 structured candidates. The service keeps the last question, requested English meaning, ordered pending clarifications and ready cards. A short answer can fill the requested form without another call. The context includes up to four draft summaries and one active clarification in addition to the recent messages and confirmed excerpts.

The browser uses stable draft identifiers for independent card actions. POST `/{id}/confirm` and `/{id}/cancel` accept a draft ID and the current version. POST `/{id}/confirm-all` accepts the current version and optionally the complete set of edited reviews. Only ready cards are included. All revisions and the thread update share one transaction. Confirmation and cancellation use explicit review controls.

## Stage 03C conversational reasoning and active learning

The conversation service routes recall, exact matches, generation requests and feedback before teaching extraction. The provider has separate methods for conversational intent and prediction. A greeting or discussion can return a reply without a lesson. A prediction request creates cards only after the service checks the evidence.

The service reads eligible current revisions for the selected language. It ranks relevant excerpts first and includes other confirmed material within a 12,000-byte knowledge budget. It retains the topic, last question, active clarification, up to ten recent messages, four draft summaries and five recent predictions. The adapter uses the existing Groq configuration, a 25-second timeout and one bounded retry for recoverable output errors.

Exact English matches use confirmed entries. The local constructor substitutes a single typed slot into a confirmed rule and its English template or aligned bilingual example. It checks the script, category and applicable gender constraints. Unsupported slots and explicit exceptions are skipped. If more results are needed, Groq can propose combinations with source indexes. The service verifies the indexes, token support and grammatical constraints. These checks cannot establish fluency.

New sentences are counted separately from retrieved examples. A shortfall is reported explicitly. Pattern discovery requires two aligned sentence pairs with different confirmed nouns. A hypothesis needs speaker confirmation before it can guide construction.

POST `/{id}/feedback` accepts the conversation version, prediction ID, action and optional text. The service keeps the original prediction and separates the replacement form from explanatory comments. Feedback can create a draft. The existing confirmation transaction saves the reviewed content and records its revision in the thread. Later exact lookups use the current confirmed revision. Diagnostics report provider status or processing error class without message bodies.

## Stage 03C.1 semantic reasoning

For ambiguous turns the Groq adapter returns a single validated response with intent, objective, entities, requested words, count, gender and usage constraints, previous prediction index, conversational reply and optional teaching or prediction candidates. The previous separate prediction request is now part of this turn. Exact confirmed lookups and explicit review actions remain local. A direct generation command can use supported rules when Groq is unavailable.

The thread keeps its last goal independently of the recent message window. The provider receives supporting indexes for recent predictions and any confirmed correction. Explanation uses the selected card's stored references and matching revisions. It distinguishes a confirmed pattern from a hypothesis or model inference. Only a feedback action can create a prediction review draft.

The service verifies candidate references, supported words, grammatical evidence, script, gender, context and duplicates. It alternates between supported constructions before reusing a template. The API reports the response origin and preserves each card's origin. The same conversation JSON and confirmation transaction remain in use.

## Portable language packs

The registry imports ZIP bytes into a review dialog. Language details export a versioned snapshot. Both use the FastAPI pack router and the standard-library reader in `backend/linguaseed_pack.py`. The reader validates bounded ZIP members, UTF-8 JSON, checksums, scripts, counts and links without extracting files. It is independent of the application and AI provider.

The export service reads `KnowledgeService.eligible_for_ai()` and projects only public linguistic fields. Portable IDs stay stable across releases. Private notes, contributor references, URLs, previous revisions and conversation state stay local. Source names require opt-in except for public credits carried by imported lessons.

The import service validates the ZIP and compares the intended destination against all current lessons, including pending ones. The preview binds the archive and database snapshot to a review digest. Confirmation repeats the checks under a SQLite write lock. Only new lessons are inserted. Exact matches are skipped and conflicts require manual review. Explicit trust selects personal confirmation. The existing knowledge service validates each lesson and supplies its revision and provenance.

| Method and path | Operation |
| --- | --- |
| GET `/api/languages/{id}/pack` | Confirmed counts and last export version |
| POST `/api/languages/{id}/pack` | JSON version, licence, optional author, attribution and include_sources. Returns ZIP bytes. |
| POST `/api/language-packs/preview` | Raw application/zip body with optional language_id query parameter. Returns review digest, choices, entries and warnings. |
| POST `/api/language-packs/import` | Same bytes and destination with required review digest and optional trust flag. Returns installed counts. |

See the [pack specification](language-pack-specification.md) for field definitions and limits.

## Independent playground

The [Gradio example](../examples/language-playground/README.md) runs on loopback port 7860. Its only LinguaSeed runtime dependency is a local copy of the standalone reader. It reads the ZIP directly and maintains a lookup index, recent turns and prediction references in per-session Gradio state. Neither the FastAPI registry nor SQLite is involved. Replacing the pack starts a fresh session of knowledge and resets Groq consent.

Normalized word, spelling, gloss, sentence and example matches run locally. Counts and grammar retrieval read the pack directly. A paired single-slot template can produce a labeled local prediction. With explicit opt-in, other requests use the Groq SDK with bounded, lexically ranked excerpts and recent turns. Returned IDs must belong to the retrieved selection. Target tokens must occur in the cited material. These checks preserve traceability while leaving correctness to human review.

The playground recognizes common pack questions locally in either mode. Explicit translation requests use the lookup index first. The chat header shows the current mode and the opt-in control. Unresolved questions can use a single Groq request for contextual classification and grounded answers. See the [closure record](../evidence/stage-04a-playground.md#final-closure-for-stage-04-through-04a2).

## Independent MCP integration

The [MCP server](../integrations/mcp-server/README.md) loads a pack once at startup using the same standalone reader as the export workflow. The client launches the Python process and exchanges protocol messages through stdin and stdout. No application service, SQLite connection, model or listener is involved.

The server projects public linguistic fields into typed records and indexes normalized target text, glosses and alternative forms. Exact matches return saved lessons. Search, grammar and examples use bounded lexical retrieval. Results include pack version and portable source IDs. Missing evidence produces an empty result with a helpful message. Only the external assistant can interpret or generate new language. See the [Stage 05 diagram and evidence](../evidence/stage-05-mcp-integration.md).
