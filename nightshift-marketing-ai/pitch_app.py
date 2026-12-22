"""NightShift 30+ pitch agent.  Run: streamlit run pitch_app.py"""
import os

import streamlit as st

from pitch.agent import PitchAgent, get_llm
from pitch.facts import LABEL
from pitch.numbers import Pilot, Plan
from pitch.store import Store

st.set_page_config(page_title="NightShift 30+ pitch agent", page_icon=":material/bedtime:", layout="centered")


@st.cache_resource(show_spinner="Starting the AI agent...")
def get_agent() -> PitchAgent:
    import config  # noqa: F401  (loads .env)

    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:  # no secrets.toml locally
        key = None
    if key:
        os.environ.setdefault("GROQ_API_KEY", key)
    try:
        return PitchAgent(get_llm() if os.getenv("GROQ_API_KEY") else None)
    except Exception:  # the app still works on rules and templates
        return PitchAgent(None)


st.session_state.setdefault("plan", Plan())
st.session_state.setdefault("pilot_size", 1000)
st.session_state.store = Store()
st.session_state.pilot = Pilot(customers=st.session_state.pilot_size, plan=st.session_state.plan)
st.session_state.get_agent = get_agent

page = st.navigation([
    st.Page("pitch_pages/proposal.py", title="Proposal", icon=":material/description:", default=True),
    st.Page("pitch_pages/customers.py", title="Customers", icon=":material/groups:", url_path="customers"),
    st.Page("pitch_pages/numbers.py", title="Numbers", icon=":material/calculate:", url_path="numbers"),
    st.Page("pitch_pages/gaps.py", title="Need Gap Finder", icon=":material/search_insights:", url_path="gaps"),
    st.Page("pitch_pages/growth.py", title="Growth", icon=":material/trending_up:", url_path="growth"),
    st.Page("pitch_pages/dashboard.py", title="Dashboard", icon=":material/bar_chart:", url_path="dashboard"),
    st.Page("pitch_pages/campaign.py", title="Campaign", icon=":material/campaign:", url_path="campaign"),
    st.Page("pitch_pages/reply.py", title="Handle a reply", icon=":material/forum:", url_path="reply"),
    st.Page("pitch_pages/board.py", title="Action board", icon=":material/checklist:", url_path="board"),
])
with st.sidebar:
    st.caption(LABEL)
page.run()
