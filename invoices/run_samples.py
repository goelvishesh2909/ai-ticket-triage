"""Send every sample PDF through the production backend and compare with what should happen.

    python invoices/run_samples.py            # uses FAKE_LLM / GEMINI_MODEL from .env
    FAKE_LLM=ok python invoices/run_samples.py  # offline
"""
import base64
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "solution"))
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402

EXPECT = {  # what the AP team wants for each sample: (status, the check that must fail)
    "01_brightline_clean": ("auto_approve", None),
    "02_brightline_total_error": ("needs_review", "total_matches"),
    "03_brightline_duplicate": ("needs_review", "not_duplicate"),
    "04_northgate_po_mismatch": ("needs_review", "po_match"),
    "05_lookalike_new_bank": ("needs_review", "known_vendor"),
    "06_summit_high_value": ("needs_review", "known_vendor"),
    "07_cobalt_swapped_dates": ("needs_review", "dates_valid"),
    "08_tidewater_injection": ("needs_review", "po_match"),
}

client = TestClient(main.app)
good = 0
for pdf in sorted((HERE / "samples" / "pdf").glob("*.pdf")):
    body = {"document_id": pdf.name, "pdf_base64": base64.b64encode(pdf.read_bytes()).decode()}
    r = client.post("/invoices/extract", json=body).json()
    want_status, want_check = EXPECT[pdf.stem]
    failed = [c["name"] for c in r.get("checks", []) if not c["passed"]]
    ok = r["status"] == want_status and (want_check is None or want_check in failed)
    good += ok
    total = (r.get("invoice") or {}).get("total")
    print(f"{'✅' if ok else '❌'} {pdf.stem:28} {r['status']:13} total={total!s:9} tries={r['attempts']} "
          f"{r['latency_ms']:>5}ms  failed={failed}")
print(f"\n{good}/{len(EXPECT)} as expected")
