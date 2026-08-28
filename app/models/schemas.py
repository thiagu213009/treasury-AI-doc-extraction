"""
Request/response contract for the extraction service.

This is the STABLE CONTRACT the caller (e.g. Blue Prism) depends on.
Whatever model or provider runs behind the service, this shape never changes:
    document in (multiple input types) + fields  ->  field values + confidence out
"""
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class InputType(str, Enum):
    """How the caller is handing us the document."""
    FILE_PATH = "file_path"   # a path on disk / share
    BASE64 = "base64"         # base64-encoded file bytes (Blue Prism's usual transport)
    PLAIN_TEXT = "plain_text"  # already-extracted text


class DocType(str, Enum):
    """
    Routing hint. STRUCTURED -> deterministic text+regex (cheap, no LLM).
    UNSTRUCTURED -> LLM (handwritten / scanned / variable layout).
    AUTO -> the service decides.
    """
    STRUCTURED = "structured"
    UNSTRUCTURED = "unstructured"
    AUTO = "auto"


class ExtractionRequest(BaseModel):
    """What the caller POSTs to /extract."""
    input_type: InputType
    content: str = Field(
        ...,
        description="The document itself: a file path, a base64 string, or plain text, "
                    "depending on input_type.",
    )
    fields: list[str] = Field(
        ...,
        description="The field names to pull out, e.g. ['beneficiary_name', 'amount', 'value_date'].",
        min_length=1,
    )
    doc_type: DocType = DocType.AUTO
    system_prompt: Optional[str] = None   # override the default extraction instruction
    user_prompt: Optional[str] = None     # override the default per-call ask


class FieldResult(BaseModel):
    """One extracted field, with the model's confidence in it."""
    value: Optional[str] = None
    confidence: float = Field(0.0, ge=0.0, le=1.0)


class ExtractionResponse(BaseModel):
    """What the caller gets back."""
    fields: dict[str, FieldResult]
    review_required: bool = Field(
        ...,
        description="True when any field fell below the confidence threshold. "
                    "The caller routes these to a human instead of straight-through.",
    )
    provider: str = Field(..., description="Which provider served this call (audit/debug).")
    method: str = Field(..., description="'regex' or 'llm' — which extraction path ran.")
