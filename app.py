"""© 2026 Dinesan Salimkumar."""
import os
import streamlit as st
from dotenv import load_dotenv
from intake import process, sample

load_dotenv()
st.set_page_config(page_title="Motor claims intake", layout="wide")
st.title("Motor claims intake")
st.caption("First notice of loss · Fictional reports only · Handler review required")
state = st.session_state
state.setdefault("queue", [])
state.setdefault("epoch", 0)
if st.sidebar.button("Clear session drafts and recording"):
    state.queue = []
    state.epoch += 1
    st.rerun()

left, right = st.columns([2, 3])
with left:
    st.subheader("1 · Prepare a draft")
    mode = st.radio("Input", ["Offline example", "Voice with Gemini"])
    report = None
    if mode == "Offline example":
        st.write(sample()["native_transcript"])
        st.caption("This example leaves vehicle condition unanswered.")
        if st.button("Load fictional report"):
            report = sample()
    else:
        st.warning("Submitting sends audio and transcript to Google Gemini. Use invented details only.")
        key, model = os.getenv("GEMINI_API_KEY"), os.getenv("GEMINI_MODEL")
        if not key or not model:
            st.info("Set GEMINI_API_KEY and GEMINI_MODEL in .env and restart.")
        else:
            audio = st.audio_input("Record a short fictional incident", key=f"clip{state.epoch}")
            if st.button("Submit to Gemini", disabled=audio is None):
                try:
                    with st.spinner("Preparing draft…"):
                        report = process(audio.getvalue(), key, model)
                except Exception:
                    st.error("No draft added. Check the model, API access and audio (maximum 5 MB).")
    if report:
        state.queue = [report] + state.queue[:19]

with right:
    st.subheader("2 · Review the latest draft")
    if state.queue:
        row = state.queue[0]
        st.metric("Suggested priority", row["priority"])
        st.text(row["english_translation"])
        if row["injuries_reported"] == "unknown":
            st.warning("Ask whether anyone was injured.")
        if row["vehicle_undrivable"] == "unknown":
            st.warning("Ask whether the vehicle can be driven.")
        st.json(row)
    else:
        st.info("Load an example or submit a fictional recording.")
st.subheader("Session queue")
st.caption("Latest 20 drafts · No claims are filed or dispatched.")
if state.queue:
    st.dataframe(state.queue, hide_index=True)
st.caption("© 2026 Dinesan Salimkumar")
