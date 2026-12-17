"""YOUR front end. Build it step by step; each TODO is a few lines.

Run the production API first (invoices/solution: uvicorn main:app --port 8001), then from the repo root:
    streamlit run invoices/ui_starter.py

Streamlit reruns this whole file every time you click something. That's all you need to know to start.
Docs: https://docs.streamlit.io  ·  Stuck? Compare with invoices/ui.py (the finished version).
"""
from pathlib import Path

import requests
import streamlit as st

API = "http://127.0.0.1:8001"
SAMPLES = sorted((Path(__file__).parent / "samples").glob("*.txt"))

st.title("🧾 My invoice reader")

# TODO 1: let the user pick a sample invoice and edit its text.
#   Hint: st.selectbox("Sample", [p.name for p in SAMPLES]) returns the chosen file name.
#         Read it with (SAMPLES[0].parent / name).read_text(), and show it in st.text_area(...).
text = ""

if st.button("Extract", type="primary"):
    # TODO 2: send the invoice to the API.
    #   POST to f"{API}/invoices/extract" with json={"document_id": "demo", "text": text}.
    #   Use requests.post(..., timeout=90). Wrap it in try/except requests.RequestException
    #   and show st.error("API not reachable") if it fails. (Same idea as the backend: never crash.)
    res = {}

    # TODO 3: if the HTTP status isn't 200, show st.error with the status code and stop (st.stop()).

    # TODO 4: show the decision clearly. res["status"] is one of:
    #   "auto_approve" -> st.success(...)   "needs_review" -> st.warning(...)   "fallback" -> st.error(...)
    #   Then list every reason in res["reasons"] with st.write("•", reason).

    # TODO 5: show the extracted invoice: vendor, total and due date with st.metric in three st.columns,
    #   and res["invoice"]["line_items"] with st.dataframe.

    # TODO 6 (stretch): show res["checks"] as a table with ✅ / ❌, and the model, attempts and latency.

    st.json(res)  # delete this once TODO 4 and 5 work
