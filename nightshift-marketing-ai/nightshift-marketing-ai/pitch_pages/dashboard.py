import altair as alt
import pandas as pd
import streamlit as st

from pitch.charts import BLUE, GRAY, bars
from pitch.facts import AB_TESTS
from pitch.insights import (AB_COPY, HAND_CHECK, PRAISE, REVIEWS, RIVALS, SENTIMENT, THREAT, ab_result, pct,
                            price_rows, price_text, reorder_text)
from pitch.numbers import inr
from pitch.views import sentiment_chart

st.set_page_config(layout="wide")
pilot = st.session_state.pilot
plan = pilot.plan

def words(means, do, say=None):
    with st.container(border=True):
        st.markdown(f"**What it means**  \n{means}")
        st.markdown(f"**What to do**  \n{do}")
        if say:
            st.markdown(f"**What to say**  \n{say}")


st.title("Dashboard")
st.caption("Reviews and A/B results are practice data. Prices and company facts come from the brief and were not re-checked.")
with st.container(horizontal=True):
    st.metric("Positive reviews", pct(SENTIMENT["Positive"], REVIEWS), border=True)
    st.metric("Rivals rated a high threat", f"{sum(r[1] == 3 for r in RIVALS)} of {len(RIVALS)}", border=True)
    st.metric("A/B tests where B leads", f"{sum(b > a for _, a, b in AB_TESTS)} of {len(AB_TESTS)}", border=True)
    st.metric("Year-1 operating profit", inr(plan.profit), border=True)

# ---------- competitors ----------
st.header("Competitors")
left, right = st.columns([3, 2])
with left:
    bars([(r[0], r[1]) for r in RIVALS], "Brand", "Threat", "Threat to a 30+ routine kit",
         "Threat level by rival, from low to high", text=THREAT.get)
    st.caption("Our judgement from the brief: low, medium or high. It is a rating, not a measurement.")
with right:
    words("Deconstruct already sells routines and The Derma Co has the ad budget. The open space is a routine made for "
          "women 30+.", "Compete on trust and simplicity, not on price or ad spend.",
          "“Tells you which bottle, which night.”")
st.table(pd.DataFrame([(r[0], THREAT[r[1]], r[2], r[3]) for r in RIVALS],
                          columns=["Brand", "Threat", "How they compete", "Our answer"]).set_index("Brand"),
         alt="Each rival, how it competes and our answer")
left, right = st.columns([3, 2])
with left:
    bars(price_rows(plan), "Offer", "Price", "Kit price against its serums", "Kit price compared with two serums", text=inr)
with right:
    words(price_text(plan), "Get bottle sizes and unit costs from Minimalist.")

# ---------- sentiment ----------
st.header("Review sentiment")
left, right = st.columns([3, 2])
with left:
    sentiment_chart()
    bars(list(PRAISE.items()), "Theme", "Mentions", "What positive reviews praise (mentions)", "Praise themes by mentions")
with right:
    top, second = list(PRAISE)[:2]
    words(f"Most customers are happy. {top} ({PRAISE[top]}) and {second.lower()} ({PRAISE[second]}) come up most. "
          "Most complaints are about using the serum the wrong way, not the formula.",
          "Sell the instructions. Keep the ingredient percentages on the front of the box.",
          "“Retinol works. Guessing doesn’t.”")
    st.markdown("> Too many bottles. Which one goes first?\n\n> Retinol works but I didn’t know I couldn’t use it with my exfoliant.")
    ok, total = HAND_CHECK
    st.caption(f"A person agreed with {ok} of {total} AI tags ({pct(ok, total)}). Complaint counts by theme were in a chart "
               "that did not come through with the brief, so they are not shown.")

# ---------- A/B tests ----------
st.header("A/B tests")
for col, (name, a, b) in zip(st.columns(len(AB_TESTS)), AB_TESTS):
    with col:
        bars([("A", a), ("B", b)], "Version", "Rate", name, f"{name}: A {a:.1%}, B {b:.1%}",
             colors={"A": GRAY, "B": BLUE}, axis=None, text=lambda v: f"{v:.1%}")
        st.caption(f"A: {AB_COPY[name][0]}  \nB: {AB_COPY[name][1]}")

n = st.select_slider("Visitors (or customers) per version", [1_000, 2_500, 5_000, 10_000, 30_000], 1_000, format_func=lambda v: f"{v:,}")
results = {name: ab_result(a, b, n) for name, a, b in AB_TESTS}
ci = pd.DataFrame([{"Test": k, "Gain": r["diff"] * 100, "Low": r["low"] * 100, "High": r["high"] * 100}
                   for k, r in results.items()])
left, right = st.columns([3, 2])
with left:
    st.markdown("**B’s gain over A, with its likely range (percentage points)**")
    y = alt.Y("Test:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, ticks=False, domain=False))
    tip = ["Test:N"] + [alt.Tooltip(f"{c}:Q", format="+.1f") for c in ("Gain", "Low", "High")]
    span = alt.Chart(ci).mark_rule(strokeWidth=3, color=BLUE, opacity=0.5).encode(
        x=alt.X("Low:Q", title=None), x2="High:Q", y=y, tooltip=tip)
    dot = alt.Chart(ci).mark_circle(size=130, color=BLUE, opacity=1).encode(x="Gain:Q", y=y, tooltip=tip)
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=GRAY, strokeDash=[4, 4]).encode(x="x:Q")
    st.altair_chart((zero + span + dot).properties(height=190), alt="Gain of B over A with 95% intervals")
    st.caption("Dot: measured gain. Line: 95% range. Left of the dashed line, version A could be better.")
with right:
    proven = [k for k, r in results.items() if r["proven"]]
    words(f"With {n:,} visitors per version, {len(proven)} of {len(results)} wins hold up. "
          "A range that crosses zero could be luck.",
          "Treat an unproven win as a direction, and keep testing it to the size below.")
st.table(pd.DataFrame([
    {"Test": k, "Verdict": "B wins" if r["proven"] else "Not proven yet", "Needed per version": f"{r['needed']:,}",
     "What to do with the copy": AB_COPY[k][2]} for k, r in results.items()]).set_index("Test"),
    alt="Verdict and copy advice for each test")
st.info(reorder_text(pilot))
