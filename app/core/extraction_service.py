"""
Extraction orchestration — the service brain.

Ties the pieces together in the order the architecture story describes:
  1. normalise input (file_path / base64 / plain_text)
  2. decide the path: structured -> regex, unstructured -> LLM
  3. run guardrails (input screening) on any text we send to a model
  4. extract
  5. apply the confidence gate -> flag review_required
"""
from app.core import guardrails, input_handler, llm_extractor, regex_extractor
from app.core.config import settings
from app.models.schemas import (
    DocType,
    ExtractionRequest,
    ExtractionResponse,
    InputType,
)
from app.providers.model_factory import get_provider


def run_extraction(req: ExtractionRequest) -> ExtractionResponse:
    provider = get_provider()

    # ---- decide the path ----------------------------------------------------
    use_regex = req.doc_type == DocType.STRUCTURED

    if use_regex:
        text = input_handler.load_as_text(req.input_type, req.content)
        guardrails.screen_input(text)
        field_results = regex_extractor.extract_fields(text, req.fields)
        method = "regex"
    else:
        # LLM path — prefer sending an image (vision) unless we only have text
        system_prompt = req.system_prompt or llm_extractor.DEFAULT_SYSTEM_PROMPT
        user_prompt = req.user_prompt or llm_extractor.build_user_prompt(req.fields)

        if req.input_type == InputType.PLAIN_TEXT:
            text = req.content
            guardrails.screen_input(text)
            field_results = llm_extractor.run_llm_extraction(
                provider, req.fields,
                system_prompt=system_prompt, user_prompt=user_prompt, text=text,
            )
        else:
            image_b64 = input_handler.load_as_image_b64(req.input_type, req.content)
            field_results = llm_extractor.run_llm_extraction(
                provider, req.fields,
                system_prompt=system_prompt, user_prompt=user_prompt,
                image_b64=image_b64,
            )
        method = "llm"

    # ---- confidence gate ----------------------------------------------------
    review_required = any(
        fr.confidence < settings.CONFIDENCE_THRESHOLD for fr in field_results.values()
    )

    return ExtractionResponse(
        fields=field_results,
        review_required=review_required,
        provider=provider.name,
        method=method,
    )
