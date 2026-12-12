"""An editable draft with copy and open-in-email."""
import re
from urllib.parse import quote

import streamlit as st

from .common import clean, safe_url


def render(data):
    send_to = data["send_to"].strip()
    st.markdown(f"**Send to:** {clean(send_to)}")
    subject = st.text_input("Subject", data["subject"], key=f"subject-{hash(data['message'])}")
    message = st.text_area("Message", data["message"], height=260, key=f"message-{hash(data['message'])}")
    st.caption(
        "Your first email to the organizer. Edit it here, fill in the [brackets], "
        "then copy it or open it in your email app. Nothing is sent by this app."
    )
    st.code(f"Subject: {subject}\n\n{message}", language=None, wrap_lines=True)
    follow_up = data.get("follow_up_dm", "").strip()
    if follow_up and follow_up.lower() != "not needed":
        st.markdown("**Follow up on Instagram or by text:**")
        st.code(follow_up, language=None, wrap_lines=True)
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", send_to):
        st.link_button("Open in email", f"mailto:{send_to}?subject={quote(subject)}&body={quote(message)}")
    for tip in data["tips"]:
        st.warning(clean(tip))
    links = [url for url in map(safe_url, data["sources"]) if url]
    if links:
        st.markdown("**Sources:** " + " · ".join(f"[{i}]({url})" for i, url in enumerate(links, 1)))
