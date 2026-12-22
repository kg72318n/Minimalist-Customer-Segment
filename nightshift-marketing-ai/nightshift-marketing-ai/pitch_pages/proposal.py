from datetime import date

import pandas as pd
import streamlit as st

from pitch.agent import template_draft
from pitch.facts import LABEL, LAYERING_GUIDE, minimalist_steps, proposal
from pitch.gaps import find_gaps, sample_findings
from pitch.numbers import inr
from pitch.plays import PLAYS
from pitch.segments import SEGMENTS, SERVED, TARGET
from pitch.views import gaps_chart, profit_chart, segments_chart, sentiment_chart

st.set_page_config(layout="wide")
store, pilot = st.session_state.store, st.session_state.pilot
plan = pilot.plan
viable = bool(pilot.go and pilot.stop and pilot.stop < pilot.go)


def takeaway(text, page, label):
    st.markdown(text)
    st.page_link(page, label=label, icon=":material/arrow_forward:")


st.title("NightShift 30+: a proposal for Minimalist")
st.markdown(f"### :blue[{TARGET.message}]")
st.markdown(f"**In short:** {TARGET.name[0].lower() + TARGET.name[1:].replace(', ', ' ')} can buy the right actives from you but get no "
            f"routine. Test a {inr(plan.price)} night kit with {pilot.customers:,} customers, for at most {inr(pilot.spend_cap)}, before you launch.")

# ---------- part 1 ----------
st.header("Part 1: What we found")
left, right = st.columns(2)
with left, st.container(border=True, height="stretch"):
    st.subheader(":material/groups: Customers")
    segments_chart()
    takeaway(f"**You serve {len(SERVED)} of {len(SEGMENTS)} segments well.** Women 30–42 are the closest win: you already sell what they need.",
             "pitch_pages/customers.py", "See Customers")
with right, st.container(border=True, height="stretch"):
    st.subheader(":material/bar_chart: Reviews and rivals")
    sentiment_chart()
    takeaway("**Most reviews are positive.** Most complaints are about using the serum the wrong way. Deconstruct and Plum already sell "
             "guided routines.", "pitch_pages/dashboard.py", "See Dashboard")

run = st.session_state.get("gap_run")
own_data = bool(run and run.get("source") == "My own file")
gaps = find_gaps(run["reviews"], run["own"]) if own_data else sample_findings()
open_gap = next((g for g in gaps if g.kind == "Open gap"), None)
left, right = st.columns(2)
with left, st.container(border=True, height="stretch"):
    st.subheader(":material/calculate: Numbers")
    profit_chart(plan, height=290)
    takeaway(f"**Reorders decide profit.** The plan makes {inr(plan.profit)} if {pilot.go:.0%} reorder every 8 weeks. Below "
             f"{pilot.stop:.0%}, it loses money." if viable else "**These inputs lose money at the plan’s own target.** Change them on the Numbers page.",
             "pitch_pages/numbers.py", "See Numbers")
with right, st.container(border=True, height="stretch"):
    st.subheader(":material/search_insights: Need Gap Finder")
    gaps_chart(gaps)
    takeaway(f"**Biggest open gap: {open_gap.label.lower()}.** {open_gap.unhappy} of {open_gap.mentions} reviews about it are unhappy, "
             "and no brand compared does it well." if open_gap else "**No open gap found in these reviews.**",
             "pitch_pages/gaps.py", "See Need Gap Finder")
    st.caption("From the reviews you uploaded." if own_data else "Made-up sample reviews of unnamed brands. This shows the method, not a finding about Minimalist.")
st.caption("Profit figures are teaching assumptions. The 200 reviews are practice data.")

# ---------- part 2 ----------
st.header("Part 2: What Minimalist should do")
st.markdown("**Fix the guidance first, test the kit second, and launch only if customers reorder.**")
steps = minimalist_steps()
st.table(pd.DataFrame([{"Action": f"{i}. {s.title}", "Why": s.why, "By": f"Day {s.days}"} for i, s in enumerate(steps, 1)]).set_index("Action"),
         alt="Actions for Minimalist, with the reason and deadline for each")
st.page_link("pitch_pages/campaign.py", label="See the two-week launch campaign", icon=":material/campaign:")
if viable:
    a, b, c = st.columns(3)
    a.success(f"**Go** at {pilot.go:.0%} or more reorders: launch the kit", icon=":material/check_circle:")
    b.warning(f"**Fix** at {pilot.stop:.0%} to {pilot.go:.0%}: run one more cycle", icon=":material/build:")
    c.error(f"**Stop** below {pilot.stop:.0%}: keep only the guide", icon=":material/cancel:")

with st.container(border=True):
    st.subheader("Choose a next step")
    if store.stopped:
        st.info("Minimalist asked us to stop. Outreach is closed.")
    else:
        st.caption("Each choice creates dated actions on the board.")
        choices = (("A: Run the pilot", "approve_pilot"), ("B: Free guide only", "guide_only"), ("C: No", "decline"))
        with st.container(horizontal=True):
            for label, outcome in choices:
                if st.button(label, key=f"pick_{outcome}", type="primary" if outcome == "approve_pilot" else "secondary"):
                    store.record(outcome, f"Chose {label}", f"{template_draft(outcome)}\n\n{LABEL}", date.today())
                    st.session_state.flash = f"Recorded: {PLAYS[outcome].label}."
                    st.switch_page("pitch_pages/board.py")

text = proposal(pilot)
with st.expander("Read the full written proposal"):
    st.markdown(text)
with st.expander("Preview the free layering guide"):
    st.markdown(LAYERING_GUIDE)
with st.container(horizontal=True):
    st.download_button("Download proposal", text, "nightshift-proposal.md", "text/markdown", icon=":material/download:")
    st.download_button("Download layering guide", LAYERING_GUIDE, "layering-guide.md", "text/markdown",
                       icon=":material/download:")
