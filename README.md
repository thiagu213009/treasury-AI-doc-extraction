# Treasury Document Extraction Service

A production-shaped document field-extraction service for treasury operations.
It pulls specific field values (beneficiary name, amount, value date, …) out of
treasury documents — many of them unstructured, handwritten, or scanned — and
returns them as structured JSON with a per-field confidence score.

The interesting part is **the architecture, not the model call**: a thin,
provider-agnostic service sits between the automation layer (Blue Prism) and the
LLM, so the caller depends only on a stable contract while the model behind it can
change with a single config switch.

---

## Why a service layer at all?

Blue Prism could call an LLM API directly — and in an earlier iteration, some
processes did. The service layer earns its place because it **moves all the
intelligence and control out of the RPA tool and into one governed place**:

- **Centralised extraction logic** — prompt construction, structured-vs-unstructured
  routing, JSON validation, and the confidence gate live here, reused by every
  process instead of being duplicated across Blue Prism configs.
- **One config point for the model** — swapping GPT-4o for a cheaper/newer model,
  or a different provider entirely, is a config change here; Blue Prism never changes.
- **Data residency & governance** — this is the single place to keep sensitive
  documents in-tenant and to enforce guardrails (input screening, output scrubbing).
- **Secret containment** — Blue Prism only holds the key to *this* service; the
  model-provider key lives here and never reaches the RPA side.

The RPA side only ever knows: **POST a document + fields to `/extract`, get JSON back.**

---

## Extraction strategy: the right tool per document

| Document type | Path | Why |
|---|---|---|
| **Structured / fixed layout** | text extraction + **regex** | Deterministic, cheap, no model cost. Fields sit in predictable places. |
| **Unstructured / handwritten / scanned** | **LLM** (vision) | Layout and labels vary; you must *interpret* the document to find the values. |

**"Why not just OCR/Tesseract?"** OCR only turns an image into raw text — it can't
tell you *which* text is the beneficiary name on a variable layout. OCR and the LLM
aren't competitors: OCR can be a pre-step; the real choice is **regex vs LLM** at the
field-extraction stage.

---

## The provider abstraction (the core of the design)

Everything in the app depends only on a small interface, `LLMProvider.extract(...)`.
`model_factory.get_provider()` is the **one place** that knows concrete providers
exist. Change `MODEL_PROVIDER` and the whole service swaps backend — no other file
changes.

```
        Blue Prism  (stable contract: document + fields -> JSON)
             |
        FastAPI /extract
             |
     extraction_service  --- input_handler / guardrails / regex / llm
             |
        model_factory   <-- switches on MODEL_PROVIDER
          /   |   \
    Ollama  OpenAI  Azure(OpenAI / Foundry)
```

Supported providers:

- **`ollama`** (default) — local, free, no key. Nothing leaves the machine — the
  cleanest possible demonstration of the data-residency argument.
- **`openai`** — OpenAI cloud.
- **`azure`** — Azure OpenAI / Microsoft Foundry.

All three speak the OpenAI chat-completions shape, so provider code stays tiny and
the response handling is identical.

---

## Cloud model hosting — how enterprises actually run this

When an enterprise "deploys a model," it is **not** installing or hosting the model
itself. The model already lives on the cloud provider's infrastructure. "Deployment"
means creating your own **private, governed endpoint** into that model, inside your
own tenant/region, with your own access control, quota, and logging.

### Azure OpenAI / Foundry
- Create an **Azure OpenAI resource** in a chosen **region** (region = data
  residency lever).
- **Deploy a model** in Azure AI Foundry: pick a base model, give the deployment a
  **name**, choose a tier (Standard = pay-per-token).
- You get an **endpoint URL**, an **API key**, and a **deployment name**. In code you
  call the **deployment name**, not the raw model name.
- Auth: **API key** in header, or Microsoft **Entra ID** (identity-based).
- **Foundry hosts non-OpenAI frontier models (e.g. Claude) alongside GPT** under one
  Azure control plane — so changing model *family* can happen without leaving Azure.
  (Note: some non-OpenAI models currently run on the vendor's managed infra behind
  Azure's control plane rather than fully Azure-native regional infra — check current
  residency specifics for strict requirements.)

### AWS Bedrock (the parallel)
- Bedrock is already available in your AWS account; pick a **region**.
- **Enable model access** for the models you want; call a model by its **model ID**
  (no per-service "deployment" for on-demand use).
- **Multi-vendor**: Claude, Llama, Titan/Nova, Mistral, … behind one API. The unified
  **Converse API** gives one request/response shape across vendors.
- Auth: **AWS IAM** (access keys or, in production, IAM roles) — no standalone service
  key like Azure.

| | Azure OpenAI / Foundry | AWS Bedrock |
|---|---|---|
| Models | OpenAI GPT; + Claude/others via Foundry | Multi-vendor (Claude, Llama, Titan, Mistral) |
| Setup unit | create resource + **deploy model (named deployment)** | **enable model access**, call by **model ID** |
| Code identifier | deployment name | model ID |
| Auth | API key / Entra ID | AWS IAM |
| SDK | `openai` (`AzureOpenAI`) | `boto3` (`bedrock-runtime`) |
| Unified call shape | OpenAI chat API | Converse API |
| Region = residency | yes | yes |

---

## Confidence gate & reliability

The LLM returns a **per-field confidence** alongside each value. Any field below
`CONFIDENCE_THRESHOLD` sets `review_required: true`, and the caller routes that
document to a human instead of straight-through processing.

Important nuance: **LLM self-reported confidence is not truly calibrated.** It is
used as a *relative triage signal*, not a probability. The real safeguard is the
threshold + human review behind it — so even an imperfect score still protects the
process. Stronger checks (value-in-document verification, per-field format rules, a
second verification pass) are the natural next step.

---

## Guardrails

One enforcement point in the service:
- **Input screening** — document text is treated as *data, not instructions*; likely
  prompt-injection content is rejected.
- **Output scrubbing** — secret-shaped strings are redacted before any response leaves.

These are intentionally simple/rule-based here; in production this boundary is where
a managed content-safety / DLP service plugs in.

---

## Run it

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # defaults to MODEL_PROVIDER=ollama

# start the service
python -m uvicorn app.main:app --reload --port 8000
```

- Interactive API docs / demo UI: **http://localhost:8000/docs**
- Health + active provider: **http://localhost:8000/health**
- Simulate the Blue Prism caller: `python samples/demo_client.py`

The **structured/regex path needs no model** and runs anywhere. For the LLM path with
the default provider, install [Ollama](https://ollama.com) and pull a vision model
(e.g. `ollama pull llama3.2-vision`). To use cloud instead, set `MODEL_PROVIDER=openai`
or `azure` in `.env` and fill in that provider's block.

```bash
pytest        # 10 offline tests (regex, JSON parsing, guardrails, confidence gate, contract)
```

---

## Request / response contract

`POST /extract`
```json
{
  "input_type": "base64",            // file_path | base64 | plain_text
  "content": "<document>",
  "fields": ["beneficiary_name", "amount", "value_date"],
  "doc_type": "auto"                 // structured | unstructured | auto
}
```
```json
{
  "fields": {
    "beneficiary_name": { "value": "ABC Trading Co", "confidence": 0.97 },
    "amount":           { "value": "15,000.00",      "confidence": 0.62 }
  },
  "review_required": true,
  "provider": "azure",
  "method": "llm"
}
```

## Project layout
```
app/
  main.py                     FastAPI app + /extract
  models/schemas.py           the stable request/response contract
  core/
    config.py                 env-driven settings (MODEL_PROVIDER switch, threshold)
    input_handler.py          file_path / base64 / plain_text -> text or page image
    guardrails.py             input screening + output scrubbing
    regex_extractor.py        deterministic structured-doc extraction
    llm_extractor.py          prompt building + JSON parsing/validation
    extraction_service.py     orchestration: route -> guardrail -> extract -> gate
  providers/
    base.py                   LLMProvider interface (the abstraction boundary)
    openai_compatible.py      Ollama + OpenAI
    azure_provider.py         Azure OpenAI / Foundry
    model_factory.py          the single provider switch
samples/                      demo client (Blue Prism stand-in) + sample doc
tests/                        offline unit tests
```
