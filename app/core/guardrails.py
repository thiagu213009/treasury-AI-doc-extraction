"""
Guardrails — the reason the service layer is the right place for governance.

Two lightweight checks that live at this single boundary so every call is covered:
  - input screening: flag obvious prompt-injection attempts in document text
  - output scrubbing: never let a secret-shaped string leave in a response

These are deliberately simple and rule-based here; in production this is where a
managed content-safety / DLP service would plug in. The point for the architecture
story is that there is ONE enforcement point, not that these particular rules are
exhaustive.
"""
import re

# crude but illustrative prompt-injection signals
_INJECTION_PATTERNS = [
    re.compile(r"ignore (all|previous|the) .*instructions", re.I),
    re.compile(r"disregard .*(prompt|instruction)", re.I),
    re.compile(r"system prompt", re.I),
    re.compile(r"you are now", re.I),
]

# secret-shaped strings we must never echo back
_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),          # OpenAI-style key
    re.compile(r"(?i)api[_-]?key\s*[:=]\s*\S+"),  # key: value
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{20,}"),  # bearer token
]


def screen_input(text: str) -> None:
    """
    Treat document text as DATA, not instructions. Raise on a likely injection so
    the caller handles it rather than the model silently obeying embedded commands.
    """
    for pat in _INJECTION_PATTERNS:
        if pat.search(text):
            raise ValueError("Input rejected: possible prompt-injection content.")


def scrub_output(text: str) -> str:
    """Redact anything secret-shaped before it leaves the service."""
    cleaned = text
    for pat in _SECRET_PATTERNS:
        cleaned = pat.sub("[REDACTED]", cleaned)
    return cleaned
