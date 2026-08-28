"""
Deterministic extraction for STRUCTURED documents.

Fixed-layout documents don't need an LLM: once we have the text, labelled fields
sit in predictable places and regex pulls them out — cheap, fast, and 100%
deterministic. This is the "why not LLM for everything" answer in code: reserve
the model for the hard cases.

Confidence here is 1.0 on a match (the value is literally present) and 0.0 on a
miss — no probabilistic guessing.
"""
import re

from app.models.schemas import FieldResult


def extract_fields(text: str, fields: list[str]) -> dict[str, FieldResult]:
    """
    For each requested field, look for 'Label: value' style patterns in the text.
    Label matching is tolerant of spaces/underscores and case.
    """
    results: dict[str, FieldResult] = {}
    for field in fields:
        label = field.replace("_", r"[\s_]+")
        pattern = re.compile(rf"{label}\s*[:\-]\s*(.+)", re.I)
        match = pattern.search(text)
        if match:
            value = match.group(1).splitlines()[0].strip()
            results[field] = FieldResult(value=value, confidence=1.0)
        else:
            results[field] = FieldResult(value=None, confidence=0.0)
    return results
