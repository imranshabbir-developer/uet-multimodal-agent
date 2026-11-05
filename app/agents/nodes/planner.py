import logfire

from app.agents.state import AgentState
from app.gateway import get_langchain_llm

# Portkey-backed LLM: fallback + cache + retry — same .invoke() interface as ChatOpenAI
llm = get_langchain_llm(feature="planner")

_TECHNICAL_HINTS = (
    "kubernetes",
    "redis",
    "pod",
    "intel",
    "sriov",
    "sr-iov",
    "autoscal",
    "queue",
    "worker",
    "cpu",
    "network",
    "uet",
    "data science",
    "course",
    "fee",
    "tuition",
    "m.sc",
    "msc",
    "m.phil",
    "admission",
    "campus",
    "semester",
    "thesis",
    "machine learning",
)


def _looks_technical(text: str) -> bool:
    lowered = text.lower()
    return any(hint in lowered for hint in _TECHNICAL_HINTS)


def planner_node(state: AgentState):
    """
    The Planner determines if a search is needed based on the ENTIRE conversation.
    """
    # Get the conversation history (excluding the latest message)
    history = ""
    for msg in state["messages"][:-1]:
        role = "User" if msg["role"] == "user" else "Assistant"
        history += f"{role}: {msg['content']}\n"

    user_message = state["messages"][-1]["content"] if state["messages"] else ""

    prompt = f"""
    You are an intelligent Assistant Planner.
    Analyze the conversation history and the latest user message.

    CONVERSATION HISTORY:
    {history}

    LATEST MESSAGE:
    "{user_message}"

    Task:
    1. Respond with the single word CONVERSATIONAL only when the latest message is a greeting, a thank-you, or a question about the conversation itself, such as "what is my name" or "what did you just say".
    2. If the latest message asks about Kubernetes, Redis, Pods, Jobs, Intel, SR-IOV, networking, UET, MS or M.Sc. programs, courses, fees, or admissions, output a short search query. Do this even when the conversation history already contains a greeting.

    Output ONLY the word CONVERSATIONAL or the search query. No explanation.
    """

    with logfire.span("🧠 Planner Decision"):
        raw = llm.invoke(prompt).content.strip().strip("\"'`")
        decision = raw.splitlines()[0].strip() if raw else ""
        if decision.upper().startswith("CONVERSATIONAL"):
            decision = "CONVERSATIONAL"
        if decision == "CONVERSATIONAL" and _looks_technical(user_message):
            decision = user_message
        logfire.info(f"Intent identified: {decision}")

    if decision == "CONVERSATIONAL":
        return {
            "current_query": "CONVERSATIONAL",
            "status": "Handling conversationally (using memory)...",
            "plan": ["Intent: Conversational/Memory", "Retrieval: Skipped"],
        }

    return {
        "current_query": decision,
        "status": f"Technical research needed. Searching for: {decision}",
        "plan": ["Intent: Technical", f"Search Term: {decision}"],
    }
