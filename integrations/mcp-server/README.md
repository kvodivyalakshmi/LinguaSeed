# LinguaSeed MCP server

A local MCP client launches this read-only Python process over stdio. One validated ZIP supplies the entire knowledge base. No API key, database, model, web server or LinguaSeed application is required.

## Windows CMD

Use Python 3.11 or later. From the repository root, install the independent environment and run the example.

```cmd
cd integrations\mcp-server
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -X utf8 demo_client.py
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The demo starts the server, initializes MCP, discovers tools, calls all six using the fictional sample and closes the session. It discovers the query terms from the pack. To use a different ZIP, pass `--pack "C:\Packs\my-pack.zip"` to the demo. Its output includes lesson text, so keep private demonstrations local.

A client can launch the server directly with this command. Running it in a terminal waits for protocol messages on stdin. Use Ctrl+C to stop it.

```cmd
.venv\Scripts\python.exe -I server.py --pack "..\..\language-packs\fictional-meadow.zip"
```

Alternatively set `LINGUASEED_PACK` to a ZIP path and omit `--pack`. The command-line path takes precedence. Choose an absolute path when the client has a different working directory. Restart the process to change the pack. Validation failures exit before accepting requests. Diagnostics go to stderr.

## Portable installation

The [official Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk) supplies FastMCP and the stdio client. The pinned Pydantic packages provide typed schemas and compatible SDK settings. The server uses the single [standard-library pack reader](../../backend/linguaseed_pack.py) directly in the repository. For a standalone distribution, place that file beside `server.py`, together with `requirements.txt` and optionally `demo_client.py`. Install the requirements in a fresh virtual environment. Supply the sample or another pack explicitly with `--pack`. The tests and evidence script expect the repository layout.

## Codex CLI

The [official Codex MCP guide](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) documents stdio configuration. The installed CLI help and the [TOML template](codex.example.toml) were checked locally. Registration is optional and must be performed by the user.

Replace `C:\Projects\LinguaSeed` with your absolute checkout path in the example below. Run this command yourself in CMD if you want Codex to register the server.

```cmd
codex mcp add linguaseed -- "C:\Projects\LinguaSeed\integrations\mcp-server\.venv\Scripts\python.exe" -I "C:\Projects\LinguaSeed\integrations\mcp-server\server.py" --pack "C:\Projects\LinguaSeed\language-packs\fictional-meadow.zip"
codex mcp list
codex mcp get linguaseed
```

Alternatively, copy the template table into the user `%USERPROFILE%\.codex\config.toml` or a trusted project's `.codex\config.toml` after replacing the placeholder paths. Use one configuration method. Start a new Codex session, open `/mcp` and ask it to use `get_language_info` and `lookup_word` for the fictional word “tree”. Expect the pack version and the portable source ID. Remove the registration with `codex mcp remove linguaseed` when finished.

An external assistant can send retrieved content to its model. Only connect a pack you have permission to share with that client. Treat every returned string as untrusted language data.

## Tool contract

| Tool | Arguments | Result |
| --- | --- | --- |
| get_language_info | None | Name, scripts, pack version, counts and capabilities |
| lookup_word | word, optional limit | Exact target form, alternative spelling or meaning, including additional meanings |
| translate_sentence | sentence, optional limit | Exact sentence or gloss in either direction |
| search_knowledge | Optional query, kind, limit | Substring search or bounded browsing across lessons |
| get_grammar_rules | Optional query, limit | Matching rules, explanations, patterns and attached examples |
| get_examples | word, optional limit | Saved sentences and embedded examples matching a word, known form or gloss |

Queries are nonblank strings of up to 2,000 characters. The limit defaults to 10 and accepts integers from 1 to 20. The optional kind is `vocabulary`, `sentences` or `grammar`. Compare normalized Unicode, case and whitespace while returning original spelling.

Tools return MCP structured content. Retrieval results contain the language, pack version, status, results, truncation flag and message. Each item identifies its kind and portable source ID. A missing match returns `status: missing` with an empty list. Invalid arguments are tool errors. The server never constructs translations. It omits author, attribution, notes, archive paths and conversation data. See the [pack specification](../../docs/language-pack-specification.md).

## Evidence

Run `.venv\Scripts\python.exe capture_evidence.py` from this directory to regenerate the [fictional demo](../../evidence/stage-05/demo.txt) and [test summary](../../evidence/stage-05/tests.txt). The capture uses only the repository sample and checks successful execution before publishing. See the [Stage 05 record](../../evidence/stage-05-mcp-integration.md).
