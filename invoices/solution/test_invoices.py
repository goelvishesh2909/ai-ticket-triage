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
