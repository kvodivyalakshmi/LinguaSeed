# Stage 01 Planning and Initialization

## Original task prompt

```text
Project Name: LinguaSeed AI

Tagline: Every language deserves a place in AI.

We are building this project for a Codex competition.

Competition submission requirements:
1. Public GitHub repository with commit history.
2. AGENTS.md.
3. Codex Evidence Pack documenting development
   stages and models used.
4. Live URL or runnable release.

Project Vision:
Build a universal human-teachable AI language
extension platform for underrepresented languages.

Native speakers should be able to teach AI through
natural conversations and structured forms.

Sourashtra will be our first proof-of-concept
language, but the architecture must support any
language dynamically.

Core capabilities:
- Language registration
- Conversational teaching
- Structured form-based teaching
- Vocabulary management
- Sentence learning
- Grammar rule management
- Human validation and correction
- Retrieval-based translation
- Versioned language packs
- REST API
- MCP Server
- Evaluation dashboard

Technology stack:
- Python FastAPI
- React with TypeScript
- SQLite initially
- Replaceable LLM provider
- Vector database when required
- Google Cloud deployment

Stage 01: Project Planning and Initialization

Perform only the following tasks:

1. Create AGENTS.md.
2. Create README.md.
3. Create .gitignore.
4. Create docs/architecture.md.
5. Create docs/roadmap.md.
6. Create docs/database-design.md.
7. Create evidence/README.md.
8. Create evidence/stage-01-planning.md.
9. Create evidence/model-usage.md.
10. Create the initial project folder structure.

Evidence management rules:
- Record each development stage.
- Preserve the original task prompt.
- Document implementation decisions.
- Record files created or modified.
- Record actual tests and outcomes.
- Record the model used when verifiable.
- If model information is unavailable, mark it
  for manual confirmation.
- Never fabricate evidence.
- Never include API keys or credentials.
- Update evidence after every development stage.

Engineering rules:
- Never invent Sourashtra translations.
- Keep language-specific data configurable.
- Keep AI providers replaceable.
- Follow modular architecture.
- Maintain automated tests.
- Ask before making major architectural changes.

Do not implement application features yet.
Do not commit changes automatically.

Provide a summary of the architecture, files
created and recommended next steps.
```

The follow-up set the project location to `C:\Users\91999\Desktop\Projects\LinguaSeed`.

## Decisions

- Use configurable language metadata and shared application services for REST and MCP.
- Preserve speaker submissions and review history as revisions. Publish approved snapshots and scope translation to a selected pack.
- Start with exact and lexical retrieval. Add semantic search only when evaluation shows a need. Keep providers replaceable.
- Use empty .gitkeep markers for implementation directories.

## Files created

- `.gitignore`
- `AGENTS.md`
- `README.md`
- `backend/app/.gitkeep`
- `backend/tests/.gitkeep`
- `deployment/.gitkeep`
- `docs/architecture.md`
- `docs/database-design.md`
- `docs/roadmap.md`
- `evidence/README.md`
- `evidence/model-usage.md`
- `evidence/stage-01-planning.md`
- `frontend/src/.gitkeep`
- `frontend/tests/.gitkeep`
- `language-packs/.gitkeep`
- `mcp-server/.gitkeep`

## Verification

- The default PowerShell sandbox failed to start. The scaffold and checks ran in an approved PowerShell session.
- PowerShell Get-ChildItem and Compare-Object verified all 16 expected files. File reads verified nine nonempty Stage 01 files and seven empty directory markers.
- PowerShell checked all 8 relative Markdown document links. All resolved to existing files.
- Application tests were not run because Stage 01 contains no application code. No Git commit command was run. The first Git read was blocked by repository ownership. A follow-up git status with a command-scoped safe.directory setting succeeded. The existing model-selection screenshot was preserved.

## Model

The Codex capture records selection of `gpt-6.2-sol` with medium reasoning effort. See the [model usage log](model-usage.md) for attribution limits.

## Screenshot

![Stage 01 Codex terminal showing gpt-6.2-sol selected with medium reasoning effort](screenshots/stage-01/01-model-selection.png)

*Codex model selection during Stage 01 planning and initialization.*
