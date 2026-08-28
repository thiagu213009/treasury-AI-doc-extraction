"""
The provider interface — the abstraction boundary.

Every provider (Ollama, OpenAI, Azure) implements this same tiny interface.
The rest of the application only ever talks to `LLMProvider.extract(...)`; it has
no idea which vendor is behind it. That is what makes a provider swap a
one-line config change instead of a code rewrite.
"""
from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Common interface all model providers implement."""

    name: str = "base"

    @abstractmethod
    def extract(self, *, system_prompt: str, user_prompt: str,
                image_b64: str | None = None, text: str | None = None) -> str:
        """
        Send the extraction request to the model and return the RAW string
        response (expected to be JSON — parsing/validation happens upstream).

        Exactly one of image_b64 or text is supplied:
          - image_b64: a base64 image/page for a vision model to read
          - text: already-extracted document text
        """
        raise NotImplementedError
