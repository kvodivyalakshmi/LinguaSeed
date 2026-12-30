# LinguaSeed evaluation report

## Stage 06B · Offline Sourashtra review

**The native speaker rated all 18 responses Correct.** The project owner contributed the lessons and reviewed the answers. The evaluation used the local version 1.0.0 pack, MCP over stdio and the backend grammar constructor. No external model ran.

**Review coverage** · Each square represents one reviewed case.

| Response type | Cases |
| --- | --- |
| Stored knowledge | ■■■■■■■■■■■■■■ 14 |
| Rule-based prediction | ■ 1 |
| Missing knowledge | ■■■ 3 |

| Native-speaker metric | Correct / scored | Partially correct | Incorrect | Cannot evaluate | Unreviewed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vocabulary retrieval, both directions | 8/8 | 0 | 0 | 0 | 0 |
| Sentence retrieval | 4/4 | 0 | 0 | 0 | 0 |
| Grammar prediction acceptance | 1/1 | 0 | 0 | 0 | 0 |
| Grammar explanations | 2/2 | 0 | 0 | 0 | 0 |
| Missing-knowledge rejection | 3/3 | 0 | 0 | 0 | 0 |
| **Overall acceptance** | **18/18** | **0** | **0** | **0** | **0** |

MCP retrieved saved vocabulary, sentences and grammar with their source references. The rule engine used a stored pattern and bilingual example to construct a new sentence. Four of five candidate combinations already appeared in the pack. The remaining prediction was absent in both translation directions and received a Correct rating. The three missing-knowledge ratings reflect appropriate refusals to translate.

The sample covers a limited vocabulary and one grammar rule. Both explanation questions use that rule. The contributor and reviewer were the same person, so the ratings reflect one speaker’s judgment. One genuinely unseen prediction provides limited evidence about construction. These results do not establish general translation accuracy or the effectiveness of model training. [Stage 06B method and verification](../evidence/stage-06b-native-evaluation.md)

## Stage 06 · Fictional software evaluation

**Ready for a local fictional demonstration. Public distribution remains conditional.** The tested workflow preserved its data across a fresh import and three independent consumers. Outstanding dependency advisories, public evidence redaction and access controls for shared hosting are covered in the [engineering review](code-review.md).

## Reproduce on Windows CMD

Use Python 3.13.17 and Node 24.15.0 for the tested configuration. From the root of a fresh checkout, create the three independent environments. The evaluation uses no API credentials or existing database.

```cmd
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
python -m venv examples\language-playground\.venv
examples\language-playground\.venv\Scripts\python.exe -m pip install -r examples\language-playground\requirements.txt
python -m venv integrations\mcp-server\.venv
integrations\mcp-server\.venv\Scripts\python.exe -m pip install -r integrations\mcp-server\requirements.txt
backend\.venv\Scripts\python.exe -X utf8 evaluation\run.py
```

The [runner](../evaluation/run.py) creates a temporary directory, sets the database path before each migration, and uses two independent FastAPI test clients. It clears inherited provider and pack settings, substitutes an offline provider and explicitly passes its own archive to MCP. The reader CLI runs with `-I -S`. The playground and MCP run in their own environments. The runner exits with an error on a failed invariant or score. The directory is removed on exit.

## Dataset and workflow

[Stored lessons](../evaluation/lessons.json) define **Fictional Lantern**. The eight nouns have four spelling variants. Four stored sentences cover sight, sound and possession. Two grammar entries include one usable template and one explicit exception. [Evaluation cases](../evaluation/cases.json) contain the 43 checks. Only the seed file supplies lessons. Five new combinations are held out from the archive. Their component nouns and the sight template are visible by design.

1. Register a fictional language and save all 14 lessons through the REST teaching routes. Check personal confirmation. Correct the first gloss from “lantern” to “lamp” and verify the superseded revision. Repeat a word and a sentence and expect HTTP 409 with the count unchanged.
2. Export private version 1.0.0. Validate the archive with the standalone module, compare the public projection and check that synthetic notes and the earlier gloss are excluded. The reader resolves the alternate spelling and returns the stored example.
3. Migrate a second empty SQLite database. Preview and import without trust. All 14 lessons are pending and zero are eligible for export. Review again with explicit trust. All 14 become self-confirmed. A third import creates zero entries, confirms zero and reports 14 duplicates. Check source type, pack ID and version for each item.
4. Compare every current linguistic field, including nested forms, before and after import. Local IDs, timestamps, notes and revision history are excluded from the comparison. Query the exported ZIP through the standalone CLI, the actual Gradio upload and submit callbacks and a real MCP stdio subprocess. Check all six tools, language metadata, counts, portable IDs, lesson fields and forms. The browser tests separately exercise the Gradio UI.
5. Run the retrieval, prediction and follow-up checks twice with fresh consumer processes and conversations against the same archive. Confirm that the conversation checks never promote a prediction or change stored knowledge.

## Observed results

| Case group | Passed | Criteria |
| --- | ---: | --- |
| Known vocabulary | 8/8 | English to target |
| Reverse vocabulary | 8/8 | Target to English |
| Stored sentences | 4/4 | Two in each direction |
| Grammar | 2/2 | Correct pattern and source |
| Alternative spellings | 4/4 | Parent source and expected meaning |
| Held-out construction | 5/5 | Labeled playground prediction, expected pair and both source IDs. MCP returns missing. |
| Unknown vocabulary | 4/4 | Empty MCP result and offline playground abstention |
| Insufficient knowledge | 3/3 | Same abstention plus a backend fallback with no prediction |
| Duplicate handling | 2/2 | HTTP 409 and unchanged count |
| Conversational follow-ups | 3/3 | Exact second reply in the same backend thread |
| **Total** | **43/43** | Each case counted once |

| Metric | Result | Denominator |
| --- | ---: | --- |
| Exact match | 24/24 | Vocabulary, reverse, sentences and spelling. The MCP field must equal the reference and the playground must quote the expected value. |
| Retrieval success | 26/26 | The 24 exact cases plus two grammar cases. Both consumers must cite the expected record. |
| Unsupported translation rejection | 7/7 | Four unknown terms and three unsupported sentences |
| Knowledge preservation | 14/14 lessons, 4/4 forms | Current records in source, ZIP, imported database and MCP |
| Prediction coverage | 5/5 | Held-out cases with the rule label and correct references. Exact predicted pairs also matched 5/5. |
| Response consistency | 41/41 | Paired structured MCP results, playground replies and applicable REST results. Excludes the two one-time duplicate writes. |

The standalone reader is a spelling lookup and example search, so it was checked separately. The playground grammar request returns a list and the scorer checks each expected rule in it. Portable identifiers vary across exports. Consistency compares responses within one export. The fixture uses one script, one productive pattern and unambiguous senses. The results measure deterministic software behavior on designed examples. They do not estimate real-world translation quality or generalization to unseen grammar.

## Provider and review boundaries

- **Deterministic** — the table above uses local retrieval and rule substitution. Three backend abstentions simulate an unavailable provider. No generation request reached Groq.
- **Mocked** — the [backend regression](../backend/tests/test_active_learning.py) supplies five proposals. One distinct supported proposal and one saved example appear. A duplicate, unsupported text, invalid reference and unsupported gloss are excluded. The [playground regression](../examples/language-playground/test_playground.py) tests a cited prediction, a contextual explanation, an unattested target and a missing reference. The browser fixtures also simulate provider responses and rate limits.
- **Live AI** — zero Stage 06 calls. [Stage 05A](../evidence/stage-05a-codex-mcp.md) documents earlier manual MCP verification separately.
- **Human evaluation** — Stage 06 used authored fictional references. The later Stage 06B review covers one native speaker’s judgments. Independent review and broader coverage remain future work.

## Regression and dependency checks

The [stage record](../evidence/stage-06-evaluation-review.md) provides commands and the lifecycle checklist. Python environments were freshly resolved for installation and dependency checks. Regression suites used existing isolated virtual environments. A clean frontend copy used `npm ci` and the updated lockfile. The initial sandbox denied Vite access to an ancestor directory. A separate temporary checkout resolved that issue and kept generated galleries outside the repository. Pytest used a fresh base directory inside the backend environment after the default temporary path failed.

| Check | Result |
| --- | --- |
| Backend pytest | 143 passed, one Starlette/AnyIO deprecation warning |
| Playground unittest | 19 passed |
| MCP unittest | 11 passed |
| Frontend Vitest | 14 passed in four files |
| TypeScript and Vite production build | Passed. JavaScript 274.84 kB, 85.99 kB gzip. |
| Edge application workflows | 6/6 |
| Edge gallery workflows | 6/6, 40 temporary screenshots |
| Edge playground gallery | 1/1 |
| Python `pip check` | Three existing and three freshly installed environments passed |
| npm audit | Eight affected packages before fixes, four after. Zero critical, three high, one moderate. Production-only audit reported two affected packages. |

The remaining npm packages are React Router, React Router DOM, jsdom and parse5. The final audit recommended major upgrades. The earlier same-major Router upgrade removed some advisories but left the production findings. Do not use an automatic forced upgrade without checking the routing and test changes.

Fresh Python environments were checked with `pip-audit --path`. The scanner returned nonzero results. Counts below are raw rows and include repeated IDs. They are not counts of unique vulnerabilities or demonstrated exploits.

| Environment | Raw rows | Affected packages |
| --- | ---: | --- |
| Backend | 12 | pytest 9.0.1, Starlette 0.50.0 |
| Playground | 66 | Gradio 6.9.0, orjson 3.13.0, Pillow 12.3.0, Starlette 0.52.1 |
| MCP | 12 | MCP 1.26.0, pydantic-settings 2.12.0 |

The Python requirements pin direct dependencies. Transitive versions can change with a fresh install. Review advisories against actual features and transports before release. The tests did not cover a public deployment, production load, the entire Python or Node version range, physical devices or assistive technologies.
