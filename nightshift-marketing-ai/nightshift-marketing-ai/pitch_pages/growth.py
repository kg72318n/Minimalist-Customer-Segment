import pandas as pd
import streamlit as st

from pitch.charts import BLUE, GRAY, bars
from pitch.growth import (DATA, METRICS, MODELS, STEPS, levers, opportunities, price_rise_cushion, score)
from pitch.numbers import inr

st.set_page_config(layout="wide")
pilot = st.session_state.pilot
plan = pilot.plan
items = {o.name: o for o in opportunities(pilot)}

st.title("Where should Minimalist grow next?")
st.caption("Six opportunities, ranked. Business figures are teaching assumptions; reviews and A/B results are practice data.")
answer = st.container()  # filled once the scores are known

with st.expander("Change the impact and effort scores"):
    edited = st.data_editor(
        pd.DataFrame([{"Opportunity": o.name, "Impact": o.impact, "Effort": o.effort} for o in items.values()]),
        column_config={c: st.column_config.NumberColumn(min_value=1, max_value=5, step=1, required=True)
                       for c in ("Impact", "Effort")},
        disabled=["Opportunity"], hide_index=True, key="scores")
    st.caption("1 is low, 5 is high. These are our judgements. Evidence is not editable: it is counted from the sources "
               "(public fact 2 points, practice data or assumption 1 point, maximum 5).")
ranked = sorted(((r["Opportunity"], score(r["Impact"], items[r["Opportunity"]].evidence_points, r["Effort"]))
                 for r in edited.to_dict("records")), key=lambda r: -r[1])
best = items[ranked[0][0]]

with answer, st.container(border=True):
    st.badge("Do this first", icon=":material/flag:", color="green")
    st.header(best.name)
    st.markdown(f"### :blue[{best.insight}]")
    st.markdown(f"**Next step:** {best.action}")

left, right = st.columns([3, 2])
with left:
    bars(ranked, "Opportunity", "Score", "Priority score", "Opportunities ranked by priority score",
         colors={name: BLUE if i == 0 else GRAY for i, (name, _) in enumerate(ranked)}, text=lambda v: f"{v:g}")
    st.caption("Score = impact × evidence ÷ effort. A cheap, well-supported step can outrank a bigger, riskier one.")
with right, st.container(border=True):
    st.markdown("**How to read this**")
    st.markdown("Start at the top, but do not stop there. The guide and the reorder work are cheap, and they test the same "
                "idea the kit depends on: customers buy more when they know what to do.")

st.header("Why each one is on the list")
picked = st.selectbox("Opportunity", [name for name, _ in ranked], format_func=lambda n: f"{items[n].type}: {n}")
o = items[picked]
flow = (("Data to connect", o.connects), ("Insight", o.insight), ("Action", o.action), ("Measure", o.metric))
for col, (label, text) in zip(st.columns(4), flow):
    with col, st.container(border=True, height="stretch"):
        st.markdown(f"#### {label}")
        st.write(text)
st.markdown("**Evidence**\n\n" + "\n".join(f"- **{kind}:** {text}" for kind, text in o.evidence))

st.header("What moves profit most")
moves = levers(plan)
left, right = st.columns([3, 2])
with left:
    bars([(name, gain / 1e7) for name, gain in moves], "Lever", "Extra profit (₹ cr)",
         "Extra year-1 profit from a 10% improvement", "Profit gained from a 10% improvement in each input",
         text=lambda v: f"₹{v:.1f} cr")
    st.caption(f"Compared with {inr(plan.profit)} today. Each bar changes one input and holds the rest still.")
with right, st.container(border=True):
    st.markdown("**What it means**")
    st.markdown(f"{moves[0][0]} adds the most, {inr(moves[0][1])}, if everything else holds.")
    cushion = price_rise_cushion(plan)
    if cushion:
        st.markdown(f"A 10% price rise still pays off unless it loses more than **{cushion:.0%}** of customers. "
                    "That makes a price test worth running.")
    st.markdown("Finding more customers adds less than getting the ones you have to buy again.")

st.header("The system behind it")
tabs = st.tabs(["Data to collect", "Metrics that matter", "AI to build", "How Mark delivers"])
for tab, rows, columns in zip(tabs, (DATA, METRICS, MODELS), (
        ("Data", "Where from", "What it unlocks"), ("Metric", "Why it matters"), ("System", "What it does", "When"))):
    tab.table(pd.DataFrame(rows, columns=columns).set_index(columns[0]), alt=columns[0])
for col, (when, title, text) in zip(tabs[3].columns(len(STEPS)), STEPS):
    with col, st.container(border=True, height="stretch"):
        st.caption(when)
        st.markdown(f"#### {title}")
        st.write(text)
