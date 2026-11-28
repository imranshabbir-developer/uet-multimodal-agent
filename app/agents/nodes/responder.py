import logfire
from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

from app.agents.state import AgentState
from app.config import settings
from app.gateway import active_chat_model, extract_cache_status, portkey_client
from app.gateway.client import ollama_extra_body


def generate_node(state: AgentState):
    """
    Synthesizes a response using both Documentation Context AND Conversation History.
    Uses the native Portkey client (not LangChain) so we can read the
    x-portkey-cache-status response header and surface Cache: Hit in the UI.
    """
    query = state["current_query"]

    history_str = ""
    for msg in state["messages"][:-1]:
        role = "User" if msg["role"] == "user" else "Assistant"
        history_str += f"{role}: {msg['content']}\n"

    user_msg = state["messages"][-1]["content"] if state["messages"] else ""

    if query == "CONVERSATIONAL":
        logfire.info("Generating conversational response using memory.")
        prompt = f"""
        You are the UET Agentic Assistant, a friendly and knowledgeable assistant for students.
        You can answer general questions on any topic, such as science, coding, math, writing, history, or everyday advice.
        Answer the user's latest message clearly and accurately, using the CONVERSATION HISTORY when it is relevant.
        Use short paragraphs, lists, or code blocks when they help.
        Do not state specific university fees, dates, merit figures, or admission requirements from memory; suggest the user ask about them directly so you can check the documents.

        CONVERSATION HISTORY:
        {history_str}

        LATEST MESSAGE:
        "{user_msg}"
        """
    else:
        logfire.info("Generating technical RAG response.")
        # Local Ollama on CPU: smaller prompt = much faster prefill. Cloud keeps the wider budget.
        max_context_chars = 8000 if not settings.uses_portkey else 25000
        full_context = ""

        for doc in state["documents"]:
            if len(full_context) + len(doc) < max_context_chars:
                full_context += doc + "\n\n"
            else:
                logfire.warning("Context truncated to fit Groq TPM limits.")
                break

        prompt = f"""
        You are the UET Agentic Assistant, an academic advisor for students comparing universities and programs.
        Answer the question using the TECHNICAL CONTEXT provided.
        When the user compares universities, answer for each university separately and say when the context has no data for one of them.
        Use only facts written in the context. Do not add departments, campuses, fees, or requirements that the context does not state.
        Read the sentence about the exact program the user names; do not apply a statement about other programs to it.
        If the context does not contain the answer and the question asks for university-specific facts, say that the documents do not cover it.
        If the question is general knowledge that the context does not cover, answer it from your own knowledge.
        The user question may include text read from an attached image. Treat that text as part of the question and you may describe it.

        TECHNICAL CONTEXT:
        {full_context}

        CONVERSATION HISTORY:
        {history_str}

        USER QUESTION:
        "{user_msg}"
        """

    with logfire.span("✍️ LLM Synthesis"):
        try:
            response = _generate_response(prompt)
            content = response.choices[0].message.content
            cache_status = extract_cache_status(response)
            is_cache_hit = cache_status == "HIT"

            if is_cache_hit:
                logfire.info("⚡ Gateway Cache Hit — response served from Portkey cache.")
                plan_update = state["plan"] + ["Cache: Hit ⚡"]
                status = "Cache hit — instant response."
            else:
                logfire.info("✅ Response synthesised via LLM.")
                plan_update = state["plan"]
                status = "Response generated."

            return {
                "final_answer": content,
                "status": status,
                "plan": plan_update,
                "messages": [{"role": "assistant", "content": content}],
            }

        except Exception as e:
            logfire.error(f"LLM Generation failed after retries: {e}")
            raise e


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=5),
    reraise=True,
    before_sleep=before_sleep_log(logfire, "warning"),
)
def _generate_response(prompt: str):
    """Call the LLM gateway with retry logic for transient failures."""
    kwargs = {
        "model": active_chat_model(),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
    }
    if not settings.uses_portkey:
        # Cap output length and keep the chat model resident between requests.
        kwargs["max_tokens"] = 384
        kwargs["extra_body"] = ollama_extra_body()
    return portkey_client.chat.completions.create(**kwargs)
