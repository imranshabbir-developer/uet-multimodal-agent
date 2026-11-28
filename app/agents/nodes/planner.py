import re

import logfire

from app.agents.state import AgentState
from app.gateway import get_langchain_llm

# Portkey-backed LLM: fallback + cache + retry — same .invoke() interface as ChatOpenAI
llm = get_langchain_llm(feature="planner")

# University-specific terms only, so general questions ("explain machine learning")
# are answered directly. Words must match whole; prefixes must start a word.
_HINT_WORDS = (
    "uet",
    "itu",
    "fast",
    "nuces",
    "lums",
    "comsats",
    "bs",
    "ms",
    "msc",
    "m.sc",
    "mphil",
    "m.phil",
    "phd",
    "fee",
    "fees",
    "ecat",
    "hec",
    "nceac",
    "pseb",
)
_HINT_PREFIXES = (
    "universit",
    "admission",
    "eligib",
    "merit",
    "entry test",
    "tuition",
    "scholarship",
    "financial aid",
    "hostel",
    "campus",
    "accredit",
    "it industry",
)
_HINT_PATTERN = re.compile(
    r"\b(?:"
    + "|".join(re.escape(w) for w in _HINT_WORDS)
    + r")(?!\w)|\b(?:"
    + "|".join(re.escape(p) for p in _HINT_PREFIXES)
    + ")"
)


def _looks_technical(text: str) -> bool:
    return bool(_HINT_PATTERN.search(text.lower()))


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

    # Local CPU speedup: university questions already match the heuristic that
    # overrides a CONVERSATIONAL LLM verdict. Skip the planner LLM call and use
    # the user text as the search query — same retrieve → respond path.
    if _looks_technical(user_message):
        with logfire.span("🧠 Planner Decision"):
            logfire.info(f"Intent identified: {user_message}")
        return {
            "current_query": user_message,
            "status": f"Technical research needed. Searching for: {user_message}",
            "plan": ["Intent: Technical", f"Search Term: {user_message}"],
        }

    prompt = f"""
    You are an intelligent Assistant Planner.
    Analyze the conversation history and the latest user message.

    CONVERSATION HISTORY:
    {history}

    LATEST MESSAGE:
    "{user_message}"

    Task:
    1. If the latest message asks about universities (UET Lahore, ITU, FAST-NUCES, LUMS, COMSATS), comparing them, their programs, courses, fees, admissions, entry tests, scholarships, campuses, HEC rules, accreditation, or Pakistan's IT industry, output a short search query. Do this even when the conversation history already contains a greeting.
    2. Otherwise respond with the single word CONVERSATIONAL. This covers greetings, thank-yous, questions about the conversation itself, and general questions on any other topic, such as science, coding, math, writing, history, or everyday advice.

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
