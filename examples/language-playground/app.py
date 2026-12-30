"""Standalone local Gradio playground. No LinguaSeed services or database."""
import os
from html import escape
from pathlib import Path

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
import gradio as gr

from linguaseed_pack import MAX_UPLOAD, PackError, load
from playground import Session, WELCOME, respond

TITLE = "LinguaSeed Playground"
HEADER = """
<header class="mast">
  <div class="mark" aria-hidden="true">L</div>
  <div><h1>LinguaSeed Playground</h1><p>Give your AI a new language in seconds.</p></div>
</header>"""
EMPTY = '<section class="status"><strong>No pack loaded</strong><p>Upload a ZIP to start exploring.</p></section>'
CSS = """
body, .gradio-container { background: #f7f6ed !important; color: #173c30 !important; }
.gradio-container { max-width: 1680px !important; margin: auto !important; padding: 12px 22px !important;
  --body-text-color: #173c30; --body-text-color-subdued: #50665b; --block-background-fill: #fffef8;
  --background-fill-primary: #fffef8; --background-fill-secondary: #eff3e8; --border-color-primary: #d2dece; }
footer { display: none !important; }
.mast { display: flex; align-items: center; gap: 18px; padding: 4px 0 14px; border-bottom: 1px solid #d3ddce; }
.mast h1 { font: 500 clamp(26px, 2.6vw, 36px)/1.15 Georgia, serif; color: #163b2e; letter-spacing: -1.4px; margin: 0; }
.mast p { color: #4e6659; font-size: 17px; margin-top: 6px; }
.mark { background: #163b2e; border-radius: 18px; width: 46px; height: 46px; flex-shrink: 0;
  display: grid; place-items: center; font: italic 30px Georgia; color: #e4edcf; }
#workspace { gap: 18px; margin-top: 0; align-items: flex-start; }
#workspace #left { flex: 0 1 clamp(300px, 25%, 390px) !important; }
#workspace #right { flex: 1 1 60% !important; min-width: 0 !important; }
#workspace #question textarea { font: 17px/1.5 system-ui; padding: 12px 14px; }
#workspace #send { font-size: 17px; min-height: 48px; align-self: flex-end; }
#composer { align-items: flex-end; }
#chat-head { align-items: center; gap: 8px; }
#chat-head .mode { display: inline-flex; gap: 6px; align-items: center; padding: 6px 10px;
  border-radius: 20px; font: 600 13px/1.5 system-ui; background: #e9eee4; color: #375447; }
#chat-head .mode::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: currentColor; }
#chat-head .online, #chat-head:has(input:checked) .offline { display: none; }
#chat-head:has(input:checked) .online { display: inline-flex; background: #d6f1dc; color: #115f38; }
#workspace #ai-toggle { background: #f0f5ec; border: 1px solid #b8cdb8; border-radius: 12px; padding: 9px 12px; }
#ai-toggle label { display: flex; align-items: center; gap: 10px; font: 600 14px/1.5 system-ui; cursor: pointer; }
#ai-toggle input[type=checkbox] { appearance: none; width: 44px; height: 25px; flex: 0 0 44px;
  background: #52685d; border: none; border-radius: 24px; cursor: pointer; margin: 0; box-shadow: none; }
#ai-toggle input[type=checkbox]::before { content: ""; display: block; height: 19px; width: 19px;
  margin: 3px; background: white; border-radius: 50%; transform: none; }
#ai-toggle input[type=checkbox]:checked { background: #126a42; }
#ai-toggle input[type=checkbox]:checked::before { transform: translateX(19px); }
#ai-toggle input:focus-visible { outline: 3px solid #27684f; outline-offset: 3px; }
#workspace #chat .message { font: 17px/1.55 system-ui; max-width: 86%; padding: 6px 10px;
    border-radius: 18px; box-shadow: none; }
#workspace #chat .user { background: #dceadd; border-color: #ccdfcd; border-bottom-right-radius: 5px; }
#workspace #chat .bot { border-color: #dbe7d6; border-bottom-left-radius: 5px; }
#chat .message p { font: inherit; margin: 0; }
#chat .message { overflow-wrap: anywhere; }
#chat .message p { white-space: pre-wrap; }
#workspace #chat .message:has(button) { font-size: 14px; }
#workspace #chat .message button { font-size: 14px; color: #40654e; }
#hint { color: #50665b; font-size: 13px; }
#suggestions { gap: 8px; }
#left, #right { border-radius: 20px; border: 1px solid #d2dece; background: #fffef8; padding: 18px; gap: 10px; }
.status { border-radius: 14px; padding: 16px; background: #f1f1e7; overflow-wrap: anywhere; }
.status strong { font: 500 24px Georgia, serif; }
.status p { font-size: 14px; margin: 6px 0; }
.status.ready { background: #e5f0df; color: #153e30; }
.stats { display: grid; grid-template-columns: 1fr 1.35fr 1fr; gap: 6px; margin-top: 12px; }
.stats div { font-size: 12px; white-space: nowrap; color: #395947; }
.stats b { display: block; font: 600 24px Georgia; }
#upload { border-radius: 14px; background: #f5f8f0; border: 1px dashed #96ac99; }
#upload button { color: #215644; }
#chat { border: 1px solid #dee6d9; background: #fafbf6; border-radius: 14px; }
#chat { padding: 12px; }
#chat .user { background: #dceadd; color: #173c30; }
#chat .bot { color: #163b2e; background: #fffef8; }
#workspace h2 { font: 500 24px Georgia; color: #173c30; margin: 0; }
#workspace button.primary { background: #184d3d; color: white; border: 0; }
#workspace button.secondary { background: #fffef8; border: 1px solid #cad8ca; color: #204c3b; }
#workspace button.secondary:hover { background: #e5f1df; }
#workspace button { border-radius: 10px; font-weight: 600; }
#suggestions button { font-size: 13px; min-height: 38px; }
#notice { font-size: 14px; color: #a13c22; }
#notice:not(:has(p)) { display: none; }
#privacy { font-size: 14px; line-height: 1.55; color: #50665b; }
@media(max-width:800px) {
  .gradio-container { padding: 8px !important; }
  #workspace #left, #workspace #right { padding: 12px; flex-basis: 100% !important; min-width: 0 !important; }
  #workspace #chat .message { max-width: 100%; font-size: 16px; }
  #chat { height: 46dvh !important; min-height: 320px; }
  #workspace #send { flex: 1; }
  #suggestions button { min-width: 130px !important; }
  .mast { gap: 10px; }
  .mast p { font-size: 14px; }
}
"""


KEYBOARD = """
() => {
  // Gradio 6 uses Shift+Enter to submit a multiline Textbox on keypress.
  window.addEventListener("keypress", event => {
    if (event.key !== "Enter" || event.isComposing || !event.target.matches("#question textarea")) return;
    event.stopImmediatePropagation();
    if (!event.shiftKey) {
      event.preventDefault();
      document.querySelector("#send").click();
    }
  }, true);
}
"""


def status(pack, filename=""):
    if pack is None:
        return EMPTY
    name = escape(pack.language["name"])
    version = escape(pack.manifest["version"])
    scripts = escape(", ".join(pack.language["scripts"]))
    counts = pack.manifest["counts"]
    stats = "".join(f"<div><b>{counts[k]}</b>{label}{'' if counts[k] == 1 else 's'}</div>"
                    for k, label in (("vocabulary", "Word"), ("sentences", "Sentence"), ("grammar", "Rule")))
    source = f"<p>{escape(filename)}</p>" if filename else ""
    return (f'<section class="status ready"><strong>{name}</strong>{source}'
            f'<p>Version {version} · {scripts}</p><div class="stats">{stats}</div></section>')


def suggestions(pack):
    questions = ["What languages do you know?", "How many words do you know?",
                 "Translate a word", "Translate a sentence", "Explain a grammar rule", "Generate a new sentence"]
    if pack and pack.vocabulary:
        questions[2] = "Translate " + pack.vocabulary[0]["meaning"][:80]
    if pack and pack.sentences:
        questions[3] = "Translate " + pack.sentences[0]["meaning"][:80]
    return questions


def display(history):
    messages = []
    for turn in history:
        messages.append({"role": turn["role"], "content": turn["content"]})
        if turn.get("origin"):
            title = turn["origin"]
            if turn.get("sources"):
                title += " · View sources"
                messages.append({"role": "assistant", "content": "\n".join(turn["sources"]),
                                 "metadata": {"title": title, "status": "done"}})
            else:
                messages[-1]["content"] += "\n" + title
    return messages


def load_pack(path, session):
    if path:
        try:
            session = Session(pack=load(path))
        except PackError as error:
            return (session, status(session.pack), display(session.history), "", False,
                    f"<p>{escape(str(error))}</p>", *suggestions(session.pack))
    else:
        session = Session()
    filename = Path(path).name if path and not isinstance(path, bytes) else ""
    placeholder = "Ask a question to explore this pack." if session.pack else WELCOME
    chat = gr.update(value=[], placeholder=placeholder)
    return session, status(session.pack, filename), chat, "", False, "", *suggestions(session.pack)


def clear(session):
    session.clear()
    return session, [], ""


def submit(question, session, use_ai):
    turns = respond(session, question, use_ai)
    retry = question if turns and turns[-1].get("failed") else ""
    return session, display(turns), retry


def send_message(question, session, use_ai):
    if question.strip():
        waiting = [{"role": "user", "content": question},
                   {"role": "assistant", "content": "Looking through the pack…",
                    "metadata": {"title": "Preparing your answer", "status": "pending"}}]
        yield session, display(session.history) + waiting, ""
    yield submit(question, session, use_ai)


def build():
    event = dict(api_visibility="private", concurrency_id="playground", show_progress="minimal")
    with gr.Blocks(title=TITLE, analytics_enabled=False, delete_cache=(60, 300)) as demo:
        state = gr.State(Session(), time_to_live=3600)
        gr.HTML(HEADER)
        with gr.Row(elem_id="workspace"):
            with gr.Column(scale=1, min_width=280, elem_id="left"):
                gr.HTML("<h2>Language pack</h2>")
                upload = gr.File(label="Upload Language Pack ZIP", file_types=[".zip"], elem_id="upload",
                                 type="filepath", height=154)
                notice = gr.HTML(elem_id="notice")
                metadata = gr.HTML(EMPTY)
                remove = gr.Button("Remove language pack", variant="secondary")
                gr.HTML("<p>Lookups and saved examples stay on this device. Turn on AI for explanations, "
                        "follow-ups and new sentences. Groq receives your question, recent messages and "
                        "selected lessons. Only enable it for material you can share.</p>", elem_id="privacy")
            with gr.Column(scale=3, min_width=340, elem_id="right"):
                with gr.Row(elem_id="chat-head"):
                    gr.HTML('<h2>Ask your pack</h2><div aria-live="polite">'
                            '<span class="mode offline">Offline Mode - Local knowledge</span>'
                            '<span class="mode online">AI Mode ON - Groq</span></div>')
                    use_ai = gr.Checkbox(label="AI-assisted conversation", value=False,
                                         elem_id="ai-toggle", scale=0, min_width=250)
                    reset = gr.Button("Clear conversation", variant="secondary", size="sm", scale=0)
                chat = gr.Chatbot(placeholder=WELCOME, height="clamp(420px, 59vh, 600px)", show_label=False, elem_id="chat",
                                 layout="bubble", buttons=[], feedback_options=[], allow_tags=False,
                                 render_markdown=False, sanitize_html=True)
                with gr.Row(elem_id="composer"):
                    question = gr.Textbox(placeholder="Ask about a word, sentence or rule…", show_label=False,
                                          lines=3, max_lines=8, max_length=1000, scale=5, elem_id="question")
                    send = gr.Button("Send", variant="primary", scale=0, min_width=110, elem_id="send")
                gr.HTML("Enter to send · Shift + Enter for a new line", elem_id="hint")
                gr.HTML("<h2>Suggested questions</h2>")
                with gr.Row(elem_id="suggestions"):
                    prompts = [gr.Button(label, size="sm", min_width=175) for label in suggestions(None)]
        outputs = [state, metadata, chat, question, use_ai, notice, *prompts]
        upload.upload(lambda path, s: (*load_pack(path, s), None), [upload, state], [*outputs, upload], **event)
        remove.click(lambda s: (*load_pack(None, s), None), state, [*outputs, upload], **event)
        gr.on([reset.click, chat.clear], clear, state, [state, chat, question], **event)
        gr.on([question.submit, send.click], send_message, [question, state, use_ai], [state, chat, question], **event)
        for button in prompts:
            button.click(send_message, [button, state, use_ai], [state, chat, question], **event)
    return demo


def launch(port=7860):
    import logging
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("playground.groq").setLevel(logging.INFO)
    build().launch(server_name="127.0.0.1", server_port=port, share=False, max_file_size=MAX_UPLOAD,
                   theme=gr.themes.Soft(primary_hue="emerald", neutral_hue="stone"), css=CSS, head=f"<script>({KEYBOARD})()</script>",
                   blocked_paths=[str(Path(__file__).resolve().parent / ".env"),
                                  str(Path(__file__).resolve().parent.parent.parent / "backend" / ".env")], show_error=False)


if __name__ == "__main__":
    launch()
