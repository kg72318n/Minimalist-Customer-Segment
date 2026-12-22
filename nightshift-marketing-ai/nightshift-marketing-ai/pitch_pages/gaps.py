from datetime import date

import pandas as pd
import streamlit as st

from pitch.gaps import NEEDS, SAMPLE, advise, agreement, find_gaps, load_csv, tag
from pitch.views import gaps_chart

st.set_page_config(layout="wide")
store = st.session_state.store
st.title("Need Gap Finder")
st.markdown("Finds what customers want and **no brand serves well**. AI reads the reviews, code does the counting, and you decide.")

# ---------- 1. reviews ----------
source = st.segmented_control("Reviews to use", ["Sample", "My own file"], default="Sample", required=True)
content = None
if source == "Sample":
    content = SAMPLE.read_text(encoding="utf-8")
    st.caption("36 made-up reviews for three unnamed brands, written to show how the tool works. They prove nothing about real brands.")
else:
    st.markdown("Upload a CSV with two columns, **brand** and **review**. Aim for about 200 reviews per brand.")
    st.download_button("Download a blank template", "brand,review\n", "reviews-template.csv", "text/csv", icon=":material/download:")
    upload = st.file_uploader("Reviews file", type="csv", max_upload_size=5)
    st.caption("Review text is sent to Groq, the AI service. Emails and phone numbers are removed first. Leave out customer names.")
    if upload:
        try:
            content = upload.getvalue().decode("utf-8")
        except UnicodeDecodeError:
            st.error("This file is not saved as UTF-8. In Excel, use Save As and pick “CSV UTF-8”.")
if content is None:
    st.stop()
try:
    reviews, notes = load_csv(content)
except ValueError as exc:
    st.error(str(exc))
    st.stop()
for note in notes:
    st.warning(note)
brands = list(dict.fromkeys(r.brand for r in reviews))
own = st.selectbox("Which brand is yours?", brands)
if len(brands) < 2:
    st.warning("Add at least one rival. With a single brand the tool cannot tell an open gap from your own problem.")

if st.button(f"Read {len(reviews)} reviews", type="primary", icon=":material/search:"):
    agent = st.session_state.get_agent()
    bar = st.progress(0.0, "Reading reviews...")
    tag(reviews, agent.llm, lambda share: bar.progress(share, "Reading reviews..."))
    bar.empty()
    st.session_state.gap_run = {"content": content, "reviews": reviews, "advice": {}, "own": own, "source": source, "id": st.session_state.get("gap_id", 0) + 1}
    st.session_state.gap_id = st.session_state.gap_run["id"]

run = st.session_state.get("gap_run")
if run and run["content"] == content:
    reviews = run["reviews"]
    run["own"], run["source"] = own, source  # the Proposal page summarises this run
    gaps = find_gaps(reviews, own)
    by_ai = sum(r.via == "AI" for r in reviews)
    if by_ai < len(reviews):
        st.warning(f"The AI tagged {by_ai} of {len(reviews)} reviews. Simple keyword rules tagged the rest, which is less accurate.")

    # ---------- 2. gaps ----------
    st.header("What the reviews show")
    left, right = st.columns([3, 2])
    with left:
        real = [g for g in gaps if g.kind == "Open gap"]
        gaps_chart(gaps)
        st.caption("Blue marks an open gap: customers are unhappy with every brand compared.")
    with right:
        with st.container(border=True):
            if real:
                st.badge("Biggest open gap", icon=":material/lightbulb:", color="blue")
                st.subheader(real[0].label)
                st.write(f"{real[0].unhappy} of {real[0].mentions} reviews about this are unhappy. {real[0].meaning}")
            else:
                st.subheader("No open gap found")
                st.write("No need is badly served by every brand in this set. Look at the other findings below.")
    st.table(pd.DataFrame([{"Need": g.label, "Finding": g.kind,
                            **{b: "–" if b not in g.by_brand else f"{g.by_brand[b][0]} of {g.by_brand[b][1]} unhappy" for b in brands}}
                           for g in gaps]).set_index("Need"), alt="Unhappy reviews by need and brand")

    # ---------- 3. recommendation ----------
    options = [g for g in gaps if g.kind in ("Open gap", "Fix at home", "Rival weakness", "Rival problem")]
    if options:
        st.header("Recommendation")
        labels = {g.need: f"{g.label} ({g.kind.lower()})" for g in options}
        need = st.selectbox("Finding", list(labels), format_func=labels.get)
        gap = next(g for g in options if g.need == need)
        key = (need, own)
        if key not in run["advice"]:
            with st.spinner("Writing the recommendation. This can take up to a minute if the AI service is busy..."):
                run["advice"][key] = advise(gap, reviews, own, st.session_state.get_agent().llm)
        advice = run["advice"][key]
        with st.container(border=True):
            st.markdown(f"### :blue[{advice.insight}]")
            left, right = st.columns(2)
            left.markdown(f"**Do this**  \n{advice.action}")
            right.markdown(f"**Measure this**  \n{advice.metric}")
            st.markdown("**In customers’ words**")
            for r in advice.quotes:
                st.text(f"“{r.text}” – {r.brand}")
            st.caption("Quotes are copied word for word from the reviews. "
                       + ("Text written by AI; figures checked by code." if advice.via == "AI" else "Standard text; the AI was not used."))
            if advice.via != "AI" and st.button("Try the AI again", icon=":material/refresh:"):
                del run["advice"][key]
                st.rerun()
            with st.container(horizontal=True):
                for label, decision in (("Approve", "Approved"), ("Reject", "Rejected")):
                    if st.button(label, type="primary" if decision == "Approved" else "secondary", key=f"{decision}_{run['id']}_{need}"):
                        store.decide_gap(date.today(), f"{gap.label} ({source.lower()} data)", advice.action, advice.metric, decision)
                        st.toast(f"{decision}: {gap.label}")

    # ---------- 4. accuracy ----------
    st.header("Can you trust the tags?")
    match = agreement(reviews)
    if match:
        st.metric("AI need tags that match our hand labels", f"{match[0]} of {match[1]}", border=True)
    with st.expander("Check the tags yourself"):
        step = max(1, len(reviews) // 20)
        sample = reviews[::step][:20]
        names = {k: v[0] for k, v in NEEDS.items()}
        checked = st.data_editor(
            pd.DataFrame([{"Review": r.text, "AI tag": names[r.need], "Feeling": r.sentiment, "Your tag": None} for r in sample]),
            column_config={"Your tag": st.column_config.SelectboxColumn(options=list(names.values())),
                           "Review": st.column_config.TextColumn(width="large")},
            disabled=["Review", "AI tag", "Feeling"], hide_index=True, key=f"check_{run['id']}")
        done = checked[checked["Your tag"].notna()]
        if len(done):
            same = int((done["Your tag"] == done["AI tag"]).sum())
            st.write(f"You agree with {same} of {len(done)} tags ({same / len(done):.0%}).")
        st.caption("Fill in “Your tag” for each row. For real decisions, check at least 100 reviews.")

# ---------- 5. decisions ----------
decisions = store.gap_decisions()
if decisions:
    st.header("Decisions and results")
    frame = pd.DataFrame(decisions)[["id", "day", "gap", "action", "metric", "decision", "result"]]
    changed = st.data_editor(frame, hide_index=True, key="gap_results", disabled=["id", "day", "gap", "action", "metric", "decision"],
                             column_config={"id": None, "day": "Date", "gap": "Finding", "action": "Action", "metric": "Measure",
                                            "decision": "Decision", "result": "Result (type here)"})
    for old, new in zip(decisions, changed.to_dict("records")):
        if (new["result"] or "") != old["result"]:
            store.gap_result(old["id"], new["result"] or "")
    st.caption("Record what happened, so the next recommendation can be judged against real results.")
