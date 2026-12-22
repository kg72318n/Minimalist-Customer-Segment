"""Charts that appear on more than one page, so the summary always matches its source tab."""
import altair as alt
import pandas as pd
import streamlit as st

from pitch.charts import BLUE, GRAY, RED, bars, donut
from pitch.insights import REVIEWS, SENTIMENT, pct
from pitch.numbers import CRORE, Plan, kits_from_reorder
from pitch.segments import SEGMENTS, SERVED

LEVELS = ((3, "Served well", "#2e9e6b"), (2, "Partly served", "#d98a1f"), (1, "Not reached yet", "#e34948"))


def segments_chart() -> None:
    ordered = sorted(SEGMENTS, key=lambda s: -s.fit)
    look = {fit: (name, sum(s.fit == fit for s in SEGMENTS), color) for fit, name, color in LEVELS}
    donut([(look[s.fit][0], 1, f"{look[s.fit][1]} of {len(SEGMENTS)}", look[s.fit][2]) for s in ordered],
          "Age groups by how well they are served", f"{len(SERVED)} of {len(SEGMENTS)}",
          "Circle chart of five segments: 2 served well, 2 partly served, 1 not reached yet",
          slices=[s.age.removeprefix("Age ") if s.age.startswith("Age") else "Smaller cities" for s in ordered])


def sentiment_chart() -> None:
    colors = {"Positive": BLUE, "Neutral": GRAY, "Negative": RED}
    donut([(k, v, f"{pct(v, REVIEWS)} ({v})", colors[k]) for k, v in SENTIMENT.items()],
          f"How {REVIEWS} practice reviews split", pct(SENTIMENT["Positive"], REVIEWS),
          "Circle chart of reviews: 59% positive, 15% neutral, 26% negative")


def profit_chart(plan: Plan, height: int | None = None) -> None:
    rates = [r / 100 for r in range(0, 81)]
    curve = pd.DataFrame({
        "Reorder rate": rates,
        "Profit (₹ cr)": [Plan(plan.price, plan.contribution, plan.cac, kits_from_reorder(r), plan.customers,
                               plan.fixed_cost).profit / CRORE for r in rates],
    })
    x = alt.X("Reorder rate:Q", axis=alt.Axis(format="%", grid=False), title="Customers who reorder every 8 weeks")
    y = alt.Y("Profit (₹ cr):Q", title="Year-1 operating profit (₹ cr)")
    hover = alt.selection_point(on="pointerover", nearest=True, fields=["Reorder rate"], empty=False)
    line = alt.Chart(curve).mark_line(strokeWidth=2, color=BLUE).encode(x=x, y=y)
    points = alt.Chart(curve).mark_circle(size=80, color=BLUE).encode(
        x=x, y=y, opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip("Reorder rate:Q", format=".0%"), alt.Tooltip("Profit (₹ cr):Q", format=".1f")],
    ).add_params(hover)
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=GRAY).encode(y="y:Q")
    chart = line + zero + points
    st.altair_chart(chart.properties(height=height) if height else chart,
                    alt="Year-1 operating profit rising with the 8-week reorder rate")


def gaps_chart(gaps) -> None:
    bars([(g.label, g.score) for g in gaps], "Need", "Gap score", "Unhappy reviews about each need (% of all reviews)",
         "Needs ranked by share of unhappy reviews",
         colors={g.label: BLUE if g.kind == "Open gap" else GRAY for g in gaps}, text=lambda v: f"{v:g}%")
