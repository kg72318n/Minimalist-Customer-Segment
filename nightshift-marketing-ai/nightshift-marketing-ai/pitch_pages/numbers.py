import pandas as pd
import streamlit as st

from pitch.facts import AB_TESTS
from pitch.numbers import CRORE, LAKH, Pilot, Plan, inr, pilot_verdict, visitors_per_version
from pitch.views import profit_chart

st.title("Numbers")
st.caption("Teaching assumptions. Replace them with Minimalist's real figures; the proposal updates to match.")

plan: Plan = st.session_state.plan
with st.form("inputs"):
    left, right = st.columns(2)
    price = left.number_input("Kit price (₹)", 100, 10_000, int(plan.price), 10)
    contribution = right.number_input("Contribution per kit before CAC (₹)", 10, 10_000, int(plan.contribution), 10)
    cac = left.number_input("CAC per customer (₹)", 1, 10_000, int(plan.cac), 50)
    kits = right.number_input("Kits per customer in year 1", 1.0, 7.0, float(plan.kits_per_customer), 0.1)
    customers = left.number_input("Customers in year 1", 1_000, 5_000_000, int(plan.customers), 5_000)
    fixed = right.number_input("Fixed cost (₹ cr)", 0.0, 500.0, plan.fixed_cost / CRORE, 0.5)
    size = st.number_input("Pilot customers", 100, 20_000, st.session_state.pilot_size, 100)
    if st.form_submit_button("Update", type="primary"):
        st.session_state.plan = Plan(price, contribution, cac, kits, customers, fixed * CRORE)
        st.session_state.pilot_size = size
        st.rerun()
if st.button("Reset to the brief"):
    st.session_state.plan, st.session_state.pilot_size = Plan(), 1000
    st.rerun()

pilot: Pilot = st.session_state.pilot
with st.container(horizontal=True):
    st.metric("Revenue", inr(plan.revenue), border=True)
    st.metric("Operating profit", inr(plan.profit), border=True)
    st.metric("LTV:CAC, 12 months", f"{plan.ltv_cac:.1f}", border=True)
    st.metric("Zero-profit kits per customer", f"{plan.zero_profit_kits:.2f}", border=True)

st.subheader("Reorders decide the outcome")
profit_chart(plan)
if pilot.go and pilot.stop and pilot.stop < pilot.go:
    st.markdown(f"Profit starts at a **{pilot.stop:.0%}** reorder rate. The plan needs **{pilot.go:.0%}**. "
                "This assumes the same share reorders each cycle and every customer has a full year to buy.")
else:
    st.warning("With these inputs the plan loses money at its own target.")

st.subheader("Read a pilot result")
seen = st.slider("Reorder rate the pilot measured (%)", 0, 100, 40)
st.info(pilot_verdict(seen / 100, pilot))
st.caption(f"Spend cap {inr(pilot.spend_cap)}, of which {inr(4 * LAKH)} is our setup assumption. "
           f"Net cost if nobody reorders: {inr(pilot.net_cost)}.")

with st.expander("How many visitors each A/B test needs"):
    st.dataframe(pd.DataFrame([
        {"Test": name, "Version A": f"{a:.1%}", "Version B": f"{b:.1%}", "Visitors per version": visitors_per_version(a, b)}
        for name, a, b in AB_TESTS
    ]), hide_index=True, alt="Sample size for each A/B test")
    st.caption("95% confidence, 80% power. The brief's minimum of 1,000 per version is too small for all three.")
