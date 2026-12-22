# Architecture

| Component | Planned responsibility |
| --- | --- |
| React and TypeScript | Language registration, teaching chat and forms, vocabulary and grammar management, review queue, translation, and evaluation dashboard |
| FastAPI | REST operations for language registration, teaching, review, packs, translation, and evaluation |
| Application services | Language-scoped authorization, review transitions, publication, and retrieval orchestration shared by REST and MCP |
| MCP server | Scoped tools backed by the same services or authenticated API |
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

## Stage 03A structured teaching

React opens a teaching workspace from language details. The form presents a local draft for contributor review. FastAPI passes confirmed manual submissions and corrections to the knowledge service. The service validates language scripts, form relationships, and content identity. The SQLAlchemy repository scopes every entry lookup by language and type and advances the current revision and supersedes its predecessor in one transaction.

The Stage 03A browsing API returned current entries and a separate revision history. Its original pending workflow is documented in the Stage 03A evidence.

## Stage 03A.1 personal confirmation

The manual create and correction routes represent the speaker’s explicit save action and now persist `self_confirmed` with a confirmation timestamp. Legacy pending or draft entries can be confirmed using the current revision number. The confirmation and correction writes use the same conditional entry update, so old content cannot become active through a stale request.

The repository selects AI-eligible entries using a join to the current revision and the allowed states `self_confirmed` and `approved`. The service exposes the result independently of the transport. The personal prototype is a loopback-only single-speaker workflow. Independent review, authentication, and community publishing require a future access model.
