"""
FastAPI service — the stable contract the caller (Blue Prism) talks to.

The RPA side only ever knows: POST a document + fields to /extract, get JSON back.
Which provider/model runs behind this endpoint is invisible to the caller.
Interactive docs at /docs act as the demo UI (stand-in for the Blue Prism caller).
"""
from fastapi import FastAPI, HTTPException

from app.core.config import settings
from app.core.extraction_service import run_extraction
from app.core.guardrails import scrub_output
from app.models.schemas import ExtractionRequest, ExtractionResponse

app = FastAPI(
    title="Treasury Document Extraction Service",
    description="Structured docs -> regex; unstructured/handwritten/scanned -> LLM. "
                "Provider-agnostic behind a stable contract (Ollama / OpenAI / Azure).",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict:
    """Liveness plus which provider is currently wired in."""
    return {"status": "ok", "provider": settings.MODEL_PROVIDER}


@app.post("/extract", response_model=ExtractionResponse)
def extract(req: ExtractionRequest) -> ExtractionResponse:
    try:
        result = run_extraction(req)
    except ValueError as e:
        # bad JSON from model, injection rejected, unreadable input, etc.
        raise HTTPException(status_code=422, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:  # noqa: BLE001 - surface a clean 500 to the caller
        raise HTTPException(status_code=500, detail=f"Extraction failed: {e}") from e

    # output guardrail: never let secret-shaped strings leave
    for fr in result.fields.values():
        if fr.value:
            fr.value = scrub_output(fr.value)
    return result
