# LinguaSeed AI

**Every language deserves a place in AI.**

LinguaSeed AI is a human-teachable language extension platform for underrepresented languages. Native speakers will contribute vocabulary, sentences, and grammar through conversations and structured forms, then validate and correct the material. Sourashtra is the first proof of concept. Additional languages will be registered and configured at runtime.

Stage 01 contains planning documents and an empty implementation scaffold. The runnable release is a later milestone.

| Path | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Contributor and agent instructions |
| [Architecture](docs/architecture.md) | Components, data flow, translation, and deployment |
| [Database design](docs/database-design.md) | Proposed SQLite schema and integrity constraints |
| [Roadmap](docs/roadmap.md) | Development stages and submission requirements |
| [Evidence pack](evidence/README.md) | Stage records and model usage |
| backend/ | FastAPI application and tests |
| frontend/ | React and TypeScript application and tests |
| mcp-server/ | MCP transport adapter |
| language-packs/ | Public language pack exports |
| deployment/ | Google Cloud deployment configuration |

Empty implementation directories use .gitkeep files so they can be tracked when Git is initialized.
