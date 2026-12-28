import html
import time
import traceback
from contextlib import contextmanager

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── Page config (must be the first Streamlit call) ───────────────────────────
st.set_page_config(
    page_title="AI Video Assistant",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ── Lazy, cached backend loading ─────────────────────────────────────────────
# Heavy imports (Whisper, LangChain, vector DB, etc.) happen only when you press
# "Analyse", and only once per server session. The page itself opens instantly.
@st.cache_resource(show_spinner=False)
def load_backend():
    from utils.audio_processor import process_input
    from core.transcriber import transcribe_all
    try:
        from core.summarize import summarize, generate_title
    except ImportError:  # in case your file is named summarizer.py
        from core.summarize import summarize, generate_title
    from core.extractor import (
        extract_action_items,
        extract_key_decisions,
        extract_questions,
    )
    from core.rag_engine import build_rag_chain, ask_question

    return {
        "process_input": process_input,
        "transcribe_all": transcribe_all,
        "summarize": summarize,
        "generate_title": generate_title,
        "extract_action_items": extract_action_items,
        "extract_key_decisions": extract_key_decisions,
        "extract_questions": extract_questions,
        "build_rag_chain": build_rag_chain,
        "ask_question": ask_question,
    }


# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --bg: #0a0a0f;
    --surface: #111118;
    --surface-2: #1a1a25;
    --border: #2a2a3a;
    --accent: #7c3aed;
    --accent-glow: #9f67ff;
    --accent-2: #06b6d4;
    --text: #e8e8f0;
    --text-muted: #8a8ab0;
    --success: #10b981;
    --danger: #ef4444;
}

/* ── Force dark, whatever the browser/OS theme is ── */
html { color-scheme: dark; }
.stApp, .stApp button, .stApp input, .stApp textarea {
    font-family: 'JetBrains Mono', monospace;
}
.stApp { background: var(--bg) !important; }
.stApp, .stMarkdown p, .stMarkdown li { color: var(--text); }
h1, h2, h3, h4, h5, h6 { font-family: 'Syne', sans-serif !important; color: var(--text) !important; }
label, label p { color: var(--text-muted) !important; font-size: 0.8rem !important; }

/* Static grid background (cheap: no animation) */
.stApp::before {
    content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background-image:
        linear-gradient(rgba(124,58,237,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(124,58,237,0.03) 1px, transparent 1px);
    background-size: 40px 40px;
}

/* ── Hide default chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 3rem 5rem; max-width: 1300px; }

/* ── Never dim the page while the pipeline runs ── */
[data-stale="true"], div[data-stale="true"], .element-container[data-stale="true"] {
    opacity: 1 !important; transition: none !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}

/* ── Hero ── */
.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2rem, 5vw, 3.2rem);
    font-weight: 800; line-height: 1.1; margin: 0;
    background: linear-gradient(135deg, #ffffff 0%, var(--accent-glow) 50%, var(--accent-2) 100%);
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero-sub {
    font-size: 0.78rem; color: var(--text-muted);
    letter-spacing: 0.2em; text-transform: uppercase; margin-top: 0.5rem;
}

/* ── Bordered containers = cards ── */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 0.5rem 0.8rem !important;
}
.card-title {
    font-family: 'Syne', sans-serif; font-size: 0.7rem; font-weight: 700;
    letter-spacing: 0.15em; text-transform: uppercase;
    color: var(--text-muted); margin-bottom: 0.6rem;
}
.session-title {
    font-family: 'Syne', sans-serif; font-size: 1.4rem; font-weight: 700; color: var(--text);
}

/* ── Badges ── */
.badge {
    display: inline-block; padding: 0.2rem 0.6rem; border-radius: 4px;
    font-size: 0.65rem; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase;
}
.badge-purple { background: rgba(124,58,237,0.2); color: var(--accent-glow); border: 1px solid rgba(124,58,237,0.3); }
.badge-cyan   { background: rgba(6,182,212,0.15); color: var(--accent-2);    border: 1px solid rgba(6,182,212,0.3); }
.badge-green  { background: rgba(16,185,129,0.15); color: var(--success);    border: 1px solid rgba(16,185,129,0.3); }

/* ── Text input: dark box + visible light text ── */
.stTextInput [data-baseweb="input"],
.stTextInput [data-baseweb="base-input"],
.stTextInput [data-testid="stTextInputRootElement"],
.stTextInput [data-baseweb="input"] > div,
.stTextInput [data-baseweb="base-input"] > div {
    background: var(--surface-2) !important;
    background-color: var(--surface-2) !important;
    border-radius: 8px !important;
}
.stTextInput [data-testid="stTextInputRootElement"] { border: 1px solid var(--border) !important; }
.stTextInput [data-testid="stTextInputRootElement"]:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(124,58,237,0.25) !important;
}
.stTextInput input {
    background: transparent !important;
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important;
    caret-color: var(--accent-glow) !important;
    border: none !important;
}
.stTextInput input::placeholder {
    color: #6a6a8a !important; -webkit-text-fill-color: #6a6a8a !important; opacity: 1 !important;
}
.stTextInput input:-webkit-autofill {
    -webkit-box-shadow: 0 0 0 1000px #1a1a25 inset !important;
    -webkit-text-fill-color: #e8e8f0 !important;
}

/* ── Chat input ── */
[data-testid="stChatInput"] { background: var(--surface-2) !important; border-radius: 10px !important; }
[data-testid="stChatInput"] textarea {
    color: var(--text) !important; -webkit-text-fill-color: var(--text) !important;
    background: transparent !important;
}
[data-testid="stChatInput"] textarea::placeholder { color: #6a6a8a !important; -webkit-text-fill-color: #6a6a8a !important; }
[data-testid="stChatMessage"] { background: var(--surface) !important; border: 1px solid var(--border); border-radius: 12px; }

/* ── Buttons ── */
.stButton > button, .stDownloadButton > button {
    background: linear-gradient(135deg, var(--accent), #5b21b6) !important;
    color: #ffffff !important; border: none !important; border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important; font-weight: 700 !important;
    letter-spacing: 0.05em !important; text-transform: uppercase !important;
}
.stButton > button p, .stDownloadButton > button p { color: #ffffff !important; }
.stButton > button:hover, .stDownloadButton > button:hover { opacity: 0.9 !important; }

/* ── Live pipeline status ── */
.status-bar {
    display: flex; align-items: center; gap: 0.75rem;
    padding: 0.6rem 1rem; background: var(--surface-2);
    border-radius: 8px; margin: 0.35rem 0;
    border: 1px solid var(--border); font-size: 0.8rem;
}
.status-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.dot-pending { background: var(--border); }
.dot-active  { background: var(--accent-glow); box-shadow: 0 0 8px var(--accent-glow); animation: pulse 1.5s infinite; }
.dot-done    { background: var(--success); }
.dot-error   { background: var(--danger); }
.step-time   { margin-left: auto; color: var(--text-muted); font-size: 0.72rem; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }

/* ── Transcript ── */
.transcript-box {
    font-size: 0.82rem; line-height: 1.8; max-height: 320px; overflow-y: auto;
    color: var(--text-muted); white-space: pre-wrap; word-break: break-word;
}

hr { border: none !important; border-top: 1px solid var(--border) !important; margin: 1.5rem 0 !important; }
.stSpinner > div { border-top-color: var(--accent) !important; }
details summary { color: var(--text-muted) !important; }
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
</style>
""", unsafe_allow_html=True)


# ── Constants & helpers ──────────────────────────────────────────────────────
STEPS = [
    ("audio",      "🔊", "Audio processing"),
    ("transcript", "📝", "Transcription"),
    ("title",      "🏷️", "Title generation"),
    ("summary",    "📋", "Summarisation"),
    ("extract",    "🔍", "Action items, decisions & questions"),
    ("rag",        "🧠", "Building chat engine"),
]


def draw_steps(slot, states, times):
    """Draw all step bars in ONE call (much faster than one call per bar)."""
    rows = ""
    for key, icon, label in STEPS:
        t = f'<span class="step-time">{times[key]:.1f}s</span>' if key in times else ""
        rows += (
            f'<div class="status-bar"><div class="status-dot dot-{states[key]}"></div>'
            f'<span>{icon} {label}</span>{t}</div>'
        )
    slot.markdown(rows, unsafe_allow_html=True)


def as_text(x):
    if x is None:
        return "—"
    if isinstance(x, (list, tuple)):
        return "\n".join(f"- {i}" for i in x)
    return str(x)


def card(title, body):
    with st.container(border=True):
        st.markdown(f'<div class="card-title">{title}</div>', unsafe_allow_html=True)
        st.markdown(as_text(body))


def notes_markdown(r):
    return (
        f"# {r['title']}\n\n"
        f"## Summary\n{as_text(r['summary'])}\n\n"
        f"## Action Items\n{as_text(r['action_items'])}\n\n"
        f"## Key Decisions\n{as_text(r['key_decisions'])}\n\n"
        f"## Open Questions\n{as_text(r['open_questions'])}\n"
    )


# ── Session state ─────────────────────────────────────────────────────────────
for key, default in {"result": None, "chat_history": []}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="hero-title" style="font-size:1.6rem">🎬 AI<br>Video</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Meeting Intelligence</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<span class="badge badge-purple">Input</span>', unsafe_allow_html=True)
    source = st.text_input(
        "YouTube URL or file path",
        placeholder="https://youtube.com/watch?v=... or C:\\videos\\meeting.mp4",
    )
    uploaded = st.file_uploader(
    "Or upload a video or audio file",
    type=["mp4", "mp3", "wav", "m4a"],
    )
    if uploaded:
        # Save the upload so the audio processor can read it from a path.
        import os
        import tempfile

        folder = tempfile.mkdtemp()
        source = os.path.join(folder, "upload" + os.path.splitext(uploaded.name)[1].lower())
        with open(source, "wb") as file:
            file.write(uploaded.getbuffer())
    run_btn = st.button("⚡  Analyse", use_container_width=True)

    if st.session_state.result:
        st.markdown("---")
        st.download_button(
            "⬇  Download notes (.md)",
            data=notes_markdown(st.session_state.result),
            file_name="meeting_notes.md",
            mime="text/markdown",
            use_container_width=True,
        )
        if st.session_state.chat_history and st.button("🗑️  Clear chat", use_container_width=True):
            st.session_state.chat_history = []


# ── Main header ───────────────────────────────────────────────────────────────
st.markdown('<div class="hero-title">AI Video Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Transcribe · Summarise · Chat with your meetings</div>', unsafe_allow_html=True)
st.markdown("---")

status_slot = st.empty()


# ── Run pipeline (inline, with live step updates) ────────────────────────────
if run_btn:
    if not source.strip():
        st.warning("Please enter a YouTube URL or a file path in the sidebar.")
    else:
        st.session_state.result = None
        st.session_state.chat_history = []

        states = {k: "pending" for k, *_ in STEPS}
        times = {}
        draw_steps(status_slot, states, times)

        @contextmanager
        def track(key):
            states[key] = "active"
            draw_steps(status_slot, states, times)
            t0 = time.time()
            try:
                yield
            except Exception:
                states[key] = "error"
                draw_steps(status_slot, states, times)
                raise
            times[key] = time.time() - t0
            states[key] = "done"
            draw_steps(status_slot, states, times)

        t_start = time.time()
        try:
            with st.spinner("Loading AI engine (only slow the first time)…"):
                B = load_backend()

            with track("audio"):
                chunks = B["process_input"](source.strip())

            with track("transcript"):
                transcript = B["transcribe_all"](chunks)

            with track("title"):
                title = B["generate_title"](transcript)

            with track("summary"):
                summary = B["summarize"](transcript)

            with track("extract"):
                action_items = B["extract_action_items"](transcript)
                decisions = B["extract_key_decisions"](transcript)
                questions = B["extract_questions"](transcript)

            with track("rag"):
                rag_chain = B["build_rag_chain"](transcript)

            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
            }
            status_slot.success(f"✅ Analysis complete in {time.time() - t_start:.0f}s")

        except Exception as e:
            st.error(f"Pipeline stopped: {e}")
            with st.expander("Technical details"):
                st.code(traceback.format_exc())


# ── Results ───────────────────────────────────────────────────────────────────
r = st.session_state.result

if r:
    with st.container(border=True):
        st.markdown('<div class="card-title">📌 Session title</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="session-title">{html.escape(as_text(r["title"]))}</div>',
                    unsafe_allow_html=True)

    col1, col2 = st.columns([3, 2], gap="medium")
    with col1:
        card("📋 Summary", r["summary"])
    with col2:
        with st.expander("📝 Full transcript", expanded=False):
            st.markdown(f'<div class="transcript-box">{html.escape(as_text(r["transcript"]))}</div>',
                        unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        card("✅ Action items", r["action_items"])
    with c2:
        card("🔑 Key decisions", r["key_decisions"])
    with c3:
        card("❓ Open questions", r["open_questions"])

    st.markdown("---")
    st.markdown("### 💬 Chat with your meeting")

    chat_area = st.container()
    prompt = st.chat_input("Ask anything about this meeting…")

    with chat_area:
        for m in st.session_state.chat_history:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])

        if prompt and prompt.strip():
            q = prompt.strip()
            with st.chat_message("user"):
                st.markdown(q)
            with st.chat_message("assistant"):
                with st.spinner("Thinking…"):
                    try:
                        # ask_question comes from the cached backend loaded earlier
                        answer = load_backend()["ask_question"](r["rag_chain"], q)
                    except Exception as e:
                        answer = f"Sorry, something went wrong: {e}"
                st.markdown(answer)
            st.session_state.chat_history.append({"role": "user", "content": q})
            st.session_state.chat_history.append({"role": "assistant", "content": answer})

        if not st.session_state.chat_history and not prompt:
            st.caption("Try: “What were the main decisions made?”")

elif not run_btn:
    st.markdown("""
<div style="display:flex;flex-direction:column;align-items:center;padding:4rem 2rem;text-align:center">
<div style="font-size:4rem;margin-bottom:1rem">🎬</div>
<div style="font-family:'Syne',sans-serif;font-size:1.5rem;font-weight:700;margin-bottom:0.5rem">Ready to Analyse</div>
<div style="color:#8a8ab0;font-size:0.85rem;max-width:380px;line-height:1.7">
Paste a YouTube URL or a local file path in the sidebar, then press <strong>Analyse</strong>.</div>
<div style="margin-top:2rem;display:flex;gap:1rem;flex-wrap:wrap;justify-content:center">
<span class="badge badge-purple">Transcription</span>
<span class="badge badge-cyan">Summarisation</span>
<span class="badge badge-green">RAG Chat</span></div>
</div>""", unsafe_allow_html=True)