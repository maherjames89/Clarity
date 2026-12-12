"""Event cards. Each card can hand its event to the Outreach tab."""
import streamlit as st

from .common import clean, safe_url


def _use_for_outreach(event):
    st.session_state["extra-outreach"] = (
        f"The organizer of {event['name']} ({event['date']}, {event['place']}), asking for a vendor spot. "
        f"Event page: {event['url']}"
    )


def render(data):
    st.success(f"**Start here:** {clean(data['top_pick'])}")
    if not data["events"]:
        st.info("No upcoming events found.")
    for i, event in enumerate(data["events"]):
        with st.container(border=True):
            st.markdown(f"#### {clean(event['name'])}")
            when, where = st.columns(2)
            when.markdown(f"**When:** {clean(event['date'])}")
            where.markdown(f"**Where:** {clean(event['place'])}")
            st.markdown(f"**How to apply:** {clean(event['how_to_apply'])}")
            deadline, fee = st.columns(2)
            deadline.markdown(f"**Deadline:** {clean(event['deadline'])}")
            fee.markdown(f"**Fee:** {clean(event['fee'])}")
            link, draft = st.columns(2)
            if url := safe_url(event["url"]):
                link.link_button("Event page", url)
            draft.button(
                "Draft outreach for this", key=f"draft-{i}", on_click=_use_for_outreach, args=(event,),
                help="Fills in the Outreach tab",
            )
