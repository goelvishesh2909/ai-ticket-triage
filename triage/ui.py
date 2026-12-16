"""Minimal Streamlit front end. Run the API first, then: streamlit run ui.py"""
import requests
import streamlit as st

API = st.sidebar.text_input("API URL", "http://127.0.0.1:8000")
st.title("🎫 AI Ticket Triage")

tier = st.selectbox("Customer tier", ["standard", "premium", "enterprise"], index=2)
text = st.text_area("Ticket", "Our payment run failed twice today and 40 vendors were not paid. Fix it NOW.")

if st.button("Triage", type="primary"):
    with st.spinner("Asking the model..."):
        try:
            r = requests.post(f"{API}/triage", json={"ticket_id": "UI-1", "text": text, "customer_tier": tier},
                              timeout=30)
        except requests.RequestException as e:
            st.error(f"API unreachable: {e}")
            st.stop()
    if r.status_code != 200:
        st.error(f"HTTP {r.status_code}: the API crashed. (This is what the starter does!)")
        st.code(r.text)
        st.stop()
    res = r.json()
    if res.get("needs_human_review"):
        st.warning("Routed to a human for review")
    c1, c2, c3 = st.columns(3)
    c1.metric("Priority", str(res.get("priority", "?")).upper())
    c2.metric("Category", res.get("category", "?"))
    c3.metric("Confidence", res.get("confidence", "?"))
    st.write("**Summary:**", res.get("summary"))
    st.text_area("Suggested reply", res.get("suggested_reply", ""), height=120)
    with st.expander("Raw response"):
        st.json(res)
