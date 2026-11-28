import base64
import io

import logfire
from PIL import Image

from app.config import settings
from app.gateway import active_chat_model, portkey_client

_MAX_SIDE = 1024

_PROMPT = """Transcribe all text in this image, line by line, exactly as written.
After the text, add one line that starts with "Image:" and describes what the image shows.
If there is no text, write only the "Image:" line.{hint}"""


def _to_jpeg_data_url(image_bytes: bytes) -> str:
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image.thumbnail((_MAX_SIDE, _MAX_SIDE))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def _hint(question: str) -> str:
    # The question is context only; answering it here makes small vision models skip the transcription.
    return f'\nThe user will later ask: "{question}". Do not answer it.' if question else ""


def describe_image(image_bytes: bytes, question: str = "") -> str:
    """Return the text and a short description of an image, using a vision-capable model."""
    model = active_chat_model() if settings.uses_portkey else settings.OLLAMA_VISION_MODEL
    with logfire.span("🖼️ Vision: describe image", model=model):
        kwargs = {
            "model": model,
            "temperature": 0.1,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": _PROMPT.format(hint=_hint(question))},
                        {"type": "image_url", "image_url": {"url": _to_jpeg_data_url(image_bytes)}},
                    ],
                }
            ],
        }
        if not settings.uses_portkey:
            from app.gateway.client import ollama_extra_body

            kwargs["max_tokens"] = 384
            # Keep vision warm briefly after use; chat model stays preferred for Q&A.
            kwargs["extra_body"] = ollama_extra_body(keep_alive="10m")
        response = portkey_client.chat.completions.create(**kwargs)
        return (response.choices[0].message.content or "").strip()
