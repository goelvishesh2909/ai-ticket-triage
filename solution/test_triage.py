"""All tests use the fake LLM, so no API key is needed."""
import importlib

import pytest
from fastapi.testclient import TestClient

TICKET = {
    "ticket_id": "T-1001",
    "customer_tier": "enterprise",
    "text": "Our payment run failed twice today and 40 vendors were not paid.",
}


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


def test_happy_path_returns_valid_contract(client):
    r = client("ok").post("/triage", json=TICKET)
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "llm"
    assert body["priority"] == "p1"
    assert body["needs_human_review"] is True  # p1 always reviewed (business rule)


@pytest.mark.parametrize("mode", ["malformed", "invalid", "timeout", "rate_limit"])
def test_failures_fall_back_instead_of_500(client, mode):
    r = client(mode).post("/triage", json=TICKET)
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "fallback"
    assert body["needs_human_review"] is True
    assert body["priority"] == "p1"  # enterprise fallback is conservative


def test_flaky_api_recovers_with_retries(client):
    r = client("flaky").post("/triage", json=TICKET)
    body = r.json()
    assert body["source"] == "llm"
    assert body["attempts"] == 3


def test_bad_input_rejected_with_422(client):
    r = client("ok").post("/triage", json={"ticket_id": "x", "text": "hi", "customer_tier": "vip"})
    assert r.status_code == 422
