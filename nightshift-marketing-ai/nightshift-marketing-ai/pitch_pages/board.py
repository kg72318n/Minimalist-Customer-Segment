from datetime import date

import streamlit as st

from pitch.plays import PLAYS, silence_step

store = st.session_state.store
today = date.today()
st.title("Action board")
if flash := st.session_state.pop("flash", None):
    st.success(flash)

replies = store.replies()
if not replies:
    if store.sent is None:
        st.write("The pitch has not been sent. Send the proposal yourself, then record the date to start the follow-ups.")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            day = st.date_input("Date sent", today, max_value=today)
            if st.button("Mark as sent", type="primary"):
                store.mark_sent(day)
                st.rerun()
    else:
        state, when, message = silence_step(store.sent, today, store.follow_ups)
        with st.container(border=True):
            st.subheader("No reply yet")
            st.write(f"Sent {store.sent:%d %b %Y}. Follow-ups sent: {store.follow_ups} of 3.")
            if state == "due":
                st.warning(f"Due {when:%d %b}: {message}")
                if st.button("I sent this follow-up", type="primary"):
                    store.follow_up_done()
                    st.rerun()
            elif state == "scheduled":
                st.info(f"Next, {when:%d %b}: {message}")
            else:
                st.info(message)
else:
    latest = replies[0]
    play = PLAYS[latest["outcome"]]
    with st.container(border=True):
        st.subheader(f"Latest reply: {play.label}")
        st.write(f"**The one ask:** {play.ask}")
        with st.expander("Draft answer"):
            st.code(latest["draft"], language=None, wrap_lines=True)

    actions = store.actions()
    late = [a for a in actions if a["status"] == "open" and a["due"] < today.isoformat()]
    done = sum(a["status"] == "done" for a in actions)
    with st.container(horizontal=True):
        st.metric("Open", len(actions) - done, border=True)
        st.metric("Overdue", len(late), border=True)
        st.metric("Done", done, border=True)
    for a in actions:
        with st.container(border=True):
            checked = st.checkbox(a["title"], a["status"] == "done", key=f"done_{a['id']}")
            overdue = " · :red[Overdue: ask the owner for a new date or a no]" if a in late else ""
            st.caption(f"{a['owner']} · due {date.fromisoformat(a['due']):%d %b %Y} · done when: {a['done_when']}{overdue}")
            if checked != (a["status"] == "done"):
                store.set_done(a["id"], checked)
                st.rerun()
    if len(replies) > 1:
        with st.expander("Earlier replies"):
            for r in replies[1:]:
                st.markdown(f"- {r['day']}: **{PLAYS[r['outcome']].label}**")

if replies or store.sent:
    with st.popover("Start over"):
        st.write("This deletes every reply and action on the board. It cannot be undone.")
        if st.button("Delete everything"):
            store.reset()
            st.rerun()
