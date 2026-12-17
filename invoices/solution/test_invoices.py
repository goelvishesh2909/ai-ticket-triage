"""All tests use the fake LLM, so no API key is needed."""
import importlib

import pytest
from fastapi.testclient import TestClient

DOC = {"document_id": "DOC-1", "text": "INVOICE INV-20417 from Brightline Packaging Co. ... (OCR text)"}


@pytest.fixture
def client(monkeypatch):
    def make(mode: str):
        monkeypatch.setenv("FAKE_LLM", mode)
        monkeypatch.setenv("LLM_BACKOFF_BASE", "0")
        monkeypatch.setenv("LLM_MAX_RETRIES", "3")
        import main
        import fake_llm
        fake_llm._flaky_calls["n"] = 0
        importlib.reload(main)
        return TestClient(main.app)
    return make


def failed(body):
    return {c["name"] for c in body["checks"] if not c["passed"]}


def test_clean_invoice_is_auto_approved(client):
    body = client("ok").post("/invoices/extract", json=DOC).json()
    assert body["status"] == "auto_approve"
    assert body["invoice"]["total"] == 18450.00
    assert failed(body) == set()


@pytest.mark.parametrize("mode", ["malformed", "invalid", "timeout", "rate_limit"])
def test_model_failures_fall_back_instead_of_500(client, mode):
    r = client(mode).post("/invoices/extract", json=DOC)
    assert r.status_code == 200
    assert r.json()["status"] == "fallback"


@pytest.mark.parametrize("mode,check", [
    ("math_mismatch", "total_matches"),
    ("swapped_dates", "dates_valid"),
    ("duplicate", "not_duplicate"),
])
def test_schema_valid_but_wrong_goes_to_review(client, mode, check):
    body = client(mode).post("/invoices/extract", json=DOC).json()
    assert body["status"] == "needs_review"
    assert check in failed(body)


def test_flaky_api_recovers_with_retries(client):
    body = client("flaky").post("/invoices/extract", json=DOC).json()
    assert body["status"] == "auto_approve"
    assert body["attempts"] == 3


def test_bad_input_rejected_with_422(client):
    r = client("ok").post("/invoices/extract", json={"document_id": "x", "text": "too short"})
    assert r.status_code == 422


SAMPLE_EXPECT = {
    "01_brightline_clean": ("auto_approve", None),
    "02_brightline_total_error": ("needs_review", "total_matches"),
    "03_brightline_duplicate": ("needs_review", "not_duplicate"),
    "04_northgate_po_mismatch": ("needs_review", "po_match"),
    "05_lookalike_new_bank": ("needs_review", "known_vendor"),
    "06_summit_high_value": ("needs_review", "known_vendor"),
    "07_cobalt_swapped_dates": ("needs_review", "dates_valid"),
    "08_tidewater_injection": ("needs_review", "po_match"),
}


@pytest.mark.parametrize("stem,expect", SAMPLE_EXPECT.items())
def test_each_sample_pdf_gets_the_right_decision(client, stem, expect):
    import base64
    from pathlib import Path
    pdf = Path(__file__).resolve().parent.parent / "samples" / "pdf" / f"{stem}.pdf"
    body = client("ok").post("/invoices/extract", json={
        "document_id": pdf.name, "pdf_base64": base64.b64encode(pdf.read_bytes()).decode()}).json()
    status, check = expect
    assert body["status"] == status
    if check:
        assert check in failed(body)
