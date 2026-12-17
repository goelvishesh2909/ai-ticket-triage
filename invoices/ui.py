"""Ledgerline: the accounts-payable review app (finished front end).

Start the backend first, then from the repo root:
    streamlit run invoices/ui.py

  Production API (invoices/solution):  uvicorn main:app --port 8001
  Prototype API  (invoices/starter):   uvicorn main:app --port 8000   (only for the comparison tab)

This page is only a client. It sends each invoice PDF to the backend as JSON over HTTP and shows the decision
that comes back. It never talks to Gemini and never sees the API key.
"""
import base64
import json
import time
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st

SAMPLES = Path(__file__).parent / "samples" / "pdf"
STORIES = json.loads((SAMPLES / "stories.json").read_text()) if (SAMPLES / "stories.json").exists() else {}

st.set_page_config(page_title="Ledgerline · Invoice inbox", page_icon="🧾", layout="wide", initial_sidebar_state="collapsed")

# ------------------------------------------------------------------ style
st.markdown("""
<style>
#MainMenu, footer, [data-testid="stToolbar"] {visibility: hidden;}
.block-container {padding: 4.2rem 2.4rem 3rem; max-width: 1560px;}
html, body, [class*="css"] {font-family: Inter, -apple-system, "Segoe UI", sans-serif;}
.topbar {position: fixed; top: 0; left: 0; right: 0; height: 56px; background: #0F172A; z-index: 999990;
         display: flex; align-items: center; padding: 0 28px; gap: 28px; color: #CBD5E1; font-size: 14px;}
.topbar .brand {display: flex; align-items: center; gap: 10px; color: #fff; font-weight: 700; font-size: 17px; margin-right: 12px;}
.topbar .mark {width: 28px; height: 28px; border-radius: 7px; background: #D97706; display: flex; align-items: center;
               justify-content: center; font-weight: 800; color: #fff;}
.topbar .nav {padding: 17px 2px; border-bottom: 2px solid transparent;}
.topbar .nav.on {color: #fff; border-color: #D97706;}
.topbar .right {margin-left: auto; display: flex; align-items: center; gap: 14px;}
.topbar .env {font-size: 12px; padding: 4px 10px; border-radius: 999px; background: #1E293B;}
.topbar .avatar {width: 30px; height: 30px; border-radius: 50%; background: #334155; color: #fff; display: flex;
                 align-items: center; justify-content: center; font-size: 12px; font-weight: 700;}
.pagehead h2 {margin: 0; font-size: 26px; color: #0F172A;}
.pagehead p {margin: 2px 0 0; color: #64748B; font-size: 14px;}
.kpi {background: #fff; border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; height: 100%;}
.kpi .l {color: #64748B; font-size: 12.5px; font-weight: 600; text-transform: uppercase; letter-spacing: .04em;}
.kpi .v {font-size: 26px; font-weight: 700; color: #0F172A; margin-top: 4px;}
.kpi .s {color: #64748B; font-size: 13px;}
.sect {font-size: 12px; font-weight: 700; letter-spacing: .08em; color: #64748B; text-transform: uppercase; margin: 2px 0 10px;}
div[role="radiogroup"] {gap: 8px;}
div[role="radiogroup"] > label {background: #fff; border: 1px solid #E2E8F0; border-radius: 12px; padding: 12px 14px !important;
                                margin: 0 !important; width: 100%;}
div[role="radiogroup"] > label:has(input:checked) {border-color: #D97706; box-shadow: 0 0 0 3px #FDE7C7;}
div[role="radiogroup"] > label > div:first-child {display: none;}
div[role="radiogroup"] p {font-size: 14.5px; font-weight: 600; color: #0F172A;}
.banner {border-radius: 14px; padding: 18px 20px; margin-bottom: 14px;}
.banner .t {font-size: 13px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase;}
.banner .h {font-size: 22px; font-weight: 700; margin-top: 6px; color: #0F172A;}
.banner.ok {background: #ECFDF5; border: 1px solid #A7F3D0;} .banner.ok .t {color: #047857;}
.banner.hold {background: #FFFBEB; border: 1px solid #FDE68A;} .banner.hold .t {color: #B45309;}
.banner.man {background: #F1F5F9; border: 1px solid #CBD5E1;} .banner.man .t {color: #475569;}
.banner.err {background: #FEF2F2; border: 1px solid #FECACA;} .banner.err .t {color: #B91C1C;}
.issue {display: flex; gap: 10px; padding: 10px 0 0; margin-top: 10px; border-top: 1px solid #FDE68A; font-size: 14px; color: #1E293B;}
.grid {display: grid; grid-template-columns: 1fr 1fr; gap: 12px 20px; background: #fff; border: 1px solid #E2E8F0;
       border-radius: 14px; padding: 16px 18px; margin-bottom: 14px;}
.grid .k {font-size: 11.5px; color: #64748B; text-transform: uppercase; letter-spacing: .05em;}
.grid .v {font-size: 15px; font-weight: 600; color: #0F172A;}
.checks {background: #fff; border: 1px solid #E2E8F0; border-radius: 14px; padding: 6px 18px; margin-bottom: 14px;}
.check {display: flex; justify-content: space-between; gap: 14px; padding: 9px 0; border-top: 1px solid #F1F5F9; font-size: 13.5px;}
.check:first-child {border-top: none;}
.check .n {font-weight: 600; white-space: nowrap;}
.check .d {color: #64748B; text-align: right;}
.pass {color: #047857;} .fail {color: #B91C1C;}
.audit {color: #64748B; font-size: 12.5px; margin: 8px 0;}
.empty {background: #fff; border: 1px dashed #CBD5E1; border-radius: 14px; padding: 40px 28px; text-align: center; color: #64748B;}
.flow {display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; margin: 4px 0 14px;}
.flow .n {background: #F1F5F9; border-radius: 8px; padding: 6px 10px; font-weight: 600; color: #0F172A;}
.flow .a {color: #D97706; font-weight: 700;}
.story {font-size: 13px; color: #475569; background: #fff; border: 1px solid #E2E8F0; border-radius: 10px; padding: 10px 12px; margin-top: 10px;}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ backend calls
with st.sidebar:
    st.markdown("### Connections")
    PROD = st.text_input("Production API", "http://127.0.0.1:8001")
    PROTO = st.text_input("Prototype API", "http://127.0.0.1:8000")
    st.caption("Which model runs (real Gemini or the offline fake) is set on the backend, in .env.")


@st.cache_data(ttl=5, show_spinner=False)
def health(api: str) -> dict | None:
    try:
        r = requests.get(f"{api}/health", timeout=1.5)
        return r.json() if r.ok else None
    except requests.RequestException:
        return None


def call(api: str, doc_id: str, pdf: bytes) -> dict:
    """POST one invoice to the backend. Never raises: returns what happened, for the screen and for 'Under the hood'."""
    payload = {"document_id": doc_id, "pdf_base64": base64.b64encode(pdf).decode()}
    t0 = time.time()
    out = {"url": f"{api}/invoices/extract", "doc": doc_id, "bytes": len(pdf), "at": datetime.now().strftime("%H:%M:%S")}
    try:
        r = requests.post(out["url"], json=payload, timeout=120)
    except requests.RequestException as e:
        return out | {"error": f"Can't reach the service at {api}.", "detail": type(e).__name__, "ms": int((time.time() - t0) * 1000)}
    out |= {"http": r.status_code, "ms": int((time.time() - t0) * 1000)}
    if r.status_code != 200:
        return out | {"error": f"The service failed (HTTP {r.status_code}).", "detail": r.text[:1500]}
    return out | {"body": r.json()}


# ------------------------------------------------------------------ the queue
if "queue" not in st.session_state:
    st.session_state.queue = []
    for pdf in sorted(SAMPLES.glob("*.pdf")):
        meta = json.loads(pdf.with_suffix(".json").read_text())
        st.session_state.queue.append({"id": pdf.name, "pdf": pdf.read_bytes(), "png": str(pdf.with_suffix(".png")),
                                       "vendor": meta["vendor_name"], "number": meta["invoice_number"],
                                       "amount": meta["total"], "story": STORIES.get(pdf.stem, "")})
    st.session_state.results = {}
Q, R = st.session_state.queue, st.session_state.results

PLAIN = {"line_math": "Line maths", "subtotal_matches_lines": "Subtotal matches lines", "total_matches": "Total adds up",
         "dates_valid": "Dates make sense", "known_vendor": "Known vendor", "not_duplicate": "Not already paid",
         "po_match": "Matches purchase order"}
ISSUE = {"total_matches": "Total doesn't add up", "subtotal_matches_lines": "Subtotal doesn't match the lines",
         "line_math": "A line doesn't add up", "dates_valid": "Dates don't make sense", "known_vendor": "Vendor not in our records",
         "not_duplicate": "Already paid", "po_match": "Doesn't match the purchase order"}


def state_of(item: dict) -> tuple[str, str]:
    res = R.get(item["id"])
    if not res:
        return "New", "○"
    if "error" in res:
        return "Error", "✕"
    return {"auto_approve": ("Ready to pay", "✅"), "needs_review": ("On hold", "🟠"),
            "fallback": ("Manual entry", "↻")}[res["body"]["status"]]


def money(x) -> str:
    return f"${x:,.2f}" if isinstance(x, (int, float)) else "—"


def friendly(reason: str) -> str:
    r = reason.replace("failed check: ", "")
    name, _, detail = r.partition(" (")
    return f"<b>{ISSUE[name]}</b> · {detail.rstrip(')')}" if name in ISSUE else r[:1].upper() + r[1:]


# ------------------------------------------------------------------ top bar
h = health(PROD)
model = "offline fake model" if h and h.get("fake_llm", "off") != "off" else "Gemini"
st.markdown(f"""<div class="topbar"><div class="brand"><div class="mark">L</div>Ledgerline</div>
<span class="nav on">Invoices</span><span class="nav">Approvals</span><span class="nav">Vendors</span><span class="nav">Payments</span>
<div class="right"><span class="env">{"● Connected · " + model if h else "○ Backend offline"}</span>
<span>Maya Ross · AP Specialist</span><div class="avatar">MR</div></div></div>""", unsafe_allow_html=True)

inbox_tab, compare_tab, how_tab = st.tabs(["Invoice inbox", "Prototype vs production", "How it works"])


def decision_panel(res: dict, compact: bool = False) -> None:
    if "error" in res:
        st.markdown(f'<div class="banner err"><div class="t">✕ Service error</div><div class="h">{res["error"]}</div>'
                    f'<div class="audit">An AP clerk should never see this. A production backend answers safely instead.</div></div>',
                    unsafe_allow_html=True)
        return
    b = res["body"]
    inv = b.get("invoice") or {}
    status = b["status"]
    vendor = inv.get("vendor_name", "the vendor")
    if status == "auto_approve":
        cls, tag, head = "ok", "✓ Ready to pay", f"Pay {money(inv.get('total'))} to {vendor} by {inv.get('due_date')}"
    elif status == "needs_review":
        n = len(b.get("reasons", []))
        cls, tag, head = "hold", "● On hold · needs review", f"Hold {money(inv.get('total'))}: {n} issue{'s' if n != 1 else ''} found"
    else:
        cls, tag, head = "man", "↻ Manual entry", "AI couldn't read this one reliably. Please key it in."
    issues = "".join(f'<div class="issue">⚠️<div>{friendly(r)}</div></div>' for r in b.get("reasons", [])) if status != "auto_approve" else ""
    st.markdown(f'<div class="banner {cls}"><div class="t">{tag}</div><div class="h">{head}</div>{issues}</div>', unsafe_allow_html=True)
    if compact or not inv:
        return
    fields = [("Vendor", vendor), ("EIN", inv.get("vendor_ein") or "—"), ("Invoice #", inv.get("invoice_number")),
              ("PO #", inv.get("po_number") or "none"), ("Invoice date", inv.get("invoice_date")), ("Due date", inv.get("due_date")),
              ("Subtotal", money(inv.get("subtotal"))), ("Total", money(inv.get("total")))]
    st.markdown('<div class="grid">' + "".join(f'<div><div class="k">{k}</div><div class="v">{v}</div></div>' for k, v in fields)
                + "</div>", unsafe_allow_html=True)
    st.dataframe([{"Item": li["description"], "Qty": li["quantity"], "Unit": money(li["unit_price"]), "Amount": money(li["amount"])}
                  for li in inv.get("line_items", [])], hide_index=True, use_container_width=True)
    if b.get("checks"):
        st.markdown('<div class="sect" style="margin-top:6px">Checks against our records</div><div class="checks">' + "".join(
            f'<div class="check"><span class="n {"pass" if c["passed"] else "fail"}">{"✓" if c["passed"] else "✕"} '
            f'{PLAIN.get(c["name"], c["name"])}</span><span class="d">{c["detail"]}</span></div>' for c in b["checks"])
            + "</div>", unsafe_allow_html=True)


def under_the_hood(res: dict) -> None:
    with st.expander("🔧 Under the hood: what this screen sent to the backend, and what came back"):
        st.markdown('<div class="flow"><span class="n">This page (Streamlit)</span><span class="a">→ POST JSON →</span>'
                    '<span class="n">FastAPI backend</span><span class="a">→ PDF →</span><span class="n">Gemini</span>'
                    '<span class="a">→ validate + check →</span><span class="n">JSON decision</span><span class="a">→</span>'
                    '<span class="n">this page</span></div>', unsafe_allow_html=True)
        a, b = st.columns(2)
        with a:
            st.markdown(f"**Request** · `POST {res['url']}`")
            st.code(json.dumps({"document_id": res["doc"], "pdf_base64": f"<{res['bytes']:,} bytes of PDF, base64-encoded>"}, indent=2),
                    language="json")
            st.code('requests.post(url, json=payload, timeout=120)', language="python")
        with b:
            st.markdown(f"**Response** · HTTP `{res.get('http', '—')}` · {res['ms']:,} ms")
            body = res.get("body")
            st.code(json.dumps(body, indent=2)[:4000] if body else res.get("detail", ""), language="json" if body else "text")


with inbox_tab:
    st.markdown('<div class="pagehead"><h2>Invoice inbox</h2><p>Meridian Home Goods Inc. · Accounts payable · '
                'AI reads each invoice; our rules decide what gets paid.</p></div>', unsafe_allow_html=True)
    st.write("")

    done = [R[i["id"]]["body"] for i in Q if i["id"] in R and "body" in R[i["id"]]]
    ready = [d for d in done if d["status"] == "auto_approve"]
    hold = [d for d in done if d["status"] == "needs_review"]
    man = [d for d in done if d["status"] == "fallback"]

    def tot(ds):
        return sum((d.get("invoice") or {}).get("total") or 0 for d in ds)

    k = st.columns(4)
    for col, (label, value, sub) in zip(k, [("In inbox", len(Q), f"{len(Q) - len(done)} not processed yet"),
                                            ("Ready to pay", money(tot(ready)), f"{len(ready)} invoice(s)"),
                                            ("On hold", money(tot(hold)), f"{len(hold)} need a person"),
                                            ("Manual entry", len(man), "AI unavailable")]):
        col.markdown(f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>',
                     unsafe_allow_html=True)
    st.write("")

    left, mid, right = st.columns([3.1, 4.2, 4.7], gap="medium")
    with left:
        st.markdown('<div class="sect">Queue</div>', unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        run_all = b1.button("Process all", type="primary", use_container_width=True)
        if b2.button("Reset", use_container_width=True):
            R.clear()
            st.rerun()
        labels = [f"{state_of(i)[1]}  {i['vendor']}" for i in Q]
        caps = [f"{i['number']} · {money(i['amount'])} · {state_of(i)[0]}" for i in Q]
        idx = st.radio("Queue", range(len(Q)), format_func=lambda n: labels[n], captions=caps, label_visibility="collapsed")
        with st.expander("Upload your own invoice (PDF)"):
            up = st.file_uploader("PDF", type=["pdf"], label_visibility="collapsed")
            if up and not any(i["id"] == up.name for i in Q):
                Q.append({"id": up.name, "pdf": up.getvalue(), "png": None, "vendor": up.name, "number": "uploaded",
                          "amount": None, "story": "Your own invoice."})
                st.rerun()
    item = Q[idx]

    if run_all:
        with st.status("Processing the inbox...", expanded=True) as s:
            for i in Q:
                s.write(f"Reading {i['vendor']} · {i['number']}")
                R[i["id"]] = call(PROD, i["id"], i["pdf"])
            s.update(label="Inbox processed", state="complete", expanded=False)
        st.rerun()

    with mid:
        st.markdown('<div class="sect">Document</div>', unsafe_allow_html=True)
        with st.container(border=True):
            if item["png"] and Path(item["png"]).exists():
                st.image(item["png"], use_container_width=True)
            else:
                st.markdown('<div class="empty">📄 No preview for uploads.<br>The PDF goes to the backend as-is.</div>',
                            unsafe_allow_html=True)
            st.download_button("Download PDF", item["pdf"], file_name=item["id"], mime="application/pdf", use_container_width=True)
        if item["story"]:
            st.markdown(f'<div class="story">📌 {item["story"]}</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="sect">Decision</div>', unsafe_allow_html=True)
        res = R.get(item["id"])
        if st.button("Read with AI" if not res else "Read again", type="primary" if not res else "secondary",
                     use_container_width=True, key=f"read-{item['id']}"):
            with st.spinner("Reading the invoice and checking it against our records..."):
                R[item["id"]] = call(PROD, item["id"], item["pdf"])
            st.rerun()
        if res:
            decision_panel(res)
            if "body" in res:
                status = res["body"]["status"]
                a, b, c = st.columns(3)
                if a.button("Approve payment", disabled=status != "auto_approve", use_container_width=True, key=f"ap-{item['id']}"):
                    st.toast("Scheduled for Friday's payment run (demo: nothing is paid).", icon="✅")
                if b.button("Send to approver", disabled=status == "auto_approve", use_container_width=True, key=f"sa-{item['id']}"):
                    st.toast("Sent to the AP manager with the issues attached (demo).", icon="📨")
                if c.button("Reject", use_container_width=True, key=f"rj-{item['id']}"):
                    st.toast("Rejected and returned to the vendor (demo).", icon="↩️")
                bd = res["body"]
                audit = [f"Processed {res['at']}", bd.get("model"), f"{bd.get('attempts')} attempt(s)" if bd.get("attempts") else None,
                         f"{res['ms'] / 1000:.1f}s", bd.get("prompt_version")]
                st.markdown(f'<div class="audit">🕘 {" · ".join(x for x in audit if x)}</div>', unsafe_allow_html=True)
            under_the_hood(res)
        else:
            st.markdown('<div class="empty"><b>Not processed yet</b><br><br>Click <b>Read with AI</b>. The backend sends the PDF '
                        'to Gemini, validates what comes back, and checks it against our vendors, purchase orders and '
                        'payment history before deciding.</div>', unsafe_allow_html=True)

with compare_tab:
    st.markdown('<div class="pagehead"><h2>Prototype vs production</h2><p>Same invoice, same model. '
                'The only difference is the code around the model.</p></div>', unsafe_allow_html=True)
    st.write("")
    c1, c2 = st.columns([3, 1])
    pick = c1.selectbox("Invoice", range(len(Q)), format_func=lambda n: f"{Q[n]['vendor']} · {Q[n]['number']} · {money(Q[n]['amount'])}",
                        label_visibility="collapsed")
    if c2.button("Run on both", type="primary", use_container_width=True):
        with st.spinner("Calling both backends..."):
            st.session_state.cmp = (pick, call(PROTO, Q[pick]["id"], Q[pick]["pdf"]), call(PROD, Q[pick]["id"], Q[pick]["pdf"]))
    got = st.session_state.get("cmp")
    if got and got[0] == pick:
        st.markdown(f'<div class="story">📌 {Q[pick]["story"]}</div>', unsafe_allow_html=True)
        st.write("")
        l, r = st.columns(2, gap="large")
        with l:
            st.markdown('<div class="sect">Before · the prototype</div>', unsafe_allow_html=True)
            decision_panel(got[1], compact=True)
        with r:
            st.markdown('<div class="sect">After · production-ready</div>', unsafe_allow_html=True)
            decision_panel(got[2], compact=True)

with how_tab:
    st.markdown('<div class="pagehead"><h2>How it works</h2><p>Three pieces, talking over HTTP.</p></div>', unsafe_allow_html=True)
    st.write("")
    a, b, c = st.columns(3)
    a.markdown('<div class="kpi"><div class="l">1 · Front end</div><div class="v">Streamlit</div><div class="s">This page. Sends the PDF '
               'and shows the decision. Holds no keys and no rules.</div></div>', unsafe_allow_html=True)
    b.markdown('<div class="kpi"><div class="l">2 · Backend</div><div class="v">FastAPI</div><div class="s">POST /invoices/extract. '
               'Calls the model, validates the JSON, runs business checks, decides, logs.</div></div>', unsafe_allow_html=True)
    c.markdown('<div class="kpi"><div class="l">3 · Model</div><div class="v">Gemini</div><div class="s">Reads the PDF and returns '
               'structured JSON. Knows nothing about our vendors or rules.</div></div>', unsafe_allow_html=True)
    st.write("")
    st.markdown("**The rules the backend applies** (in `invoices/solution/checks.py`): line maths, subtotal, total, dates, known vendor, "
                "not already paid, matches the purchase order, under the $25,000 approval limit, model confidence at least 0.7. "
                "Any failure means a person decides.")
