"""
Central configuration.

Everything that changes between environments or providers lives here and is read
from environment variables — nothing is hardcoded in the call sites. Switching the
whole service from Ollama to OpenAI to Azure is a change to MODEL_PROVIDER only.
"""
import os


class Settings:
    # ---- which provider serves LLM calls -------------------------------------
    # one of: "ollama" (default, free, local), "openai", "azure"
    MODEL_PROVIDER: str = os.getenv("MODEL_PROVIDER", "ollama")

    # ---- the confidence gate -------------------------------------------------
    # any field below this routes the whole document to human review
    CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.75"))

    # ---- Ollama (local) ------------------------------------------------------
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2-vision")

    # ---- OpenAI --------------------------------------------------------------
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # ---- Azure (OpenAI / Foundry) --------------------------------------------
    # endpoint like https://<resource>.openai.azure.com  (or your Foundry endpoint)
    AZURE_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_API_KEY: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-06-01")
    # NOTE: for Azure you call the *deployment name*, not the raw model name
    AZURE_DEPLOYMENT: str = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")


settings = Settings()
