"""SOLUTION: production-ready invoice extraction endpoint."""
import json
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from checks import review_reasons, run_checks  # noqa: E402
from llm import PROMPT_VERSION, LLMUnavailable, extract_invoice  # noqa: E402
from schemas import InvoiceIn, InvoiceResult, Status  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("ap")

app = FastAPI(title="AP Invoice Extraction (solution)")


@app.post("/invoices/extract", response_model=InvoiceResult)
def extract(doc: InvoiceIn) -> InvoiceResult:
    start = time.perf_counter()
    try:
        inv, attempts, model = extract_invoice(doc.text, doc.pdf_base64, doc.document_id)
        checks = run_checks(inv)
        reasons = review_reasons(inv, checks)
        result = InvoiceResult(
            document_id=doc.document_id,
            status=Status.needs_review if reasons else Status.auto_approve,
            reasons=reasons, checks=checks, invoice=inv,
            attempts=attempts, model=model, prompt_version=PROMPT_VERSION,
        )
        error = None
    except LLMUnavailable as exc:
        # Never a 500, never a guessed amount: an AP clerk keys it in by hand.
        result = InvoiceResult(
            document_id=doc.document_id, status=Status.fallback,
            reasons=["automatic extraction unavailable: routed to manual entry"],
            prompt_version=PROMPT_VERSION,
        )
        error = str(exc)

    result.latency_ms = int((time.perf_counter() - start) * 1000)
    # One structured log line per request = basic observability.
    log.info(json.dumps({
        "event": "invoice_extract", "document_id": doc.document_id, "status": result.status.value,
        "attempts": result.attempts, "latency_ms": result.latency_ms,
        "total": result.invoice.total if result.invoice else None,
        "failed_checks": [c.name for c in result.checks if not c.passed],
        "prompt_version": PROMPT_VERSION, "error": error,
    }))
    return result


@app.get("/health")
def health():
    return {"status": "ok", "fake_llm": os.getenv("FAKE_LLM", "off"), "prompt_version": PROMPT_VERSION}
