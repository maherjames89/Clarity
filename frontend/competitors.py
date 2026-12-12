"""Competitor table, price check, gaps, where customers are, pitch and next step."""
import pandas as pd
import streamlit as st

from .common import clean, safe_url


def _source(url):
    return f" ([source]({link}))" if (link := safe_url(url)) else ""


def _watch(watch):
    if not watch["since"]:
        st.info("**Price watch:** baseline saved. Run this again later to see what changed.")
    elif not watch["changes"]:
        st.info(f"**Price watch:** no changes since {watch['since']}.")
    else:
        changes = "\n".join(f"- {clean(change)}" for change in watch["changes"])
        st.warning(f"**Price watch: changes since {watch['since']}**\n{changes}")


def render(data):
    st.markdown(clean(data["summary"]))
    if data.get("watch"):
        _watch(data["watch"])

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
        item = data.get("compared_item", "not found")
        if item != "not found":
            st.caption(f"Prices are for: {clean(item)}")

    check = data.get("price_check") or {}
    if check.get("price_range", "not found") != "not found":
        theirs, yours, position = st.columns(3)
        theirs.markdown(f"**Competitors charge:** {clean(check['price_range'])}")
        yours.markdown(f"**You charge:** {clean(check['owner_price'])}")
        position.markdown(f"**You are:** {clean(check['position'])}")
        if check.get("note"):
            st.caption(clean(check["note"]))

    st.markdown("#### Gaps you could fill")
    for gap in data["gaps"]:
        with st.container(border=True):
            st.markdown(f"**{clean(gap['gap'])}**")
            st.caption(clean(gap["evidence"]) + _source(gap["url"]))
            if gap.get("move"):
                st.markdown(f"**Try:** {clean(gap['move'])}")

    if data.get("channels"):
        st.markdown("#### Where your customers are")
        for channel in data["channels"]:
            st.markdown(f"- **{clean(channel['channel'])}**: {clean(channel['why'])}{_source(channel['url'])}")

    pitch = data.get("pitch", "")
    if pitch:
        st.markdown("#### Your pitch")
        st.code(pitch, language=None, wrap_lines=True)

    if data.get("overview"):
        with st.expander("Market overview (deep research)"):
            st.markdown(clean(data["overview"]))
            links = [url for url in map(safe_url, data.get("overview_sources", [])) if url]
            if links:
                st.markdown("**Sources:** " + " · ".join(f"[{i}]({url})" for i, url in enumerate(links, 1)))

    st.info(f"**This week:** {clean(data['next_step'])}")
