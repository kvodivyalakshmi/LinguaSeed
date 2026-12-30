# Stage 06B · Native-speaker evaluation

**Complete · 31 December 2026.** The project owner, a native Sourashtra speaker, rated all 18 cases Correct. The saved aggregate matched the scores recalculated from the private worksheet ratings.

## Private workflow

The [evaluation runner](../evaluation/native.py) uses the local MCP and backend Python environments described in the [Stage 06 setup](../docs/evaluation-report.md#reproduce-on-windows-cmd). It reads a speaker-selected Sourashtra ZIP, validates it with the standalone reader and compares its bytes before and after the run. It records the pack digest, version, questions, responses, references, expected behavior and run identifier in the ignored directory `local-data/native-evaluation/`. The public evidence contains aggregate counts only.

The runner checks Git exclusions and tracked paths before writing. The review uses a static HTML file with no external resources. Pack strings are escaped as text. The browser downloads ratings locally. The runner does not open SQLite or call a model provider. Running preparation again checks for identical content and protects an existing worksheet from replacement.

## Case selection and observed behavior

The selected pack was version 1.0.0. The runner takes distinct eligible inputs in archive order. For translations it asks the actual local MCP server over stdio and displays the relevant fields of its structured result. It retains all returned matches and usage attributes. The two grammar questions examine the explanation and the pattern with its example from one rule. The missing-knowledge probes use two English words and one sentence. The runner retains a probe only when the server reports missing with an empty result.

| Category | Prepared | Observed |
| --- | ---: | --- |
| Vocabulary | 5 | 5 confirmed lookups |
| Reverse vocabulary | 3 | 3 confirmed lookups |
| Sentence translation | 4 | 4 confirmed retrievals |
| Unseen sentence prediction | 1 | 1 local rule prediction, absent in both directions |
| Grammar explanation | 2 | 2 questions on the same stored rule |
| Missing knowledge | 3 | 3 missing results with no translation |
| Total | 18 | 14 stored responses, 1 prediction, 3 abstentions |

The backend loads the validated lessons into in-memory read views and calls the existing `generate` function with no provider proposals. It uses a stored bilingual example to align the rule. Five candidate combinations were available. Four already appeared as saved sentences. The remaining candidate passed normalized comparison against saved entries, embedded examples and alternative forms. MCP exact translation returned missing for both the target and English gloss. The worksheet marks the result as a prediction. It carries the supporting portable source IDs.

Confirmed retrieval returns existing pack entries and their source references. Rule-based prediction combines stored evidence to form a new sentence. The speaker’s rating evaluates the proposed sentence without adding it to the pack.

The contributor and reviewer were the same person. The offline review covers a limited vocabulary, one grammar rule and just one genuinely unseen prediction. The two grammar questions share the same evidence. These results do not establish general translation accuracy, performance across dialects or model training effectiveness.

## Review and scoring

From the project root in Windows CMD, open the worksheet and choose one rating per case. Optional comments and corrections stay in the downloaded file. For missing knowledge, rate the appropriateness of the refusal. Download the JSON before closing the page. Save it as `ratings.json` beside the worksheet. If the browser uses its Downloads directory, move the completed file to the ignored directory. Keep earlier reviews separately if needed.

```cmd
start "" "local-data\native-evaluation\worksheet.html"
git check-ignore -v -- local-data/native-evaluation/ratings.json
python -B evaluation\native.py score
```

The scorer verifies the matching run ID, rejects duplicate and unknown case IDs and accepts only the four worksheet ratings or an empty rating. It writes `aggregate.json` locally and prints counts only. The numerator is Correct. The denominator is Correct plus Partially correct plus Incorrect. Partials are reported separately and receive no full credit. Cannot evaluate and unreviewed cases have separate counts and are excluded from the denominator. A zero denominator means no score is available.

| Native-speaker metric | Correct / scored | Partially correct | Incorrect | Cannot evaluate | Unreviewed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vocabulary retrieval, both directions | 8/8 | 0 | 0 | 0 | 0 |
| Sentence retrieval | 4/4 | 0 | 0 | 0 | 0 |
| Grammar prediction acceptance | 1/1 | 0 | 0 | 0 | 0 |
| Grammar explanations | 2/2 | 0 | 0 | 0 | 0 |
| Missing-knowledge rejection | 3/3 | 0 | 0 | 0 | 0 |
| **Overall acceptance** | **18/18** | **0** | **0** | **0** | **0** |

The 18 ratings cover 14 retrieved responses, one prediction and three appropriate abstentions. The [evaluation report](../docs/evaluation-report.md#stage-06b--offline-sourashtra-review) shows the distribution. Only aggregate counts were transferred to public documentation.

## Verification and decisions

- Checked `git check-ignore -v` and `git ls-files -- local-data/native-evaluation` before preparation. The directory was ignored and contained no tracked entries.
- Ran `integrations\mcp-server\.venv\Scripts\python.exe -B -X utf8 evaluation\native.py prepare "<PRIVATE_PACK_PATH>"` twice. Both runs produced the same 18 cases. The first setup attempts exposed a Windows path separator mismatch and a missing reader import. Both were corrected before writing the worksheet.
- Checked the original archive bytes, the five rule candidates, four stored targets, two absence checks and unique case IDs during preparation.
- At closure, read the local aggregate and recalculated all six metrics from the saved cases and ratings in memory. Verified the run identifier, worksheet content, 18 unique ratings, category totals and every exclusion count. All results matched the reported scores.
- Rechecked Git exclusions for the worksheet, case data, ratings, aggregate and private pack directory. Verified the public documentation links and checked the proposed files for private examples, source references, fingerprints and personal paths.
- Used an isolated Edge session with six fictional cards to check the JSON download, escaping, comments, all four ratings and skipped cases. The scorer rejected mismatched runs, duplicate IDs and unknown IDs. These were software checks only.
- Added the runner and this record, and updated README, roadmap, evidence index and model log. No external inference, training, database modification, commit or push took place.

## Original request

The private pack location is replaced with a placeholder for publication.

```text
Project: LinguaSeed AI
Stage 06B: Native-Speaker Evaluation

Stages 01 through 06A.1 are complete.

Read AGENTS.md, docs/evaluation-report.md,
existing evaluation scripts and MCP documentation.

OBJECTIVE

Conduct a reproducible real-language evaluation
using the existing Sourashtra language pack.

The project owner is a native Sourashtra speaker
and will manually evaluate the responses.

1. PRIVATE EVALUATION

Use the existing local pack:

<PRIVATE_PACK_PATH>

Never modify the pack or production database.

Store all private evaluation inputs, outputs
and worksheets in a Git-ignored directory.

Verify Git exclusions before writing private data.

2. EVALUATION CASES

Prepare approximately 20 evaluation cases based
on available knowledge.

Include where supported:

- 5 vocabulary lookups
- 3 reverse vocabulary lookups
- 4 confirmed sentence translations
- 3 grammar-based unseen sentence predictions
- 2 grammar explanation questions
- 3 missing-knowledge questions

Clearly distinguish stored translations from
newly constructed predictions.

Verify unseen sentences are absent from the
original language pack.

Do not artificially force unsupported examples.

3. EXECUTION

Use actual LinguaSeed retrieval and prediction
functionality wherever applicable.

Use MCP for supported retrieval operations.

Use existing local grammar construction for
predictions where supported.

Do not use live Groq or other external providers.

Record actual responses, source references,
expected behavior and evaluation category.

Do not manually invent responses to improve
evaluation results.

4. REVIEW WORKSHEET

Generate a simple HTML evaluation worksheet
that opens locally in a browser.

Include:

- Question
- Actual system answer
- Evaluation category
- Source type
- Correct
- Partially correct
- Incorrect
- Cannot evaluate
- Optional comments and corrected translation

Allow the native speaker to download completed
ratings as JSON.

Make the worksheet easy to use and readable.

Do not require additional servers.

5. SCORING

Provide a script to calculate:

- Vocabulary retrieval accuracy
- Sentence retrieval accuracy
- Grammar prediction acceptance
- Missing-knowledge rejection
- Overall native-speaker acceptance

Report actual counts and denominators.

Exclude unreviewed and cannot-evaluate cases
from scored denominators and report separately.

Report partial ratings separately.

Do not fabricate human ratings.

6. PUBLIC EVIDENCE

Create evidence/stage-06b-native-evaluation.md.

Record the methodology and limitations.
Mark human evaluation results as pending
until actual ratings are available.

Provide a safe process for importing the
completed ratings and updating aggregate results.

Do not publish private language examples,
personal information or private file paths.

Update README, roadmap, evidence index and
model usage log.

7. CONSTRAINTS

No paid APIs.
No model training.
No production database changes.
No automatic Git commit or push.

Provide the exact worksheet location,
Windows CMD instructions and next steps
for completing the manual evaluation.
```
