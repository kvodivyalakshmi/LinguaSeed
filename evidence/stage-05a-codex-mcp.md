# Stage 05A · Live Codex MCP integration

## Understand and plan

The owner reported manual verification of the Stage 05 server and client with a real language pack. This stage checked whether Codex itself could discover and invoke the tools. The original [Stage 05 implementation](stage-05-mcp-integration.md) was already in the working tree. No runtime changes were needed.

## Build and configure

Codex CLI 0.178.0 reported a ChatGPT sign-in. The name `linguaseed` was unused. The installed CLI registered one global stdio server using `codex mcp add`. A subsequent `codex mcp get linguaseed --json` check verified that the server was enabled and that the executable and arguments matched the intended absolute paths. The [fictional configuration template](../integrations/mcp-server/codex.example.toml) illustrates the structure without exposing user configuration.

```mermaid
flowchart LR
    Codex["Codex CLI"] <-->|"MCP over stdin and stdout"| Server["Read-only Python server"]
    ZIP["Local validated ZIP"] --> Server
    Server --> Index["In-memory lesson index"]
```

The client launches the process. There is no listening endpoint. The server reads the pack locally. Codex can use returned lessons in its model context.

## Test and review

The Python MCP client initialized the server with the selected pack using protocol 2025-11-25. Discovery returned `get_language_info`, `lookup_word`, `translate_sentence`, `search_knowledge`, `get_grammar_rules` and `get_examples`. Direct checks found matches for the requested vocabulary, sentence, grammar and examples.

A separate fresh Codex session used `codex exec --ephemeral --sandbox read-only --json` with seven natural-language questions. The prompt restricted retrieval to LinguaSeed MCP. The following table summarizes completed MCP events from that session. The model returned an assistant message and the process exited with code 0.

| Tool | Completed calls | Observed result |
| --- | ---: | --- |
| get_language_info | 1 | Structured metadata with counts |
| lookup_word | 2 | Confirmed results for both calls |
| translate_sentence | 1 | Confirmed result |
| get_grammar_rules | 1 | Confirmed result |
| get_examples | 1 | Confirmed results |
| search_knowledge | 0 | Discovered. The live prompt did not require search. |

The evidence records actual invocation, independent of the assistant’s prose. The private arguments, vocabulary, translations, counts, local paths and assistant wording were excluded. The run verified tool use and result availability. It did not independently grade the assistant’s phrasing or linguistic accuracy.

## Document, ship and automate

The evidence index, roadmap and model log record the live check. The event filter retained only tool names, completion status and result availability. No raw transcript was saved. Exact Codex model and reasoning settings remain unverified. No database changes, commits or pushes were made.

For a manual check, start a new Codex CLI session, enter `/mcp` and inspect `linguaseed`. Ask it to use only the registered server for a language summary, a word lookup and an exact sentence. Compare the reported source IDs with local results. Use `codex mcp remove linguaseed` to remove the registration. [Official Codex MCP guide](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)

## Request summary

The owner requested local registration, live tool discovery and invocation, seven natural-language checks, sanitized evidence and removal instructions. The original request contains a personal path and private test terms. This public summary omits those details.
