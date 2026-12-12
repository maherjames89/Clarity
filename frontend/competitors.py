"""Competitor table, gaps and next step."""
import pandas as pd
import streamlit as st

from .common import clean, safe_url


def render(data):
    st.markdown(clean(data["summary"]))
    if data["competitors"]:
        table = pd.DataFrame(data["competitors"])
        table["url"] = table["url"].map(safe_url)
        st.dataframe(
            table,
            hide_index=True,
            column_config={
                "name": "Competitor", "sells": "Sells", "price": "Price",
                "praise": "Customers like", "complaints": "Customers dislike",
                "url": st.column_config.LinkColumn("Source", display_text="open"),
            },
        )
    st.markdown("#### Gaps you could fill")
    for gap in data["gaps"]:
        with st.container(border=True):
            st.markdown(f"**{clean(gap['gap'])}**")
            source = f" ([source]({url}))" if (url := safe_url(gap["url"])) else ""
            st.caption(clean(gap["evidence"]) + source)
    st.info(f"**This week:** {clean(data['next_step'])}")
