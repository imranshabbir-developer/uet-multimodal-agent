import os
import time
import uuid

import logfire
import requests
import streamlit as st
from dotenv import load_dotenv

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
st.set_page_config(
    page_title="UET Agentic Assistant",
    page_icon="🤖",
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

    .side-brand, .hero-card {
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

    .side-title, .hero-card h1 {
        margin: 0;
        color: var(--ink);
        letter-spacing: -0.03em;
    }

    .side-title {
        font-size: 1.25rem;
        font-weight: 700;
    }

    .side-sub, .hero-kicker, .hero-card p {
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

    .hero-card {
        margin: 0.4rem 0 1.2rem;
        padding: 1.5rem 1.6rem 1.35rem;
        border-radius: 24px;
        background: rgba(255, 255, 255, 0.82);
        border: 1px solid rgba(255, 255, 255, 0.9);
        box-shadow: 0 18px 50px rgba(37, 99, 235, 0.1);
        overflow: hidden;
    }

    .hero-card::after {
        content: "";
        position: absolute;
        left: 0;
        right: 0;
        top: 0;
        height: 4px;
        background: var(--gradient);
    }

    .hero-kicker {
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        background: var(--gradient);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }

    .hero-card h1 {
        font-size: clamp(1.45rem, 4.2vw, 2.15rem);
        font-weight: 700;
        line-height: 1.15;
        margin: 0.35rem 0 0.35rem;
    }

    .hero-credit {
        margin: 0 0 0.7rem;
        font-size: 0.95rem;
        line-height: 1.45;
        font-weight: 500;
        color: var(--muted);
    }

    .hero-card p {
        margin: 0;
        font-size: 1.02rem;
    }

    .hero-card p.hero-credit {
        font-size: 0.95rem;
        color: #0f2744;
        font-weight: 600;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }

        .hero-card {
            margin: 0.2rem 0 0.9rem;
            padding: 1.15rem 1rem 1rem;
            border-radius: 18px;
        }

        .hero-kicker {
            font-size: 0.68rem;
            letter-spacing: 0.08em;
        }

        .hero-card p {
            font-size: 0.95rem;
        }

        .hero-card p.hero-credit {
            font-size: 0.88rem;
            color: #0f2744;
        }

        .prompt-chip {
            font-size: 0.78rem;
        }

        [data-testid="stChatMessage"] {
            border-radius: 14px;
        }
    }

    .prompt-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-top: 1rem;
    }

    .prompt-chip {
        padding: 0.4rem 0.75rem;
        border-radius: 999px;
        background: linear-gradient(135deg, rgba(37, 99, 235, 0.08), rgba(6, 182, 212, 0.12));
        color: #1d4ed8;
        font-size: 0.84rem;
        font-weight: 600;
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
with st.sidebar:
    st.markdown(
        """
        <div class="side-brand">
            <div class="mark">AI</div>
            <div>
                <div class="side-title">Agent OS</div>
                <div class="side-sub">Classroom document agent</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.success(f"Logfire: {LOGFIRE_STATUS}")
    st.info(f"Memory ID: {st.session_state.session_id[:8]}")
    speak_replies = st.toggle("🔊 Read answers aloud", value=False)

    if st.button("🗑️ Clear History & Memory", width="stretch", type="primary"):
        logfire.warn(f"🗑️ Memory Wipe Triggered for session: {st.session_state.session_id}")
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

# --- MAIN CHAT ---
st.markdown(
    """
    <div class="hero-card">
        <div class="hero-kicker">Live classroom demo</div>
        <h1>UET Agentic Assistant</h1>
        <p class="hero-credit">Designed &amp; Developed By:<br>(MUHAMMAD IMRAN SHABBIR)<br>2025-MSDS-102</p>
        <p>Type a question, record your voice, or attach an image. The agent decides whether to search the notes, then answers from what it finds.</p>
        <div class="prompt-row">
            <span class="prompt-chip">Data Science courses</span>
            <span class="prompt-chip">MS fees</span>
            <span class="prompt-chip">Redis work queue</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# Display history
for message in st.session_state.messages:
    avatar = AI_AVATAR if message["role"] == "assistant" else USER_AVATAR
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

def _backend(path: str) -> str:
    return f"{os.getenv('BACKEND_URL', 'http://localhost:8000')}{path}"


def _auth_headers() -> dict:
    return {"Authorization": f"Bearer {os.getenv('RAG_API_KEY', '')}"}


def _transcribe(audio_file) -> str:
    resp = requests.post(
        _backend("/transcribe"),
        files={"audio": ("voice.wav", audio_file.getvalue(), "audio/wav")},
        headers=_auth_headers(),
        timeout=300,
    )
    resp.raise_for_status()
    return resp.json().get("text", "").strip()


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
    "Ask about your documentation...",
    accept_file=True,
    file_type=["png", "jpg", "jpeg", "webp"],
    accept_audio=True,
)
prompt, attached_image, from_voice = None, None, False
if chat_value:
    prompt = (chat_value.text or "").strip()
    attached_image = chat_value.files[0] if chat_value.files else None
    if chat_value.audio is not None:
        try:
            with st.spinner("🎙️ Turning your voice into text..."):
                prompt = f"{prompt} {_transcribe(chat_value.audio)}".strip()
            from_voice = True
        except Exception as e:
            logfire.error(f"❌ Voice transcription failed: {e}")
            st.error(f"Could not understand the voice recording: {e}")
    if attached_image is not None and not prompt:
        prompt = "What does this image show?"

if prompt:
    # START TRACE: User Interaction
    with logfire.span("💬 User Chat Interaction", user_query=prompt, session_id=st.session_state.session_id):
        shown_prompt = f"🎙️ {prompt}" if from_voice else prompt
        if attached_image is not None:
            shown_prompt += f"\n\n🖼️ *Image attached: {attached_image.name}*"
        st.session_state.messages.append({"role": "user", "content": shown_prompt})
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(shown_prompt)
            if attached_image is not None:
                st.image(attached_image, width=260)

        # Assistant Response
        with st.chat_message("assistant", avatar=AI_AVATAR):
            with st.status("🔍 Agent is thinking...", expanded=True) as status:
                try:
                    query_text = prompt
                    if attached_image is not None:
                        status.write("🖼️ Reading the attached image...")
                        with logfire.span("🖼️ Reading attached image"):
                            image_note = _read_image(attached_image, prompt)
                        with st.expander("🖼️ What the agent read in the image"):
                            st.write(image_note)
                        query_text = f"{prompt}\n\nText and content read from the attached image:\n{image_note}"

                    # DISTRIBUTED TRACE: Calling Backend
                    with logfire.span("📡 Calling RAG Backend"):
                        base_url = os.getenv("BACKEND_URL", "http://localhost:8000")
                        url = f"{base_url}/query"
                        payload = {"q": query_text, "thread_id": st.session_state.session_id}
                        headers = {
                            "Content-Type": "application/json",
                            "Authorization": f"Bearer {os.getenv('RAG_API_KEY', '')}",
                        }
                        # First guardrails invocation can be slow as NeMo downloads
                        # configs/models; allow up to 3 minutes.
                        response = requests.post(url, json=payload, headers=headers, timeout=180)
                        data = response.json()

                    # Guardrails can block synchronously.
                    if data.get("status") == "Blocked by guardrails.":
                        status.update(label="🛡️ Blocked by guardrails", state="complete", expanded=False)
                        full_answer = data.get("answer", "Blocked by guardrails.")
                    # Modern synchronous response: answer + thought_process + sources.
                    elif "answer" in data:
                        status.update(label="✅ Answer Synthesized", state="complete", expanded=False)
                        full_answer = data.get("answer", "No response.")
                    # Legacy async polling path (kept for compatibility).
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
                            status.write(f"⏳ Job status: {job_status} (attempt {attempt + 1}/{max_attempts})")
                            if job_status in ("SUCCESS", "FAILURE"):
                                result_data = poll_data.get("result") or poll_data.get("error")
                                break
                            time.sleep(2)
                        if result_data is None:
                            raise RuntimeError("Polling timed out waiting for the RAG job to complete.")
                        if isinstance(result_data, dict):
                            data = result_data
                            status.update(label="✅ Answer Synthesized", state="complete", expanded=False)
                            full_answer = data.get("answer", "No response.")
                        else:
                            raise RuntimeError(f"RAG job failed: {result_data}")
                    else:
                        raise RuntimeError(f"Unexpected /query response: {data}")

                    # Show Reasoning Steps from Backend
                    steps = data.get("thought_process", [])
                    for step in steps:
                        st.write(f"⚙️ {step}")

                    # --- SHOW SOURCES (NESTED EXPANDABLES) ---
                    sources = data.get("sources", [])
                    if sources:
                        with st.expander("📄 View Retrieved Context (Sources)"):
                            for i, source in enumerate(sources):
                                preview = source[:100].replace("\n", " ") + "..."
                                with st.expander(f"Chunk {i + 1}: {preview}"):
                                    st.info(source)
                except Exception as e:
                    logfire.error(f"❌ UI-Backend Connection Failed: {e}")
                    status.update(label="❌ Connection Failed", state="error")
                    st.error(f"Backend Offline or job failed: {e}")
                    st.stop()

            # Final Answer Streaming
            answer_placeholder = st.empty()
            full_answer = data.get("answer", "No response.")

            curr_text = ""
            for char in full_answer:
                curr_text += char
                answer_placeholder.markdown(curr_text + "▌")
                time.sleep(0.005)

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
            st.session_state.messages.append({"role": "assistant", "content": full_answer})
            logfire.info("✅ Chat cycle completed successfully.")
