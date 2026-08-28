"""
Azure provider (Azure OpenAI / Microsoft Foundry).

Same SDK, same call shape as OpenAI — the differences are all in the client:
  - a dedicated AzureOpenAI client
  - azure_endpoint + api_version
  - you call the DEPLOYMENT NAME, not the raw model name

Because Foundry now hosts non-OpenAI frontier models (e.g. Claude) alongside GPT
under one Azure control plane, pointing this provider at a different deployment is
how you change model *family* without leaving Azure. See README.
"""
from openai import AzureOpenAI

from app.core.config import settings
from app.providers.base import LLMProvider


class AzureProvider(LLMProvider):
    name = "azure"

    def __init__(self):
        if not (settings.AZURE_ENDPOINT and settings.AZURE_API_KEY):
            raise RuntimeError("AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_API_KEY not set.")
        self._client = AzureOpenAI(
            azure_endpoint=settings.AZURE_ENDPOINT,
            api_key=settings.AZURE_API_KEY,
            api_version=settings.AZURE_API_VERSION,
        )
        self._deployment = settings.AZURE_DEPLOYMENT  # note: deployment, not model

    def extract(self, *, system_prompt: str, user_prompt: str,
                image_b64: str | None = None, text: str | None = None) -> str:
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
            model=self._deployment,  # Azure keys on deployment name here
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            temperature=0,
        )
        return resp.choices[0].message.content or ""
