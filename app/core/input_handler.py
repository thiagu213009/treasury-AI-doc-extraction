"""
Input normalisation.

The caller can hand us the document three ways — a file path, a base64 string, or
plain text. This module turns any of them into what the extraction step needs:
either page image(s) as base64 (for the vision/LLM path) or plain text (for the
regex path). Keeping this in one place is why the service accepts flexible input
without the rest of the code caring how the document arrived.
"""
import base64
import os

from app.models.schemas import InputType


def load_as_text(input_type: InputType, content: str) -> str:
    """
    Return the document's text.
      - PLAIN_TEXT: returned as-is
      - FILE_PATH / BASE64: extract text from the (PDF) bytes
    """
    if input_type == InputType.PLAIN_TEXT:
        return content

    raw = _to_bytes(input_type, content)
    return _pdf_bytes_to_text(raw)


def load_as_image_b64(input_type: InputType, content: str) -> str:
    """
    Return a base64 image the vision model can read.
      - BASE64: assumed already an image/PDF-page base64 -> returned as-is
      - FILE_PATH: read bytes, render first page to PNG base64
      - PLAIN_TEXT: not an image; caller should use the text path instead
    """
    if input_type == InputType.PLAIN_TEXT:
        raise ValueError("PLAIN_TEXT has no image representation; use the text path.")
    if input_type == InputType.BASE64:
        return content
    # FILE_PATH -> render first page to PNG
    raw = _read_file(content)
    return _pdf_first_page_to_png_b64(raw)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _to_bytes(input_type: InputType, content: str) -> bytes:
    if input_type == InputType.BASE64:
        return base64.b64decode(content)
    if input_type == InputType.FILE_PATH:
        return _read_file(content)
    raise ValueError(f"Cannot convert {input_type} to bytes.")


def _read_file(path: str) -> bytes:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Document not found: {path}")
    with open(path, "rb") as f:
        return f.read()


def _pdf_bytes_to_text(raw: bytes) -> str:
    """Native text extraction from a (digital) PDF via pypdf."""
    import io
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(raw))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _pdf_first_page_to_png_b64(raw: bytes) -> str:
    """
    Render the first PDF page to a PNG and return it base64-encoded.
    Uses PyMuPDF (fitz). For multi-page handling see README (targeted pages).
    """
    import fitz  # PyMuPDF

    doc = fitz.open(stream=raw, filetype="pdf")
    page = doc.load_page(0)
    pix = page.get_pixmap(dpi=150)
    return base64.b64encode(pix.tobytes("png")).decode("utf-8")
