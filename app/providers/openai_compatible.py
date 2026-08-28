"""
OpenAI + Ollama providers.

Both speak the OpenAI chat-completions API shape, so they share one implementation
and differ only in client construction (base_url / api_key / model). Ollama exposes
an OpenAI-compatible endpoint at /v1, which is why the same code serves a free local
model and the paid cloud one.
"""
from openai import OpenAI

from app.core.config import settings
from app.providers.base import LLMProvider


class _OpenAICompatibleBase(LLMProvider):
    """Shared call logic for any OpenAI-API-shaped backend."""

    def __init__(self, client: OpenAI, model: str, name: str):
        self._client = client
        self._model = model
        self.name = name

    def extract(self, *, system_prompt: str, user_prompt: str,
                image_b64: str | None = None, text: str | None = None) -> str:
        # Build the user turn: an image (vision) or plain text.
        if image_b64 is not None:
            user_content = [
                {"type": "text", "text": user_prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                },
            ]
        else:
            user_content = f"{user_prompt}\n\nDOCUMENT:\n{text}"

        resp = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            temperature=0,  # deterministic extraction
        )
        return resp.choices[0].message.content or ""


class OllamaProvider(_OpenAICompatibleBase):
    """Local, free, no key. Default provider — proves data never leaves the machine."""

    def __init__(self):
        client = OpenAI(base_url=settings.OLLAMA_BASE_URL, api_key="ollama")  # key ignored locally
        super().__init__(client, settings.OLLAMA_MODEL, name="ollama")


class OpenAIProvider(_OpenAICompatibleBase):
    """OpenAI cloud."""

    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        super().__init__(client, settings.OPENAI_MODEL, name="openai")
