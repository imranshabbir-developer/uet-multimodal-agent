from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI, OpenAI

from app.config import settings

# Portkey routing strategy:
#   - Primary/fallback logic lives in a Portkey saved config (required when
#     block_inline_config is enabled on the workspace).
#   - We reference that config via the x-portkey-config-id header.
#   - The inline config dict approach is disabled for this account, so all
#     retry/fallback/cache behavior must be configured inside the Portkey UI.


def _make_headers(feature: str = "rag") -> dict:
    """Build Portkey headers that reference the primary saved config by ID."""
    from portkey_ai import createHeaders

    if not settings.PORTKEY_PRIMARY_CONFIG_ID:
        raise ValueError(
            "PORTKEY_PRIMARY_CONFIG_ID is not set in .env. "
            "Get the real pc-... ID from the Portkey dashboard or "
            "run: PYTHONPATH=. python scripts/list_portkey_configs.py"
        )
    return createHeaders(
        api_key=settings.PORTKEY_API_KEY,
        config_id=settings.PORTKEY_PRIMARY_CONFIG_ID,
        metadata={
            "feature": feature,
            "_user": "rag-system",
            "environment": "production",
        },
    )


def ollama_extra_body(*, keep_alive: int | str = -1) -> dict:
    """Ollama runtime hints that keep the local model warm and CPU-efficient."""
    return {
        "keep_alive": keep_alive,
        "options": {
            # Smaller context = faster prompt processing on CPU laptops.
            "num_ctx": 2048,
            "num_thread": 4,
        },
    }


def _build_chat_client() -> OpenAI:
    """Portkey when configured, otherwise the local Ollama OpenAI-compatible API."""
    if settings.uses_portkey:
        from portkey_ai import PORTKEY_GATEWAY_URL

        return OpenAI(
            api_key=settings.PORTKEY_API_KEY,
            base_url=PORTKEY_GATEWAY_URL,
            default_headers=_make_headers(),
        )
    return OpenAI(api_key="ollama", base_url=settings.OLLAMA_BASE_URL)


def active_chat_model() -> str:
    """Model name for the responder and the gateway health check."""
    if settings.uses_portkey:
        return f"@{settings.PORTKEY_PRIMARY_SLUG}/gpt-5-mini"
    return settings.OLLAMA_MODEL


# OpenAI-compatible client. The name stays `portkey_client` so existing imports
# and health-check patches keep working when the process is on Ollama.
portkey_client = _build_chat_client()


def get_langchain_llm(feature: str = "rag") -> ChatOpenAI:
    """
    Returns a Portkey-backed ChatOpenAI - a drop-in for LangChain nodes.

    Why ChatOpenAI:
      Portkey is a proxy. It exposes an OpenAI-compatible endpoint at PORTKEY_GATEWAY_URL.
      ChatOpenAI supports base_url (points at Portkey) and default_headers (passes Portkey
      auth + saved-config reference). The @slug/model-name format is Portkey-specific - the
      upstream provider's own client does not understand it. Portkey is just in the middle.
    """
    if not settings.uses_portkey:
        # Planner only needs a short label/query; cap tokens to finish faster on CPU.
        max_tokens = 64 if feature == "planner" else 384
        return ChatOpenAI(
            api_key="ollama",
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            temperature=0,
            max_tokens=max_tokens,
            extra_body=ollama_extra_body(),
        )
    from portkey_ai import PORTKEY_GATEWAY_URL

    return ChatOpenAI(
        api_key=settings.PORTKEY_API_KEY,
        base_url=PORTKEY_GATEWAY_URL,
        model=f"@{settings.PORTKEY_PRIMARY_SLUG}/gpt-5-mini",
        default_headers=_make_headers(feature),
    )


def get_async_openai_client(feature: str = "rag") -> AsyncOpenAI:
    """
    Returns an async OpenAI client that routes through the Portkey gateway.
    Use this for non-LangChain async LLM calls (e.g. async FastAPI endpoints).
    """
    if not settings.uses_portkey:
        return AsyncOpenAI(api_key="ollama", base_url=settings.OLLAMA_BASE_URL)
    from portkey_ai import PORTKEY_GATEWAY_URL

    return AsyncOpenAI(
        api_key=settings.PORTKEY_API_KEY,
        base_url=PORTKEY_GATEWAY_URL,
        default_headers=_make_headers(feature),
    )


def extract_cache_status(response) -> str:
    """
    Pull x-portkey-cache-status from the response.

    The OpenAI SDK does not expose raw headers on parsed responses, so cache
    hit/miss tracking is best-effort. We inspect common attribute paths and
    fall back to 'MISS'.
    """
    for attr in ("_raw_response", "_response", "_http_response", "headers"):
        raw = getattr(response, attr, None)
        if raw is not None:
            headers = getattr(raw, "headers", None)
            if headers is not None:
                status = headers.get("x-portkey-cache-status", "")
                if status:
                    return status.upper()
    return "MISS"
