"""STARTER: the 'prototype' version. It works on the happy path.

Try it with FAKE_LLM=malformed / invalid / math_mismatch / rate_limit and watch what happens.
Then fix the TODOs one by one.
"""
import base64
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT.parent / ".env")

from fake_llm import fake_generate  # noqa: E402

FAKE_LLM = os.getenv("FAKE_LLM", "off")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

app = FastAPI(title="AP Invoice Extraction (starter)")


class InvoiceIn(BaseModel):
    document_id: str
    text: str | None = None          # invoice text, or...
    pdf_base64: str | None = None    # ...the PDF itself, base64-encoded


# TODO 1 (contract): define InvoiceExtraction and LineItem with Pydantic:
#         dates as `date`, amounts as floats >= 0, currency as an Enum ("USD"),
#         vendor_ein matching NN-NNNNNNN, at least one line item.


PROMPT = """Extract this vendor invoice as JSON with keys:
vendor_name, vendor_ein, invoice_number, invoice_date, due_date, po_number,
line_items (description, quantity, unit_price, amount), subtotal, tax, total.

{text}"""


def call_llm(prompt: str, pdf_base64: str | None = None, document_id: str = "") -> str:
    if FAKE_LLM != "off":
        sample = ROOT / "samples" / "pdf" / f"{Path(document_id).stem}.json"
        if FAKE_LLM == "ok" and sample.exists():
            return sample.read_text()  # offline: what a perfect model would read from that sample PDF
        return fake_generate(FAKE_LLM, prompt)

    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    contents = prompt
    if pdf_base64:  # Gemini reads the PDF directly
        contents = [types.Part.from_bytes(data=base64.b64decode(pdf_base64), mime_type="application/pdf"), prompt]
    # TODO 2 (structured output): pass a config with response_mime_type="application/json"
    #         and a response_schema describing the invoice.
    # TODO 5 (fail well): add a timeout, and retry on 429 / 5xx / timeouts with backoff.
    response = client.models.generate_content(model=MODEL, contents=contents)
    return response.text


@app.post("/invoices/extract")
def extract(doc: InvoiceIn):
    raw = call_llm(PROMPT.format(text=doc.text or "(the attached PDF)"), doc.pdf_base64, doc.document_id)
    # TODO 3 (validate): parse with InvoiceExtraction.model_validate_json(raw), not json.loads.
    # TODO 4 (business checks): do the lines add up to the subtotal? subtotal + tax = total?
    #         Is the due date after the invoice date? Already paid? Matches the PO?
    #         Over $25,000? Any failure -> status "needs_review", never auto-pay.
    # TODO 5 (fallback): if the model fails after retries, return status "fallback", not a 500.
    invoice = json.loads(raw)
    return {"document_id": doc.document_id, "status": "auto_approve", "invoice": invoice}


@app.get("/health")
def health():
    return {"status": "ok", "fake_llm": FAKE_LLM}
