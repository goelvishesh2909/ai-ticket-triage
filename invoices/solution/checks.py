"""Business checks: what a schema can't tell you. All in plain code, no LLM.

In a real system VENDORS, OPEN_POS and PAID_INVOICES come from the ERP
(NetSuite, SAP, Oracle...). Here they're in-memory and made up.
"""
from datetime import date

from schemas import Check, InvoiceExtraction

VENDORS = {
    "12-3456789": "Brightline Packaging Co.",
    "98-7654321": "Tidewater Freight Logistics LLC",
    "27-4410982": "Northgate Office Supply Inc.",
    "61-2093847": "Cobalt Facility Services LLC",
}
OPEN_POS = {
    "PO-88213": {"vendor_ein": "12-3456789", "amount": 18450.00},
    "PO-90117": {"vendor_ein": "27-4410982", "amount": 12000.00},
    "PO-90233": {"vendor_ein": "98-7654321", "amount": 6300.00},
    "PO-90310": {"vendor_ein": "61-2093847", "amount": 4860.00},
}
PAID_INVOICES = {("12-3456789", "INV-19988")}

APPROVAL_LIMIT_USD = 25_000      # above this, a human approves
PO_TOLERANCE = 0.02              # 2% price variance allowed vs the PO
MIN_CONFIDENCE = 0.7
CENT = 0.01


def run_checks(inv: InvoiceExtraction, today: date | None = None) -> list[Check]:
    today = today or date.today()
    checks: list[Check] = []

    bad_lines = [li.description for li in inv.line_items if abs(li.quantity * li.unit_price - li.amount) > CENT]
    checks.append(Check(name="line_math", passed=not bad_lines,
                        detail=f"qty x price != amount on: {bad_lines}" if bad_lines else "every line adds up"))

    lines_sum = round(sum(li.amount for li in inv.line_items), 2)
    checks.append(Check(name="subtotal_matches_lines", passed=abs(lines_sum - inv.subtotal) <= CENT,
                        detail=f"lines sum to {lines_sum:,.2f}, subtotal says {inv.subtotal:,.2f}"))

    expected_total = round(inv.subtotal + inv.tax, 2)
    checks.append(Check(name="total_matches", passed=abs(expected_total - inv.total) <= CENT,
                        detail=f"subtotal + tax = {expected_total:,.2f}, total says {inv.total:,.2f}"))

    checks.append(Check(name="dates_valid", passed=inv.invoice_date <= today and inv.due_date >= inv.invoice_date,
                        detail=f"invoice {inv.invoice_date}, due {inv.due_date}"))

    known = inv.vendor_ein in VENDORS
    checks.append(Check(name="known_vendor", passed=known,
                        detail="in vendor master" if known else "new or unverified vendor: needs W-9 and bank verification"))

    dup = (inv.vendor_ein, inv.invoice_number) in PAID_INVOICES
    checks.append(Check(name="not_duplicate", passed=not dup,
                        detail="already paid" if dup else "not seen before"))

    po = OPEN_POS.get(inv.po_number or "")
    if po is None:
        checks.append(Check(name="po_match", passed=False, detail="no matching open PO"))
    else:
        within = abs(inv.total - po["amount"]) <= po["amount"] * PO_TOLERANCE and po["vendor_ein"] == inv.vendor_ein
        checks.append(Check(name="po_match", passed=within,
                            detail=f"PO amount {po['amount']:,.2f} vs invoice {inv.total:,.2f}"))
    return checks


def review_reasons(inv: InvoiceExtraction, checks: list[Check]) -> list[str]:
    """Approval policy lives in code, not in the prompt."""
    reasons = [f"failed check: {c.name} ({c.detail})" for c in checks if not c.passed]
    if inv.total > APPROVAL_LIMIT_USD:
        reasons.append(f"total ${inv.total:,.2f} is over the ${APPROVAL_LIMIT_USD:,} approval limit")
    if inv.confidence < MIN_CONFIDENCE:
        reasons.append(f"model confidence {inv.confidence} below {MIN_CONFIDENCE}")
    return reasons
