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

Reviewers approve or reject specific revisions. Corrections create new revisions and pass through review. Publish approved content as immutable packs with a versioned manifest, a configuration snapshot, and a content checksum. Check consent, attribution, and licensing before export.

## Translation and evaluation

Resolve the language pair and pack version before retrieval. Return an approved exact match where available. Otherwise retrieve approved examples and rules, attach evidence references, label generated suggestions, and abstain when there is insufficient support. Provider output cannot approve or publish material.

Keep speaker-reviewed evaluation cases separate from retrieval content. Record exact-match accuracy where appropriate, human ratings for valid alternatives, coverage, abstention, and latency. Display the evaluation dataset, pack version, and retrieval and provider configuration alongside results.

## Deployment

Start with local SQLite. A Google Cloud SQLite pilot can use a single Compute Engine instance with durable storage and verified backups. Move to a managed relational database before scaling the API horizontally. Keep frontend hosting and provider credentials independent of the database choice.
