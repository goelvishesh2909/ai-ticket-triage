"""A fake LLM that fails the way real LLM APIs fail in production.

Set FAKE_LLM in .env (see README). Shared by starter/ and solution/.
All vendors, EINs, POs and amounts here are made up.
"""
import json
import time


class FakeTimeout(Exception):
    """Like the API hanging past our deadline."""


class FakeRateLimit(Exception):
    """Like an HTTP 429 from the provider."""
    code = 429


GOOD = {
    "vendor_name": "Brightline Packaging Co.",
    "vendor_ein": "12-3456789",
    "invoice_number": "INV-20417",
    "invoice_date": "2026-11-18",
    "due_date": "2026-12-18",
    "po_number": "PO-88213",
    "payment_terms": "Net 30",
    "currency": "USD",
    "line_items": [
        {"description": "Corrugated shipping boxes, 18x12x12", "quantity": 1500, "unit_price": 8.40, "amount": 12600.00},
        {"description": "Packing tape, 3in, case of 36", "quantity": 300, "unit_price": 4.50, "amount": 1350.00},
        {"description": "Stretch pallet wrap, 18in roll", "quantity": 120, "unit_price": 37.50, "amount": 4500.00},
    ],
    "subtotal": 18450.00,
    "tax": 0.00,
    "total": 18450.00,
    "confidence": 0.93,
}

_flaky_calls = {"n": 0}


def fake_generate(mode: str, invoice_text: str, timeout_s: float = 10) -> str:
    """Return raw model text (a string), the way an LLM SDK does."""
    if mode == "ok":
        return json.dumps(GOOD)
    if mode == "malformed":
        # Markdown fence and a trailing comma: json.loads() raises.
        return '```json\n{"vendor_name": "Brightline Packaging Co.", "total": 18450.00,}\n```'
    if mode == "invalid":
        # Valid JSON, but it breaks the contract: amount as a string, bad date, wrong currency.
        bad = dict(GOOD, total="$18,450", invoice_date="18/11/2026", currency="usd")
        return json.dumps(bad)
    if mode == "math_mismatch":
        # Passes the schema. The total is a transposition (18,540 vs 18,450): only a business check catches it.
        return json.dumps(dict(GOOD, total=18540.00))
    if mode == "swapped_dates":
        # Passes the schema. Due date is before the invoice date.
        return json.dumps(dict(GOOD, invoice_date="2026-12-18", due_date="2026-11-18"))
    if mode == "duplicate":
        # Passes everything except: we already paid this invoice number for this vendor.
        return json.dumps(dict(GOOD, invoice_number="INV-19988"))
    if mode == "timeout":
        time.sleep(min(timeout_s, 2))  # don't actually hang the class
        raise FakeTimeout("LLM call exceeded deadline")
    if mode == "rate_limit":
        raise FakeRateLimit("429 RESOURCE_EXHAUSTED: quota exceeded")
    if mode == "flaky":
        _flaky_calls["n"] += 1
        if _flaky_calls["n"] % 3 != 0:
            raise FakeRateLimit("429 RESOURCE_EXHAUSTED (transient)")
        return json.dumps(GOOD)
    raise ValueError(f"Unknown FAKE_LLM mode: {mode}")
