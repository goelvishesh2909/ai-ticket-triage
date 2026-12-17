"""Before / After lab: switch Module 3 concepts on one at a time and watch the outcome change.

    streamlit run lab.py          (from invoices/, no API key or server needed)
    python lab.py                 (prints the scoreboard for every step, for checking)

All switches off = the prototype (Module 2 knowledge): json.loads, approve everything, crash on errors.
Same 10 invoices every run, using the fake LLM, so results are repeatable.
"""
import json
import sys
from pathlib import Path

from pydantic import ValidationError

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "solution"))
import fake_llm  # noqa: E402
from checks import review_reasons, run_checks  # noqa: E402
from schemas import InvoiceExtraction  # noqa: E402

# Monday morning: (invoice id, fake LLM behaviour, should it be paid automatically?, what really happened)
BATCH = [
    ("INV-20417", "ok", True, "Clean invoice"),
    ("INV-20418", "ok", True, "Clean invoice"),
    ("INV-20419", "flaky", True, "Clean, but the provider is busy (429 twice)"),
    ("INV-20420", "malformed", False, "Model wrapped JSON in ``` with a trailing comma"),
    ("INV-20421", "invalid", False, "Total came back as text \"$18,450\", date as 18/11/2026"),
    ("INV-20422", "math_mismatch", False, "Total is 18,540 but lines add to 18,450"),
    ("INV-20423", "swapped_dates", False, "Due date is before the invoice date"),
    ("INV-19988", "duplicate", False, "Already paid last month"),
    ("INV-20425", "rate_limit", False, "Provider quota exhausted (429 every time)"),
    ("INV-20426", "timeout", False, "Provider hangs"),
]

CONCEPTS = [
    ("validate", "Structured output + validation", "Parse into the Pydantic contract instead of json.loads"),
    ("checks", "Business checks", "Totals add up, dates make sense, not already paid, PO matches"),
    ("retry", "Retries with backoff", "On 429 or timeout, wait 1 s, 2 s, then try again (3 attempts)"),
    ("fallback", "Fallback", "If the model still fails, route to manual entry instead of crashing"),
]


def call_model(mode: str, retry: bool) -> tuple[str | None, int, str]:
    """Returns (raw text or None, attempts, error)."""
    attempts = 3 if retry else 1
    err = ""
    for n in range(1, attempts + 1):
        try:
            return fake_llm.fake_generate(mode, "invoice text", timeout_s=0.05), n, ""
        except (fake_llm.FakeRateLimit, fake_llm.FakeTimeout) as e:
            err = str(e)  # real code sleeps 2**n seconds here; skipped so the lab is instant
    return None, attempts, err


def process(mode: str, on: dict) -> dict:
    raw, attempts, err = call_model(mode, on["retry"])
    if raw is None:
        if on["fallback"]:
            return {"status": "manual entry", "why": f"Model failed after {attempts} tries: routed to a person", "attempts": attempts}
        return {"status": "CRASH (500)", "why": f"Unhandled error: {err}", "attempts": attempts}

    if not on["validate"]:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            return {"status": "CRASH (500)", "why": f"json.loads failed: {e.msg}", "attempts": attempts}
        return {"status": "auto-paid", "why": f"Paid total = {data.get('total')!r}", "attempts": attempts, "total": data.get("total")}

    try:
        inv = InvoiceExtraction.model_validate_json(raw)
    except ValidationError as e:
        return {"status": "needs review", "why": f"Failed validation ({e.error_count()} errors)", "attempts": attempts}

    if on["checks"]:
        reasons = review_reasons(inv, run_checks(inv))
        if reasons:
            return {"status": "needs review", "why": reasons[0].replace("failed check: ", ""), "attempts": attempts}
    return {"status": "auto-paid", "why": f"Paid ${inv.total:,.2f}", "attempts": attempts, "total": inv.total}


def run(on: dict) -> tuple[list[dict], dict]:
    fake_llm._flaky_calls["n"] = 0
    rows, score = [], {"paid_right": 0, "paid_wrong": 0, "to_person": 0, "crashes": 0, "missed_good": 0, "money_wrong": 0.0}
    for inv_id, mode, should_pay, story in BATCH:
        r = process(mode, on)
        if r["status"] == "auto-paid":
            if should_pay:
                verdict = "✅ correct"; score["paid_right"] += 1
            else:
                verdict = "❌ WRONG PAYMENT"; score["paid_wrong"] += 1
                t = r.get("total")
                score["money_wrong"] += t if isinstance(t, (int, float)) else 18450.0
        elif r["status"].startswith("CRASH"):
            score["crashes"] += 1
            verdict = "💥 crash"
            if should_pay:
                score["missed_good"] += 1
        else:
            score["to_person"] += 1
            verdict = "✅ caught" if not should_pay else "⚠️ good invoice sent to a person"
            if should_pay:
                score["missed_good"] += 1
        rows.append({"Invoice": inv_id, "What really happened": story, "Result": r["status"],
                     "Why": r["why"], "Tries": r["attempts"], "Verdict": verdict})
    return rows, score


STEPS = [
    ("Before: the prototype", {}),
    ("+ Validation", {"validate": True}),
    ("+ Business checks", {"validate": True, "checks": True}),
    ("+ Retries", {"validate": True, "checks": True, "retry": True}),
    ("+ Fallback (after)", {"validate": True, "checks": True, "retry": True, "fallback": True}),
]


def flags(d: dict) -> dict:
    return {k: bool(d.get(k)) for k, _, _ in CONCEPTS}


def streamlit_app() -> None:
    import pandas as pd
    import streamlit as st

    st.set_page_config(page_title="Before / After lab", layout="wide")
    st.title("Monday, 9 am: 10 invoices arrive")
    st.caption("Switch on one Module 3 concept at a time. Before each switch, predict: what changes?")

    st.sidebar.header("Module 3 concepts")
    on = {}
    for key, label, help_text in CONCEPTS:
        on[key] = st.sidebar.toggle(label, value=False, help=help_text)
        st.sidebar.caption(help_text)
    if on["checks"] and not on["validate"]:
        st.sidebar.warning("Business checks need validated, typed data. Turn on validation first.")

    _, before = run(flags({}))
    rows, score = run(on)
    label = "Before: the prototype" if not any(on.values()) else "With the concepts you switched on"
    st.subheader(label)

    c = st.columns(5)
    c[0].metric("Paid correctly", score["paid_right"], score["paid_right"] - before["paid_right"])
    c[1].metric("Wrong payments", score["paid_wrong"], score["paid_wrong"] - before["paid_wrong"], delta_color="inverse")
    c[2].metric("Money paid wrongly", f"${score['money_wrong']:,.0f}",
                f"{score['money_wrong'] - before['money_wrong']:,.0f}", delta_color="inverse")
    c[3].metric("Crashes", score["crashes"], score["crashes"] - before["crashes"], delta_color="inverse")
    c[4].metric("Sent to a person", score["to_person"], score["to_person"] - before["to_person"], delta_color="off")

    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    with st.expander("The whole journey, step by step"):
        table = []
        for name, f in STEPS:
            _, s = run(flags(f))
            table.append({"Step": name, "Paid correctly": s["paid_right"], "Wrong payments": s["paid_wrong"],
                          "Money paid wrongly": f"${s['money_wrong']:,.0f}", "Crashes": s["crashes"],
                          "Sent to a person": s["to_person"]})
        st.dataframe(pd.DataFrame(table), hide_index=True, use_container_width=True)


def _in_streamlit() -> bool:
    try:
        from streamlit.runtime import exists
        return exists()
    except Exception:
        return False


if _in_streamlit():
    streamlit_app()
elif __name__ == "__main__":
    for name, f in STEPS:
        rows, s = run(flags(f))
        print(f"\n== {name}: {s}")
        for r in rows:
            print(f"  {r['Invoice']:10} {r['Result']:13} {r['Verdict']:32} {r['Why'][:70]}")
