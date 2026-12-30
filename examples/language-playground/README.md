# LinguaSeed Playground

Give your AI a new language in seconds.

The playground is a standalone Python and Gradio application. It reads a LinguaSeed ZIP into a browser session and answers questions without a LinguaSeed server, database, conversation history or model training.

## Start on Windows CMD

Use Python 3.11 or newer. From the repository root, run these commands in a separate terminal. The example was tested with Python 3.13.

```cmd
cd examples\language-playground
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open [the local playground](http://127.0.0.1:7860). The app binds to loopback with sharing disabled. Stop it with Ctrl+C.

To distribute the example separately, copy `app.py`, `playground.py`, `linguaseed_pack.py`, `requirements.txt`, `.env.example` and this README. The standalone reader is a byte-for-byte copy of the [Stage 04 reader](../../backend/linguaseed_pack.py). The repository test checks for drift. To refresh it from the repository root, run `copy /Y backend\linguaseed_pack.py examples\language-playground\linguaseed_pack.py`. Include the [fictional demo ZIP](../../language-packs/fictional-meadow.zip) separately if desired. Never include a real .env file or a private pack in a distribution.

## Try the before and after demonstration

1. Ask **What languages are available?** before uploading. The playground explains that it has no pack knowledge.
2. Upload `language-packs\fictional-meadow.zip`. The validated pack displays Fictional Meadow, version 1.0.0, two words, one sentence and one grammar rule.
3. Ask **How many words do you know?**, **Translate tree**, **What does nóru mean?** or **Translate noru**. The last two use the original spelling and its alternative.
4. Ask **Translate I see the tree**, **Explain a grammar rule** and **Generate a new sentence**. The sample supports a local prediction with references to a noun and a rule.
5. Ask for an unknown word. With Groq disabled, the app reports insufficient knowledge.
6. If sharing is permitted, enable **AI-assisted conversation** and ask **Suggest a new sentence using sky**. Follow up with **Why did you use that pattern?**. Predictions are labeled for review.
7. **Clear conversation** keeps the pack. Upload a replacement to reset chat and consent. **Remove language pack** returns to the unloaded state.

Press **Enter** to send and **Shift+Enter** to start a new line. Expand **View sources** to see the lessons behind an answer. The label distinguishes confirmed knowledge, a rule-based prediction and an AI prediction. If a request fails, the question remains in the input. A rate limit includes the wait time when Groq provides it.

Ask “What languages do you know?” or “Which language can you speak?” to see the same summary. Try “Show me your words” and “List the sentences in this pack”. These work in both modes. Use the toggle beside the chat heading to choose **Offline Mode - Local knowledge** or **AI Mode ON - Groq**. The app starts offline and resets to offline when you replace or remove a pack.

## Configuration and privacy

Local lookups, counts, grammar and supported templates require no key. For optional Groq predictions, set `GROQ_API_KEY` and optionally `GROQ_MODEL` in the environment or a local `.env` created from `.env.example`. Environment variables take precedence. If the example has no local `.env`, a repository checkout can read the existing `backend/.env` directly. A local file with an empty key disables that fallback. The default model is `openai/gpt-oss-120b`.

Enabling Groq permits sending the question, language metadata, up to six recent messages and selected lesson excerpts. Review the pack’s sharing terms first. The app sends up to 32 lessons within an 11,000-byte lesson budget. It makes one request per eligible turn with a 20-second timeout and no automatic retries. Missing credentials, unavailable service and rate limits leave local lookups available.

Each browser session holds its own validated pack and up to 12 exchanges in Gradio state. A successful replacement clears the conversation. Gradio temporarily caches uploaded files and schedules cleanup every minute for files older than five minutes. Removing a pack clears session knowledge immediately. It does not guarantee secure deletion of temporary files. The local server is intended for a single user.

The [pack specification](../../docs/language-pack-specification.md) defines ZIP limits and integrity checks. Pack content is treated as data. The app labels retrieved lessons as confirmed pack knowledge based on the exporter’s selection. A ZIP cannot authenticate a speaker. Local construction requires a paired single-slot rule, a matching vocabulary category and script, and no exceptions. Groq predictions must cite selected IDs and use attested target tokens. This check cannot establish grammatical correctness.

The console reports the completion status, token count and failure category. It omits keys, pack content, questions and provider response bodies. GPT-OSS uses low reasoning effort and a 1,600-token completion limit.

## Verify

From this directory in a repository checkout, run `.venv\Scripts\python.exe -m unittest -v`. Tests use the public fictional sample and a synthetic second pack. For the browser evidence, ensure port 7861 is free and open CMD in `frontend` and run `npm.cmd run evidence:playground` with the frontend test dependencies and Edge installed. This starts only an isolated Gradio fixture with mocked Groq. See the [Stage 04A.2 gallery](../../evidence/stage-04a-playground.md#stage-04a2-gallery).
