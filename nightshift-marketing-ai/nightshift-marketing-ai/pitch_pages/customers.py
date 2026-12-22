import streamlit as st

from pitch.charts import BLUE, GRAY, bars
from pitch.numbers import inr
from pitch.segments import CITY_TIERS, FIT, JOURNEY, MARKET, MISSING, PERSONAS, SEGMENTS, SERVED, TARGET, WHY_THEM
from pitch.views import LEVELS, segments_chart

st.set_page_config(layout="wide")
BADGE = {3: ("Served well", ":material/check_circle:", "green"),
         2: ("Partly served", ":material/timelapse:", "orange"),
         1: ("Not reached yet", ":material/cancel:", "red")}


def card(s):
    with st.container(border=True, height="stretch"):
        label, icon, color = BADGE[s.fit]
        with st.container(horizontal=True):
            st.badge(label, icon=icon, color=color)
            st.badge(s.age, icon=":material/cake:", color="blue")
        st.markdown(f"#### {s.icon} {s.name}")
        st.markdown(f"**Wants:** {s.need}  \n**Buys today:** {s.buys}  \n**{'Why it works' if s.fit == 3 else 'What is missing'}:** {s.gap}")
        st.markdown(f"*{s.message}*")


st.header("Who Minimalist serves, and who it is missing")
left, right = st.columns(2)
left.success("**Serving well**\n\n" + "\n".join(f"- {s.name}" for s in SERVED), icon=":material/check_circle:")
right.warning("**Missing or partly served**\n\n" + "\n".join(
    f"- **{s.name} (our target)**" if s.target else f"- {s.name}" for s in sorted(MISSING, key=lambda s: not s.target)),
    icon=":material/person_search:")
with st.container(border=True):
    st.badge("Our target", icon=":material/my_location:", color="blue")
    st.subheader(f"{TARGET.icon} {TARGET.name}")
    st.markdown(f"## :blue[{TARGET.message}]")
    st.markdown("Minimalist already sells the actives they need. **What is missing is a guide to which bottle, which night.** "
                "NightShift 30+ adds it.")
    st.page_link("pitch_pages/proposal.py", label="See the proposal", icon=":material/arrow_forward:")

groups = [(name, [s.name for s in SEGMENTS if s.fit == fit]) for fit, name, _ in LEVELS]
left, right = st.columns(2, vertical_alignment="center")
with left:
    segments_chart()
with right:
    st.subheader(f"Only {len(SERVED)} of {len(SEGMENTS)} segments are served well")
    st.markdown("\n".join(f"- **{name}:** {'; '.join(who)}" for name, who in groups))
    st.caption("Each slice is one segment, not a share of customers. The brief gives no age for smaller-city buyers.")

with st.container(border=True):
    st.subheader(":material/location_city: What does Tier 2–3 mean?")
    st.markdown("It is about **where people live, not their age**. Indian marketers group cities by size:")
    for col, (tier, size, cities) in zip(st.columns(len(CITY_TIERS)), CITY_TIERS):
        col.markdown(f"**{tier}: {size}**  \n{cities}")
    st.markdown("Many first-time skincare buyers in Tier 2–3 cities shop in local stores. Minimalist sells mostly online, "
                "so it does not reach them well yet.")
    st.caption("City examples are common usage. There is no single official list.")


neha = PERSONAS[TARGET.name]
st.header("Meet the customer")
with st.container(border=True):
    st.subheader(f":material/account_circle: {neha.name}")
    st.write(neha.about)
    st.markdown(f"### :blue[“{neha.quote}”]")
    for col, (label, text) in zip(st.columns(3), (("What went wrong", neha.pain), ("What wins her over", neha.wins),
                                                 ("Where to find her", neha.channels))):
        col.markdown(f"**{label}**  \n{text}")
st.caption("All personas on this page are fictional.")

st.header("Segments served today")
for col, s in zip(st.columns(len(SERVED)), SERVED):
    with col:
        card(s)

st.header("Segments missing today")
order = sorted(MISSING, key=lambda s: not s.target)
for col, s in zip(st.columns(len(order)), order):
    with col:
        card(s)

st.header("Personas for the other segments")
others = [s for s in SEGMENTS if not s.target]
for start in range(0, len(others), 2):
    for col, s in zip(st.columns(2), others[start:start + 2]):
        who = PERSONAS[s.name]
        with col, st.container(border=True, height="stretch"):
            st.markdown(f"#### :material/account_circle: {who.name}")
            st.caption(f"{s.name} · {who.about}")
            st.markdown(f"*“{who.quote}”*")
            st.markdown(f"**Problem:** {who.pain}  \n**Wins them over:** {who.wins}  \n**Find them on:** {who.channels}")

left, right = st.columns(2)
with left:
    bars([(s.name, s.fit) for s in SEGMENTS], "Segment", "Fit", "How well Minimalist fits each segment",
         "Fit by customer segment, with working women 30 to 42 highlighted",
         colors={s.name: BLUE if s.target else GRAY for s in SEGMENTS}, text=FIT.get)
    st.caption("Blue is our target. Fit is the brief’s judgement, not a measurement.")
with right:
    bars(list(MARKET), "Women 30–42", "Yearly spend (₹ cr)", "Size of the opportunity, women 30–42 (per year)",
         "Market size from all buyers to our three-year goal", text=lambda v: f"₹{v:,} cr")
    st.caption("Teaching assumptions, not market research.")

st.header("Why this segment first")
for col, (icon, title, text) in zip(st.columns(len(WHY_THEM)), WHY_THEM):
    with col, st.container(border=True, height="stretch"):
        st.markdown(f"#### {icon} {title}")
        st.write(text)

st.header("How we reach Neha")
for col, (step, channel, line) in zip(st.columns(len(JOURNEY)), JOURNEY):
    with col, st.container(border=True, height="stretch"):
        st.markdown(f"#### {step}")
        st.markdown(f"**{channel}**")
        st.markdown(f"*{line}*")
pilot = st.session_state.pilot
st.info(f"First step: a pilot with {pilot.customers:,} of these customers, capped at {inr(pilot.spend_cap)}.")
