import base64
import html
import os
import re
import time
import uuid

import logfire
import requests
import streamlit as st
from dotenv import load_dotenv
from PIL import Image

# Load environment variables explicitly from the root directory
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv(dotenv_path=env_path)


# Initialize Logfire
LOGFIRE_STATUS = "Unknown"
try:
    token = os.getenv("LOGFIRE_TOKEN")
    base_url = os.getenv("LOGFIRE_BASE_URL")
    # EU Logfire v2 tokens must hit the EU endpoint.
    if not base_url and token and token.startswith("pylf_v2_eu_"):
        base_url = "https://logfire-eu.pydantic.dev"
    if not token:
        print("ERROR: LOGFIRE_TOKEN is empty or None!")
        LOGFIRE_STATUS = "Standby (LOGFIRE_TOKEN not set)"
    else:
        logfire.configure(
            token=token,
            advanced=logfire.AdvancedOptions(base_url=base_url) if base_url else None,
        )
        LOGFIRE_STATUS = "Connected & Tracing"
except Exception as e:
    print(f"Logfire Init Error in UI: {e}")
    LOGFIRE_STATUS = f"Standby (Error: {e})"


# --- PAGE CONFIG ---
LOGO_PATH = os.path.join(os.path.dirname(__file__), "..", "uet_logo.webp")
try:
    PAGE_ICON = Image.open(LOGO_PATH)
except OSError:
    PAGE_ICON = "🤖"

st.set_page_config(
    page_title="UET Agentic Assistant",
    page_icon=PAGE_ICON,
    layout="wide",
)

# Visual theme only. Colors follow the senewtech.com blue-to-cyan gradient.
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --ink: #0f2744;
        --muted: #4b6075;
        --blue: #2563eb;
        --cyan: #06b6d4;
        --line: rgba(37, 99, 235, 0.14);
        --gradient: linear-gradient(135deg, #2563eb 0%, #0891b2 55%, #06b6d4 100%);
    }

    html, body, [class*="css"] {
        font-family: Inter, "Segoe UI", sans-serif;
    }

    .stApp {
        color: var(--ink);
        background:
            radial-gradient(900px 520px at 100% -10%, rgba(37, 99, 235, 0.18), transparent 60%),
            radial-gradient(760px 480px at -10% 110%, rgba(6, 182, 212, 0.16), transparent 55%),
            linear-gradient(160deg, #f8fafc 0%, #ffffff 46%, #eff6ff 100%);
    }

    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        background-image:
            linear-gradient(rgba(59, 130, 246, 0.045) 1px, transparent 1px),
            linear-gradient(90deg, rgba(59, 130, 246, 0.045) 1px, transparent 1px);
        background-size: 42px 42px;
        mask-image: linear-gradient(180deg, rgba(0,0,0,0.55), transparent 85%);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.88);
        border-right: 1px solid var(--line);
        backdrop-filter: blur(16px);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.4rem;
    }

    .side-brand {
        position: relative;
        z-index: 1;
    }

    .side-brand {
        display: flex;
        gap: 0.8rem;
        align-items: center;
        margin: 0.2rem 0 1rem;
    }

    .mark {
        width: 46px;
        height: 46px;
        border-radius: 14px;
        display: grid;
        place-items: center;
        color: white;
        font-weight: 700;
        background: var(--gradient);
        box-shadow: 0 10px 24px rgba(37, 99, 235, 0.28);
    }

    .side-title {
        margin: 0;
        color: var(--ink);
        letter-spacing: -0.03em;
    }

    .side-title {
        font-size: 1.25rem;
        font-weight: 700;
    }

    .side-sub {
        color: var(--muted);
    }

    .side-sub {
        font-size: 0.82rem;
    }

    [data-testid="stSidebar"] [data-testid="stAlert"] {
        background: white;
        border: 1px solid var(--line);
        border-radius: 14px;
        color: var(--ink);
        box-shadow: inset 0 3px 0 #2563eb, 0 8px 24px rgba(15, 39, 68, 0.04);
    }

    [data-testid="stBaseButton-primary"] {
        background: var(--gradient);
        border: 0;
        color: white;
        border-radius: 14px;
        min-height: 2.8rem;
        font-weight: 600;
        box-shadow: 0 10px 22px rgba(37, 99, 235, 0.25);
    }

    [data-testid="stBaseButton-primary"]:hover {
        color: white;
        filter: brightness(1.05);
    }

    .welcome {
        margin: 16vh auto 2rem;
        max-width: 720px;
        text-align: center;
    }

    .welcome-kicker {
        font-size: clamp(1.4rem, 3.2vw, 1.9rem);
        font-weight: 500;
        color: var(--muted);
        letter-spacing: -0.01em;
    }

    .welcome .welcome-title {
        margin: 0.1rem 0 0.8rem;
        padding: 0;
        font-size: clamp(2rem, 5.2vw, 3rem);
        font-weight: 700;
        line-height: 1.12;
        letter-spacing: -0.035em;
        background: var(--gradient);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }

    .welcome [data-testid="stHeaderActionElements"] {
        display: none;
    }

    .welcome-sub {
        margin: 0 auto;
        max-width: 560px;
        font-size: 1rem;
        color: var(--muted);
    }

    .welcome-modes {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-top: 1.1rem;
    }

    .welcome-modes span {
        padding: 0.3rem 0.8rem;
        border: 1px solid var(--line);
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.8);
        color: #334155;
        font-size: 0.85rem;
        font-weight: 500;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }

        .welcome {
            margin-top: 8vh;
        }

        [data-testid="stChatMessage"] {
            border-radius: 14px;
        }
    }

    [data-testid="stChatMessage"] {
        background: rgba(255, 255, 255, 0.9);
        border: 1px solid var(--line);
        border-radius: 18px;
        box-shadow: 0 10px 28px rgba(15, 39, 68, 0.05);
        padding: 0.35rem 0.2rem;
        margin-bottom: 0.7rem;
    }

    [data-testid="stChatInput"] {
        background: white;
        border: 1px solid var(--line);
        border-radius: 18px;
        box-shadow: 0 12px 32px rgba(37, 99, 235, 0.08);
    }

    [data-testid="stChatInput"] textarea {
        color: var(--ink);
        font-size: 1rem;
    }

    [data-testid="stChatInputSubmitButton"] {
        background: var(--gradient);
        border-radius: 12px;
        color: white;
    }

    [data-testid="stExpander"] {
        background: white;
        border: 1px solid var(--line);
        border-radius: 14px;
    }

    [data-testid="stStatusWidget"] {
        background: white;
        border: 1px solid var(--line);
        border-radius: 14px;
    }

    /* --- ChatGPT/Claude-style thinking indicator --- */
    .thinking {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding: 0.45rem 0.1rem;
    }

    .thinking-dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        background: var(--gradient);
        animation: thinking-pulse 1.4s ease-in-out infinite;
    }

    .thinking-text {
        font-size: 1rem;
        font-weight: 500;
        background: linear-gradient(90deg, #94a3b8 0%, #94a3b8 38%, #0f2744 50%, #94a3b8 62%, #94a3b8 100%);
        background-size: 250% 100%;
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
        animation: thinking-shimmer 1.9s linear infinite;
    }

    @keyframes thinking-shimmer {
        from { background-position: 100% 0; }
        to { background-position: -150% 0; }
    }

    @keyframes thinking-pulse {
        0%, 100% { transform: scale(0.75); opacity: 0.55; }
        50% { transform: scale(1.1); opacity: 1; }
    }

    [data-testid="stChatMessage"] [data-testid="stExpander"] {
        background: transparent;
        border: none;
        box-shadow: none;
    }

    [data-testid="stChatMessage"] [data-testid="stExpander"] details {
        border: none;
    }

    [data-testid="stChatMessage"] [data-testid="stExpander"] summary {
        padding: 0.2rem 0.1rem;
        width: fit-content;
        color: #64748b;
    }

    [data-testid="stChatMessage"] [data-testid="stExpander"] summary p {
        font-size: 0.9rem;
        font-weight: 500;
    }

    [data-testid="stChatMessage"] [data-testid="stExpander"] summary:hover,
    [data-testid="stChatMessage"] [data-testid="stExpander"] summary:hover p {
        color: var(--ink);
    }

    .thought-step {
        position: relative;
        padding: 0.12rem 0 0.12rem 1.1rem;
        color: #475569;
        font-size: 0.9rem;
    }

    .thought-step::before {
        content: "";
        position: absolute;
        left: 0.15rem;
        top: 0.62rem;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: var(--cyan);
    }

    .thought-head {
        margin: 0.7rem 0 0.2rem;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #64748b;
    }

    .thought-source {
        margin: 0.3rem 0;
        padding: 0.45rem 0.75rem;
        border-left: 2px solid rgba(6, 182, 212, 0.45);
        color: #64748b;
        font-size: 0.84rem;
        line-height: 1.45;
        white-space: pre-wrap;
    }

    .block-container {
        padding-top: 2.6rem;
    }

    /* --- Sidebar: quiet, ChatGPT/Claude-style layout --- */
    [data-testid="stSidebar"] > div:first-child {
        padding-top: 0.3rem;
    }

    [data-testid="stSidebarHeader"] {
        height: 2.75rem;
    }

    [data-testid="stSidebarUserContent"] {
        padding-top: 0;
    }

    [data-testid="stSidebar"] [data-testid^="stBaseButton-"] > div {
        justify-content: flex-start;
        width: 100%;
    }

    .side-brand.with-logo {
        justify-content: center;
        gap: 0.85rem;
        margin: -1rem 0 0.9rem;
        padding: 0 0.15rem 1rem;
        border-bottom: 1px solid var(--line);
    }

    .side-logo {
        width: 66px;
        height: 66px;
        object-fit: contain;
        flex-shrink: 0;
        filter: drop-shadow(0 4px 10px rgba(15, 39, 68, 0.14));
    }

    .side-brand.with-logo .side-title {
        font-size: 1.15rem;
        letter-spacing: -0.01em;
        line-height: 1.2;
    }

    .side-brand.with-logo .side-sub {
        font-size: 0.82rem;
        margin-top: 0.1rem;
    }

    .side-label {
        margin: 1rem 0 0.2rem 0.6rem;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #475569;
    }

    [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {
        justify-content: flex-start;
        min-height: 2.5rem;
        padding: 0 0.8rem;
        background: white;
        border: 1px solid rgba(15, 39, 68, 0.12);
        border-radius: 10px;
        color: var(--ink);
        font-size: 0.9rem;
        font-weight: 500;
        box-shadow: 0 1px 2px rgba(15, 39, 68, 0.05);
    }

    [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {
        background: #f8fbff;
        border-color: rgba(37, 99, 235, 0.35);
        color: var(--ink);
    }

    [data-testid="stSidebar"] [data-testid="stBaseButton-tertiary"] {
        justify-content: flex-start;
        min-height: 2.1rem;
        padding: 0.35rem 0.6rem;
        border-radius: 8px;
        color: #1e293b;
        font-size: 0.9rem;
        font-weight: 500;
        text-align: left;
    }

    [data-testid="stSidebar"] [data-testid="stBaseButton-tertiary"]:hover {
        background: rgba(37, 99, 235, 0.08);
        color: var(--blue);
    }

    [data-testid="stSidebar"] [data-testid="stBaseButton-tertiary"] p {
        font-size: 0.9rem;
    }

    [data-testid="stSidebar"] [data-testid="stBaseButton-tertiary"] [data-testid="stIconMaterial"] {
        color: var(--blue);
    }

    .side-recent, .side-empty {
        padding: 0.3rem 0.6rem;
        font-size: 0.85rem;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .side-recent {
        color: #475569;
    }

    .side-empty {
        color: #94a3b8;
        font-size: 0.8rem;
    }

    [data-testid="stSidebar"] [data-testid="stCheckbox"] {
        padding-left: 0.6rem;
    }

    [data-testid="stSidebar"] [data-testid="stCheckbox"] p {
        font-size: 0.875rem;
        color: #334155;
    }

    .side-foot {
        display: grid;
        gap: 0.45rem;
        margin-top: 1.2rem;
        padding: 0.9rem 0.6rem 0;
        border-top: 1px solid var(--line);
        font-size: 0.78rem;
        color: #64748b;
    }

    .side-foot .dot {
        display: inline-block;
        width: 7px;
        height: 7px;
        margin-right: 0.5rem;
        border-radius: 50%;
        background: #f59e0b;
    }

    .side-foot .dot.ok {
        background: #10b981;
        box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
    }

    .side-foot .dot.idle {
        background: #94a3b8;
    }

    .side-credit {
        margin-top: 1rem;
        padding: 0.85rem 0.9rem;
        border-radius: 12px;
        background: linear-gradient(135deg, rgba(37, 99, 235, 0.07), rgba(6, 182, 212, 0.09));
        border: 1px solid var(--line);
        line-height: 1.4;
    }

    .side-credit-label {
        font-size: 0.7rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #64748b;
    }

    .side-credit-name {
        margin-top: 0.2rem;
        font-size: 0.86rem;
        font-weight: 700;
        color: var(--ink);
    }

    .side-credit-id {
        font-size: 0.8rem;
        font-weight: 500;
        color: var(--blue);
    }

    @media (max-width: 768px) {
        .block-container {
            padding-top: 2.2rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- AVATARS ---
AI_AVATAR = "🤖"
USER_AVATAR = "👤"


# --- SESSION MANAGEMENT ---
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    logfire.info(f"✨ New User Session Created: {st.session_state.session_id}")

if "messages" not in st.session_state:
    st.session_state.messages = []


# --- SIDEBAR ---
EXPLORE_UET = [
    (":material/school:", "MS programs in Data Science & AI", "Which MS programs does UET Lahore offer in data science and AI, and at which campuses?"),
    (":material/menu_book:", "M.Sc. Data Science courses", "What are the core courses of M.Sc. Data Science at UET?"),
    (":material/how_to_reg:", "Admissions & entry test", "How do I get admission to UET Lahore, and which entry test is required?"),
    (":material/payments:", "Fees & scholarships", "What is the first semester MS fee at UET for Fall 2026, and which scholarships are available?"),
]

COMPARE_UNIVERSITIES = [
    (":material/compare_arrows:", "UET vs FAST vs LUMS for CS", "Compare BS Computer Science at UET, FAST-NUCES and LUMS: fees, entry test and duration."),
    (":material/balance:", "ITU vs COMSATS for AI", "Compare the AI and Data Science programs at ITU and COMSATS."),
    (":material/work:", "IT careers in Pakistan", "What does Pakistan's IT industry look like for computer science graduates?"),
]


@st.cache_data
def _logo_data_uri(path: str) -> str:
    try:
        with open(path, "rb") as f:
            return "data:image/webp;base64," + base64.b64encode(f.read()).decode()
    except OSError:
        return ""


def _render_recent(slot) -> None:
    questions = [m["content"] for m in st.session_state.messages if m["role"] == "user"]
    with slot.container(gap=None):
        if not questions:
            st.markdown('<div class="side-empty">Your questions will appear here.</div>', unsafe_allow_html=True)
            return
        for question in reversed(questions[-5:]):
            first_line = question.split("\n")[0].removeprefix("🎙️ ").strip()
            st.markdown(
                f'<div class="side-recent" title="{html.escape(first_line)}">{html.escape(first_line)}</div>',
                unsafe_allow_html=True,
            )


with st.sidebar:
    logo_uri = _logo_data_uri(LOGO_PATH)
    logo_html = f'<img class="side-logo" src="{logo_uri}" alt="UET Lahore logo">' if logo_uri else '<div class="mark">AI</div>'
    st.markdown(
        f"""
        <div class="side-brand with-logo">
            {logo_html}
            <div>
                <div class="side-title">UET Lahore</div>
                <div class="side-sub">Agentic AI Assistant</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("New chat", icon=":material/edit_square:", width="stretch", type="secondary"):
        logfire.warn(f"🗑️ Memory Wipe Triggered for session: {st.session_state.session_id}")
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    for section, prompts in (("Explore UET", EXPLORE_UET), ("Compare universities", COMPARE_UNIVERSITIES)):
        st.markdown(f'<div class="side-label">{section}</div>', unsafe_allow_html=True)
        with st.container(gap=None):
            for icon, label, question in prompts:
                if st.button(label, icon=icon, key=f"suggest_{label}", type="tertiary", width="stretch"):
                    st.session_state.pending_prompt = question

    st.markdown('<div class="side-label">Recent</div>', unsafe_allow_html=True)
    recent_slot = st.empty()
    _render_recent(recent_slot)

    st.markdown('<div class="side-label">Settings</div>', unsafe_allow_html=True)
    speak_replies = st.toggle("Read answers aloud", value=False)

    tracing_dot = "ok" if LOGFIRE_STATUS.startswith("Connected") else "idle"
    st.markdown(
        f"""
        <div class="side-foot">
            <div><span class="dot {tracing_dot}"></span>Logfire · {html.escape(LOGFIRE_STATUS)}</div>
            <div><span class="dot ok"></span>Session · {st.session_state.session_id[:8]}</div>
        </div>
        <div class="side-credit">
            <div class="side-credit-label">Designed &amp; Developed By</div>
            <div class="side-credit-name">MUHAMMAD IMRAN SHABBIR</div>
            <div class="side-credit-id">2025-MSDS-102</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# --- MAIN CHAT ---
# Shown only on an empty chat, like ChatGPT and Claude.
welcome_slot = st.empty()
if not st.session_state.messages:
    welcome_slot.markdown(
        """
        <div class="welcome">
            <div class="welcome-kicker">Welcome to</div>
            <h1 class="welcome-title">UET Agentic Assistant</h1>
            <p class="welcome-sub">Ask about programs, admissions, fees and courses, or compare UET with ITU, FAST, LUMS and COMSATS.</p>
            <div class="welcome-modes">
                <span>💬 Type</span><span>🎙️ Speak</span><span>🖼️ Show an image</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


_STEP_TEXT = {
    "Intent: Technical": "Decided this needs the university knowledge base",
    "Intent: Conversational/Memory": "Answered directly from general knowledge and the conversation",
    "Intent: Guardrails Fired": "Answered with a built-in reply",
    "Context Retrieved": "Read the most relevant passages",
    "Cache: Hit ⚡": "Reused a cached answer",
}


def _thinking(slot, label: str) -> None:
    slot.markdown(
        f'<div class="thinking"><span class="thinking-dot"></span>'
        f'<span class="thinking-text">{html.escape(label)}</span></div>',
        unsafe_allow_html=True,
    )


def _friendly_steps(steps) -> list[str]:
    friendly = []
    for step in steps or []:
        if step in ("Retrieval: Skipped", "Start"):
            continue
        if step.startswith("Search Term: "):
            friendly.append(f'Searched the documents for "{step.removeprefix("Search Term: ")}"')
        else:
            friendly.append(_STEP_TEXT.get(step, step))
    return friendly


def _render_thoughts(thoughts: dict) -> None:
    seconds = max(1, round(thoughts.get("seconds", 0)))
    with st.expander(f"Thought for {seconds}s", icon=":material/neurology:"):
        for step in thoughts.get("steps", []):
            st.markdown(f'<div class="thought-step">{html.escape(step)}</div>', unsafe_allow_html=True)
        if thoughts.get("image_note"):
            st.markdown('<div class="thought-head">What I read in the image</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="thought-source">{html.escape(thoughts["image_note"])}</div>', unsafe_allow_html=True)
        sources = thoughts.get("sources") or []
        if sources:
            st.markdown(f'<div class="thought-head">Sources ({len(sources)})</div>', unsafe_allow_html=True)
            for source in sources:
                preview = source[:320].replace("\n", " ") + ("…" if len(source) > 320 else "")
                st.markdown(f'<div class="thought-source">{html.escape(preview)}</div>', unsafe_allow_html=True)


# Display history
for message in st.session_state.messages:
    avatar = AI_AVATAR if message["role"] == "assistant" else USER_AVATAR
    with st.chat_message(message["role"], avatar=avatar):
        if message.get("thoughts"):
            _render_thoughts(message["thoughts"])
        st.markdown(message["content"])

def _backend(path: str) -> str:
    return f"{os.getenv('BACKEND_URL', 'http://localhost:8000')}{path}"


def _auth_headers() -> dict:
    return {"Authorization": f"Bearer {os.getenv('RAG_API_KEY', '')}"}


def _transcribe(audio_file) -> str:
    audio_bytes = audio_file.getvalue()
    if not audio_bytes:
        raise ValueError("Empty voice recording. Hold the mic, speak, then send.")
    mime = getattr(audio_file, "type", None) or "audio/wav"
    name = getattr(audio_file, "name", None) or "voice.wav"
    if not str(name).lower().endswith(".wav"):
        name = "voice.wav"
    resp = requests.post(
        _backend("/transcribe"),
        files={"audio": (name, audio_bytes, mime)},
        headers=_auth_headers(),
        timeout=300,
    )
    if not resp.ok:
        detail = None
        try:
            detail = resp.json().get("detail")
        except Exception:
            detail = None
        raise RuntimeError(detail or f"Transcription failed ({resp.status_code})")
    text = resp.json().get("text", "").strip()
    if not text:
        raise ValueError("No speech detected. Please record again more clearly.")
    return text


def _read_image(image_file, question: str) -> str:
    resp = requests.post(
        _backend("/vision"),
        files={"image": (image_file.name, image_file.getvalue(), image_file.type or "image/png")},
        data={"question": question},
        headers=_auth_headers(),
        timeout=300,
    )
    resp.raise_for_status()
    return resp.json().get("description", "").strip()


# Chat Input: text, an attached image, or a voice recording.
chat_value = st.chat_input(
    "Ask about universities, programs, fees…",
    accept_file=True,
    file_type=["png", "jpg", "jpeg", "webp"],
    accept_audio=True,
    # 16 kHz mono WAV is what Whisper expects; matches Streamlit's speech default.
    audio_sample_rate=16000,
    submit_mode="disable",
)
prompt, attached_image, from_voice = None, None, False
if chat_value:
    prompt = (chat_value.text or "").strip()
    attached_image = chat_value.files[0] if chat_value.files else None
    if chat_value.audio is not None:
        listening_slot = st.empty()
        try:
            _thinking(listening_slot, "Listening to your voice")
            prompt = f"{prompt} {_transcribe(chat_value.audio)}".strip()
            from_voice = True
        except Exception as e:
            logfire.error(f"❌ Voice transcription failed: {e}")
            st.error(f"Could not understand the voice recording: {e}")
        finally:
            listening_slot.empty()
    if attached_image is not None and not prompt:
        prompt = "What does this image show?"
if not prompt and st.session_state.get("pending_prompt"):
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    welcome_slot.empty()
    # START TRACE: User Interaction
    with logfire.span("💬 User Chat Interaction", user_query=prompt, session_id=st.session_state.session_id):
        shown_prompt = f"🎙️ {prompt}" if from_voice else prompt
        if attached_image is not None:
            shown_prompt += f"\n\n🖼️ *Image attached: {attached_image.name}*"
        st.session_state.messages.append({"role": "user", "content": shown_prompt})
        _render_recent(recent_slot)
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(shown_prompt)
            if attached_image is not None:
                st.image(attached_image, width=260)

        # Assistant Response
        with st.chat_message("assistant", avatar=AI_AVATAR):
            thinking_slot = st.empty()
            started = time.time()
            image_note = ""
            try:
                query_text = prompt
                if attached_image is not None:
                    _thinking(thinking_slot, "Looking at your image")
                    with logfire.span("🖼️ Reading attached image"):
                        image_note = _read_image(attached_image, prompt)
                    query_text = f"{prompt}\n\nText and content read from the attached image:\n{image_note}"

                _thinking(thinking_slot, "Thinking")
                # DISTRIBUTED TRACE: Calling Backend
                with logfire.span("📡 Calling RAG Backend"):
                    base_url = os.getenv("BACKEND_URL", "http://localhost:8000")
                    url = f"{base_url}/query"
                    payload = {"q": query_text, "thread_id": st.session_state.session_id}
                    headers = {
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {os.getenv('RAG_API_KEY', '')}",
                    }
                    # A local CPU model can take several minutes per answer; allow up to 10 minutes.
                    response = requests.post(url, json=payload, headers=headers, timeout=600)
                    data = response.json()

                # Guardrail replies and the modern path both return "answer"; job_id is the legacy async path.
                if "answer" in data:
                    pass
                elif "job_id" in data:
                    job_id = data["job_id"]
                    poll_url = f"{base_url}/query/status/{job_id}"
                    result_data = None
                    max_attempts = 60
                    for attempt in range(max_attempts):
                        with logfire.span("🔄 Polling RAG job", job_id=job_id, attempt=attempt):
                            poll_resp = requests.get(poll_url, headers=headers, timeout=30)
                            poll_resp.raise_for_status()
                            poll_data = poll_resp.json()
                        job_status = poll_data.get("status", "UNKNOWN")
                        if job_status in ("SUCCESS", "FAILURE"):
                            result_data = poll_data.get("result") or poll_data.get("error")
                            break
                        time.sleep(2)
                    if result_data is None:
                        raise RuntimeError("Polling timed out waiting for the RAG job to complete.")
                    if not isinstance(result_data, dict):
                        raise RuntimeError(f"RAG job failed: {result_data}")
                    data = result_data
                else:
                    raise RuntimeError(f"Unexpected /query response: {data}")
            except requests.Timeout:
                logfire.error("❌ UI-Backend request timed out.")
                thinking_slot.empty()
                st.error("⏱️ The agent did not answer within 10 minutes. Please ask again.")
                st.stop()
            except Exception as e:
                logfire.error(f"❌ UI-Backend Connection Failed: {e}")
                thinking_slot.empty()
                st.error(f"❌ Backend offline or the request failed: {e}")
                st.stop()

            steps = _friendly_steps(data.get("thought_process"))
            if image_note:
                steps.insert(0, "Read the attached image")
            thoughts = {
                "seconds": time.time() - started,
                "steps": steps,
                "sources": data.get("sources", []),
                "image_note": image_note,
            }
            with thinking_slot.container():
                _render_thoughts(thoughts)

            # Final Answer Streaming, word by word
            answer_placeholder = st.empty()
            full_answer = data.get("answer", "No response.")

            curr_text = ""
            for token in re.findall(r"\S+\s*", full_answer):
                curr_text += token
                answer_placeholder.markdown(curr_text + "▌")
                time.sleep(0.02)

            answer_placeholder.markdown(full_answer)
            if speak_replies:
                try:
                    with st.spinner("🔊 Preparing the spoken answer..."):
                        speech = requests.post(
                            _backend("/speak"), json={"text": full_answer}, headers=_auth_headers(), timeout=180
                        )
                        speech.raise_for_status()
                    st.audio(speech.content, format="audio/wav", autoplay=True)
                except Exception as e:
                    logfire.error(f"❌ Spoken reply failed: {e}")
                    st.caption(f"Spoken reply unavailable: {e}")
            st.session_state.messages.append({"role": "assistant", "content": full_answer, "thoughts": thoughts})
            logfire.info("✅ Chat cycle completed successfully.")
