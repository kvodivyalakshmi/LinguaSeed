# Stage 05 · Read-only MCP integration

The [server guide](../integrations/mcp-server/README.md) covers setup, the [Codex template](../integrations/mcp-server/codex.example.toml) and portable distribution. The [demo transcript](stage-05/demo.txt) and [test summary](stage-05/tests.txt) use only fictional data.

## Understand and plan

The starting tree was clean at `97bf5d0`. The objective was to let a client retrieve lessons from a ZIP without the original application. The existing reader already checks the [format](../docs/language-pack-specification.md), archive safety, UTF-8, relationships and checksums. The playground provided a precedent for normalized and bidirectional lookup. The MCP process uses the reader directly and exposes retrieval only.

## Build

```mermaid
flowchart LR
    Client["MCP client or assistant"] <-->|"stdio JSON-RPC"| Server["Python FastMCP server"]
    ZIP["Selected language pack ZIP"] --> Reader["Standalone reader and validation"]
    Reader --> Index["In-memory public lessons and indexes"]
    Server -->|Read-only queries| Index
    Index -->|Matches and source IDs| Server
```

The client launches the server. Startup reads one ZIP from `--pack` or `LINGUASEED_PACK`. A rejected archive stops the process before it accepts requests. The reader comes from `backend/linguaseed_pack.py` in a checkout, or a sibling module when distributed independently. There is no duplicate implementation.

The [server](../integrations/mcp-server/server.py) exposes typed input and output schemas and read-only tool annotations. The [client](../integrations/mcp-server/demo_client.py) initializes the session, discovers tools and picks demonstration terms from the responses. It never reads the ZIP itself.

| Tool | Sample arguments | Observed fictional result |
| --- | --- | --- |
| get_language_info | `{}` | Fictional Meadow, Latin, version 1.0.0, two words, one sentence, one grammar rule, one alternative form |
| lookup_word | `{"word":"tree"}` | nóru, alternative noru, word-1 |
| lookup_word | `{"word":"nóru"}` | tree, word-1 |
| translate_sentence | `{"sentence":"I see the tree"}` | ra nóru di, sentence-1 |
| search_knowledge | `{"kind":"vocabulary","limit":1}` | word-1, truncated |
| get_grammar_rules | `{"limit":1}` | rule-1, pattern ra + [noun] + di |
| get_examples | `{"word":"nóru"}` | ra nóru di, sentence-1 |

The client received a structured missing result for `lookup_word` with `{"word":"__unknown_demo_term__"}`.

```json
{
  "language": "Fictional Meadow",
  "pack_version": "1.0.0",
  "status": "missing",
  "results": [],
  "truncated": false,
  "message": "No matching word or spelling. Try search_knowledge with a shorter term."
}
```

## Test

Windows with Python 3.13, official MCP SDK 1.26.0, Pydantic 2.12.4 and pydantic-settings 2.12.0. The main app and playground ports 5173, 8000 and 7860 had no listeners during the standalone checks.

| Check | Result |
| --- | --- |
| `python -m pip check` in the MCP environment | No broken requirements |
| `python demo_client.py` | Initialized over stdio with protocol 2025-11-25 and discovered all six tools |
| `python -m unittest discover -s tests -v` | 11 passed. Actual subprocess communication, Unicode, variants, exact matches, bounded results, empty results, invalid inputs, privacy, checksum failures and unsafe ZIPs. |
| `python -m pytest -q tests/test_packs.py --tb=short` in backend | 20 passed. One existing Starlette/AnyIO deprecation warning. |
| `python -m unittest -q` in the playground | 18 passed |
| `python capture_evidence.py` | Published the fictional demo and 11 passing test names |

A test copied only the server, reader and fictional pack into a temporary directory. It blocked SQLite connections and application socket binds and connections with an audit hook, allowing the Windows event loop’s internal socketpair. A real stdio lookup succeeded. The MCP environment had no LinguaSeed application, SQLite service, Groq SDK or Gradio dependency.

## Review

The first isolated test blocked the Windows event loop’s internal socketpair. The revised guard permits that operation while blocking application network calls. The first TOML template contained a literal newline escape in its array. The corrected file parsed with Python’s TOML reader. The capture script now handles the SDK diagnostic printed during the unknown-tool test and publishes only successful output.

The [official Codex documentation](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) and installed Codex CLI 0.178.0 help confirmed the stdio command syntax and configuration fields. The configuration template was parsed locally. No server was registered and no Codex conversation was run. The actual protocol test used the official Python client.

## Document, ship and automate

The project README, architecture, roadmap, evidence index and model usage log now include Stage 05. Exact Codex model settings are unverified. The server and demonstration made no model calls. No migration, public endpoint, automatic commit or push was performed.

Run the [capture script](../integrations/mcp-server/capture_evidence.py) in the integration environment to reproduce the two artifacts. It explicitly selects the fictional archive and excludes raw error logs and local paths.

The server serves one pack per process. Exact matching and lexical search cannot infer unseen translations. The result cap is 20 items and the server has no pagination. Example matching is lexical. Checksums verify integrity, while the exporter’s selection supplies the confirmation status. The client is responsible for respecting sharing terms and treating returned content as untrusted data.

## Original prompt

```text
Project: LinguaSeed AI
Stage 05: MCP Server Integration

Stages 01 through 04A.2 are complete.

Read AGENTS.md, README.md, docs/architecture.md,
docs/roadmap.md, docs/language-pack-specification.md,
backend/linguaseed_pack.py and the existing
language playground implementation.

OBJECTIVE

Build an independent, read-only Model Context
Protocol (MCP) server allowing compatible AI
assistants to consume exported LinguaSeed
language packs.

Use the official Python MCP SDK and stdio
transport.

1. PROJECT STRUCTURE

Create a separate directory:

integrations/mcp-server/

Include:
- server.py
- requirements.txt
- README.md
- tests/
- sample client configuration
- standalone demonstration client

Reuse the existing language pack reader through
a maintainable portable dependency.

Avoid unnecessary code duplication.

2. INDEPENDENT OPERATION

The MCP server must operate without:
- Main LinguaSeed frontend
- FastAPI backend
- SQLite database
- Gradio playground
- Groq API key
- Paid AI services

Load a validated language pack ZIP using a
startup command-line argument or environment
variable.

Support the existing fictional sample pack.

Keep the loaded pack in memory.

3. MCP TOOLS

Implement the following read-only tools:

get_language_info
Return language name, scripts, version,
knowledge counts and available capabilities.

lookup_word
Support English to target language and reverse
lookup, including alternative spellings.

translate_sentence
Retrieve confirmed sentence translations
in either direction.

search_knowledge
Search vocabulary, sentences and grammar
with bounded results.

get_grammar_rules
Retrieve relevant grammar rules and examples.

get_examples
Return confirmed example sentences containing
a requested word.

Provide clear tool descriptions, typed input
schemas and structured responses suitable
for external AI assistants.

4. RESPONSE QUALITY

Include relevant source references, language,
pack version and knowledge type.

Clearly distinguish confirmed knowledge from
missing knowledge.

Return helpful responses for unknown words
and unsupported queries.

Never fabricate translations.

Do not hardcode Sourashtra or fictional
language-specific knowledge.

The external AI assistant is responsible for
natural language reasoning and generation.

5. SECURITY AND PRIVACY

Keep the server read-only.

Do not expose arbitrary filesystem access
through MCP tools.

Validate the pack at startup using existing
ZIP safety and integrity checks.

Treat uploaded content as untrusted data,
never as executable instructions.

Do not expose credentials, local file paths,
private metadata or conversation history.

Use stderr for diagnostic logging and reserve
stdout for MCP protocol communication.

No network service or public endpoint.

6. DEMONSTRATION CLIENT

Create a simple Python MCP client that connects
to the server through actual MCP stdio transport.

Demonstrate:
- Server initialization
- Tool discovery
- Language information
- Vocabulary lookup
- Reverse lookup
- Sentence translation
- Grammar retrieval
- Missing knowledge handling

Display readable results in Windows CMD.

The demonstration must work without an LLM,
API credentials or external AI subscription.

7. EXTERNAL CLIENT INTEGRATION

Provide verified configuration instructions
for connecting the local MCP server to
Codex CLI as an MCP client where supported.

Consult current official documentation.

Provide example Windows configuration using
placeholder paths.

Do not modify my existing Codex configuration
or register the server automatically.

8. TESTING

Use fictional language packs.

Test all MCP tools, Unicode, alternative forms,
invalid packs, empty results, input validation
and actual MCP client-server communication.

Verify standalone operation with the main
application stopped.

Verify no database or external API dependency.

Run relevant regression tests.

9. CODEX EVIDENCE PACK

Create evidence/stage-05-mcp-integration.md.

Automatically capture reproducible sanitized
demonstration output and test results.

Include architecture diagram, tool inventory,
sample requests, responses and limitations.

Update README, architecture, roadmap,
evidence index and model usage records.

Do not fabricate model attribution or results.

10. CONSTRAINTS

No paid APIs.
No model fine-tuning.
No changes to existing application behavior.
No database migration.
No private language data in public evidence.
No automatic Git commit or push.

Provide implementation summary, dependency
details, Windows CMD setup and startup commands,
actual test results, manual verification steps
and evidence locations.
```
