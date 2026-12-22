from datetime import date

import streamlit as st

from pitch.plays import PLAYS

store = st.session_state.store
st.title("Handle a reply")
st.caption("Paste what Minimalist said. The agent reads it, drafts an answer and lines up the actions. It never sends anything.")

if store.stopped:
    st.info("Minimalist asked us to stop. Outreach is closed.")
    st.stop()

SAMPLES = {
    "Cost": "Interesting, but our real CAC is ₹1,100. Does this still make money?",
    "Safety": "Our buyers are 30–42. What happens if someone uses this while pregnant?",
    "Not now": "We like it, but the team is busy with a sunscreen launch until next quarter.",
    "No": "Thanks, but we don't want to do kits.",
}
picked = st.pills("Try an example", list(SAMPLES))
with st.form("reply"):
    text = st.text_area("Minimalist's reply", SAMPLES.get(picked, ""), height=120, max_chars=4000)
    go = st.form_submit_button("Read and draft", type="primary")
if go and text.strip():
    agent = st.session_state.get_agent()
    with st.spinner("Reading the reply and drafting an answer..."):
        st.session_state.analysis = (text.strip(), agent.handle(text.strip(), st.session_state.plan))
    st.session_state.analysis_id = st.session_state.get("analysis_id", 0) + 1
elif go:
    st.warning("Paste a reply first.")

if "analysis" in st.session_state:
    said, result = st.session_state.analysis
    uid = st.session_state.analysis_id
    st.subheader("What it means")
    st.write(result.reason)
    keys = list(PLAYS)
    outcome = st.selectbox("Outcome (change it if the agent got it wrong)", keys, keys.index(result.outcome),
                           format_func=lambda k: PLAYS[k].label, key=f"outcome_{uid}")
    if outcome != result.outcome:
        if st.button("Redraft for this outcome"):
            with st.spinner("Redrafting..."):
                result.draft = st.session_state.get_agent().draft(said, outcome, st.session_state.plan, result.trace)
            result.outcome = outcome
            st.session_state.analysis_id += 1
            st.rerun()
        st.caption("The draft below was written for the earlier outcome.")
    draft = st.text_area("Draft answer (edit, then copy)", result.draft, height=260, key=f"draft_{uid}")
    st.caption("Figures are checked automatically. Read the wording yourself before you send it.")
    st.markdown("**Actions this creates**")
    st.markdown("\n".join(f"- **{s.owner}**, day {s.days}: {s.title}" for s in PLAYS[outcome].steps))
    if st.button("Save and create actions", type="primary"):
        store.record(outcome, said, draft, date.today())
        del st.session_state.analysis
        st.session_state.flash = f"Recorded: {PLAYS[outcome].label}."
        st.switch_page("pitch_pages/board.py")
    with st.expander("Agent steps"):
        st.code("\n".join(result.trace), language=None)
