"""Minimal Streamlit front end. Run the API first, then: streamlit run ui.py"""
from pathlib import Path

import requests
import streamlit as st

SAMPLES = sorted((Path(__file__).parent / "samples").glob("*.txt"))

API = st.sidebar.text_input("API URL", "http://127.0.0.1:8000")
st.title("AP Invoice Extraction")

pick = st.selectbox("Sample invoice", [p.name for p in SAMPLES])
text = st.text_area("Invoice text (OCR output)", Path(SAMPLES[0].parent / pick).read_text(), height=300)

if st.button("Extract", type="primary"):
    with st.spinner("Reading the invoice..."):
        try:
            r = requests.post(f"{API}/invoices/extract", json={"document_id": pick, "text": text}, timeout=60)
        except requests.RequestException as e:
            st.error(f"API unreachable: {e}")
            st.stop()
    if r.status_code != 200:
        st.error(f"HTTP {r.status_code}: the API crashed. (This is what the starter does!)")
        st.code(r.text)
        st.stop()
    res = r.json()
    status = res.get("status")
    if status == "auto_approve":
        st.success("Auto-approved: goes to the next payment run")
    elif status == "needs_review":
        st.warning("Needs review by an AP approver")
    else:
        st.error("Fallback: routed to manual entry")
    for reason in res.get("reasons", []):
        st.write("•", reason)
    inv = res.get("invoice") or {}
    if inv:
        c1, c2, c3 = st.columns(3)
        c1.metric("Vendor", inv.get("vendor_name", "?"))
        c2.metric("Total (USD)", f"${inv.get('total', 0):,.2f}")
        c3.metric("Due", inv.get("due_date", "?"))
        st.dataframe(inv.get("line_items", []))
    if res.get("checks"):
        st.subheader("Checks")
        st.dataframe(res["checks"])
    with st.expander("Raw response"):
        st.json(res)
