from datetime import date, timedelta

import pandas as pd
import streamlit as st

from pitch.campaign import CAPTIONS, CHANNELS, IMAGE_PROMPTS, POSTS, REEL, SAFETY
from pitch.charts import bars
from pitch.copywriter import TONES, write_post
from pitch.numbers import inr
from pitch.segments import TARGET

st.set_page_config(layout="wide")
pilot = st.session_state.pilot
plan = pilot.plan

st.title("Two-week launch campaign")
with st.container(border=True):
    st.markdown(f"## :blue[{TARGET.message}]")
    left, right = st.columns(2)
    left.markdown("**Week 1: teach**  \nShow how to use retinol without irritation. Earn trust before asking for a sale.")
    right.markdown("**Week 2: sell**  \nOffer the kit as the easy answer to the problem week 1 explained.")

# ---------- AI post writer ----------
st.header(":material/auto_awesome: Write a post with AI")
with st.form("writer"):
    left, right = st.columns([3, 2])
    pick = left.selectbox("Post", range(len(POSTS)), format_func=lambda i: f"{POSTS[i].channel}: {POSTS[i].idea}")
    tone = right.selectbox("Tone", list(TONES))
    go = st.form_submit_button("Write it", type="primary")
if go:
    with st.spinner("Writing. This can take up to a minute if the AI service is busy..."):
        text, via = write_post(POSTS[pick], tone, plan, st.session_state.get_agent().llm)
    st.session_state.post = {"text": text, "via": via, "id": st.session_state.get("post", {}).get("id", 0) + 1}
if post := st.session_state.get("post"):
    st.text_area("Draft (edit, then copy)", post["text"], height=290, key=f"post_{post['id']}")
    st.caption(("Written by AI. Code checked the figures and banned claims, and added the safety line."
                if post["via"] == "AI" else "Standard text: the AI was busy or its draft failed the checks. Try again in a minute.")
               + " Read it before you post, and have a dermatologist check anything it says about skin. The app never publishes anything.")

# ---------- calendar ----------
st.header("Content calendar")
today = date.today()
start = st.date_input("Campaign starts on (moves to that week’s Monday)", today + timedelta(days=-today.weekday() + 7))
monday = start - timedelta(days=start.weekday())
for week, (col, title) in enumerate(zip(st.columns(2), ("Week 1: teach", "Week 2: sell"))):
    with col:
        st.subheader(title)
        for p in POSTS[week * 4:week * 4 + 4]:
            with st.container(border=True):
                with st.container(horizontal=True):
                    st.badge(f"{monday + timedelta(days=p.day):%a %d %b}", icon=":material/calendar_today:", color="blue")
                    st.badge(p.goal, color="green" if week else "orange")
                st.markdown(f"**{p.channel}**  \n{p.idea}")
                st.caption(f"Measure: {p.measure.lower()}")

# ---------- budget ----------
st.header("Where the money goes")
left, right = st.columns([3, 2])
with left:
    bars([(name, share) for name, share, _ in CHANNELS], "Channel", "Share", f"Split of the {inr(pilot.media)} pilot media budget",
         "Budget share by channel", text=lambda v: f"{v}% ({inr(pilot.media * v / 100)})")
    st.caption("The split is a teaching assumption. Move money after week 1 towards the channel with the lowest cost per order.")
with right:
    st.table(pd.DataFrame([(n, j) for n, _, j in CHANNELS], columns=["Channel", "Its job"]).set_index("Channel"), alt="Job of each channel")

# ---------- content ----------
st.header("30-second reel")
for col, (when, part, scene, line) in zip(st.columns(len(REEL)), REEL):
    with col, st.container(border=True, height="stretch"):
        st.badge(when, icon=":material/timer:", color="blue")
        st.markdown(f"**{part}**  \n{scene}")
        st.markdown(f"*{line.format(price=f'{plan.price:,.0f}')}*")

st.header("Ready-made captions")
for text in CAPTIONS:
    st.code(text, language=None, wrap_lines=True)
st.caption(f"Add this to every post that mentions retinol: {SAFETY}")

with st.expander("Prompts for an AI image tool"):
    for name, prompt in IMAGE_PROMPTS:
        st.markdown(f"**{name}**")
        st.code(prompt, language=None, wrap_lines=True)
    st.caption("Label AI-generated people as illustrations. Never show results that are not real.")
with st.expander("Checks before anything goes live"):
    st.markdown("- Get the dermatologist’s and Minimalist’s written approval of every claim.\n"
                "- Ask creators to label paid posts clearly as ads.\n"
                "- Message only people who agreed to get email or WhatsApp.\n"
                "- Use real reviews with a link. Never write your own.")
