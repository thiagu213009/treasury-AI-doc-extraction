"""
Demo caller — stands in for Blue Prism.

In production, Blue Prism converts the PDF to base64 and POSTs to /extract, then
reads the JSON back. Here we do the same thing from a script so the demo runs with
no RPA tool. Run the service first (see README), then: python samples/demo_client.py
"""
import base64
import json

import requests

SERVICE_URL = "http://localhost:8000/extract"


def call_structured():
    """Structured invoice -> regex path (works with any provider, no LLM needed)."""
    with open("samples/structured_invoice.txt", "r", encoding="utf-8") as f:
        text = f.read()

    payload = {
        "input_type": "plain_text",
        "content": text,
        "fields": ["invoice_number", "beneficiary_name", "amount", "value_date"],
        "doc_type": "structured",
    }
    _post("STRUCTURED (regex path)", payload)


def call_unstructured_text():
    """Unstructured text -> LLM path. (Swap to base64 image for a scanned PDF.)"""
    text = (
        "Payment instruction received. Please remit fifteen thousand USD to "
        "ABC Trading Co. Reference our advice dated 3rd March. Beneficiary bank "
        "details attached separately."
    )
    payload = {
        "input_type": "plain_text",
        "content": text,
        "fields": ["beneficiary_name", "amount", "currency"],
        "doc_type": "unstructured",
    }
    _post("UNSTRUCTURED (LLM path)", payload)


def _post(label: str, payload: dict):
    print(f"\n=== {label} ===")
    try:
        resp = requests.post(SERVICE_URL, json=payload, timeout=120)
        print(f"HTTP {resp.status_code}")
        print(json.dumps(resp.json(), indent=2))
    except requests.RequestException as e:
        print(f"Request failed: {e}")


if __name__ == "__main__":
    call_structured()
    call_unstructured_text()
