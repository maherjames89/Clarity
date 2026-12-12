"""Event cards. Each card can hand its event to the Outreach tab."""
import streamlit as st

from .common import clean, safe_url


def _use_for_outreach(event):
    st.session_state["extra-outreach"] = (
        f"The organizer of {event['name']} ({event['date']}, {event['place']}), asking for a vendor spot. "
        f"Event page: {event['url']}"
    )
    st.session_state["active_tab"] = "Outreach"  # open the Outreach tab (st.tabs key in app.py)


def _found(value):
    return clean(value) if value and value.strip().lower() != "not found" else "_not found_"


def render(data):
    st.success(f"**Start here:** {clean(data['top_pick'])}")
    if not data["events"]:
        st.info("No upcoming events found.")
    for i, event in enumerate(data["events"]):
        with st.container(border=True):
            st.markdown(f"**{clean(event['name'])}**")
            st.caption(f":material/calendar_today: {clean(event['date'])}  \n:material/location_on: {clean(event['place'])}")
            apply, deadline, fee = st.columns([2, 1, 1])
            apply.markdown(f"<small>**How to apply**</small>  \n{_found(event['how_to_apply'])}", unsafe_allow_html=True)
            deadline.markdown(f"<small>**Deadline**</small>  \n{_found(event['deadline'])}", unsafe_allow_html=True)
            fee.markdown(f"<small>**Fee**</small>  \n{_found(event['fee'])}", unsafe_allow_html=True)
            with st.container(horizontal=True):
                if url := safe_url(event["url"]):
                    st.link_button("Event page", url, icon=":material/open_in_new:")
                st.button(
                    "Draft outreach for this", key=f"draft-{i}", on_click=_use_for_outreach, args=(event,),
                    help="Fills in the Outreach tab", icon=":material/mail:",
                )
