"""A fake LLM that fails the way real LLM APIs fail in production.

Set FAKE_LLM in .env (see README). Shared by starter/ and solution/.
"""
import json
import time


class FakeTimeout(Exception):
    """Like the API hanging past our deadline."""


class FakeRateLimit(Exception):
    """Like an HTTP 429 from the provider."""
    code = 429


_GOOD = {
    "category": "billing",
    "priority": "p1",
    "sentiment": "angry",
    "summary": "Payment run failed twice; 40 vendors unpaid, repeat issue.",
    "suggested_reply": "We're sorry about this. We've escalated your payment-run failure to our payments team "
                       "as P1 and will update you within the hour.",
    "confidence": 0.86,
}

_flaky_calls = {"n": 0}


def fake_generate(mode: str, ticket_text: str, timeout_s: float = 10) -> str:
    """Return raw model text (a string), the way an LLM SDK does."""
    if mode == "ok":
        return json.dumps(_GOOD)
    if mode == "malformed":
        # Markdown fence and a trailing comma: json.loads() raises.
        return '```json\n{"category": "billing", "priority": "p1",}\n```'
    if mode == "invalid":
        # Valid JSON, but these values break the contract.
        bad = dict(_GOOD, priority="super urgent", confidence=7)
        return json.dumps(bad)
    if mode == "timeout":
        time.sleep(min(timeout_s, 2))  # don't actually hang the class
        raise FakeTimeout("LLM call exceeded deadline")
    if mode == "rate_limit":
        raise FakeRateLimit("429 RESOURCE_EXHAUSTED: quota exceeded")
    if mode == "flaky":
        _flaky_calls["n"] += 1
        if _flaky_calls["n"] % 3 != 0:
            raise FakeRateLimit("429 RESOURCE_EXHAUSTED (transient)")
        return json.dumps(_GOOD)
    raise ValueError(f"Unknown FAKE_LLM mode: {mode}")
