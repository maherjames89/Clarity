"""Feasibility at a glance: a verdict card, factor meters and a price chart. Details sit in expanders."""
from html import escape

import pandas as pd
import streamlit as st

from .common import clean, safe_url

# Status colors come with an icon and a label, so color never carries the meaning alone.
VERDICTS = {
    "Promising": ("#0aac23", "✓"),
    "Possible with changes": ("#fbb315", "!"),
    "Risky": ("#dc3c3d", "✕"),
}
BAR = "#257de0"  # one hue for magnitude
CONTEXT = "#b4b4b4"  # gray for the bars that are only context
TRACK = "rgba(128, 128, 128, 0.18)"

CSS = f"""
<style>
.fz-card {{ border-radius: 12px; padding: 18px 22px; display: flex; gap: 20px; align-items: center;
  flex-wrap: wrap; border: 1px solid rgba(128,128,128,.25); }}
.fz-icon {{ width: 44px; height: 44px; border-radius: 50%; color: #fff; font-size: 24px; font-weight: 700;
  display: flex; align-items: center; justify-content: center; flex: none; }}
.fz-main {{ flex: 1 1 280px; }}
.fz-verdict {{ font-size: 13px; font-weight: 600; text-transform: uppercase; letter-spacing: .04em; opacity: .75; }}
.fz-headline {{ font-size: 24px; font-weight: 700; line-height: 1.25; margin: 2px 0 6px; }}
.fz-first {{ font-size: 14px; opacity: .85; }}
.fz-score {{ text-align: right; flex: none; }}
.fz-score b {{ font-size: 48px; line-height: 1; }}
.fz-score span {{ font-size: 18px; opacity: .6; }}
.fz-row {{ display: grid; grid-template-columns: 130px 1fr 52px; gap: 10px; align-items: center; margin: 9px 0; }}
.fz-track {{ height: 10px; border-radius: 4px; background: {TRACK}; }}
.fz-fill {{ height: 10px; border-radius: 4px; background: {BAR}; }}
.fz-name {{ font-size: 14px; line-height: 1.2; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }}
.fz-num {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }}
</style>
"""


def verdict_card(data, score):
    color, icon = VERDICTS.get(data["verdict"], ("#888888", "?"))
    first = data["next_steps"][0] if data["next_steps"] else ""
    headline = (data.get("headline") or data["verdict"]).strip()
    if headline.lower().startswith(data["verdict"].lower()) and len(headline) > len(data["verdict"]) + 3:
        headline = headline[len(data["verdict"]):].lstrip(" :,-").strip()
        headline = headline[:1].upper() + headline[1:]
    first_html = f'<div class="fz-first"><b>First step:</b> {escape(first)}</div>' if first else ""
    st.markdown(
        f"""{CSS}
<div class="fz-card" style="background: {color}1a; border-left: 6px solid {color};">
  <div class="fz-icon" style="background: {color};" aria-hidden="true">{icon}</div>
  <div class="fz-main">
    <div class="fz-verdict">{escape(data["verdict"])}</div>
    <div class="fz-headline">{escape(headline)}</div>
    {first_html}
  </div>
  <div class="fz-score" title="Average of the five factor scores">
    <b>{score:.1f}</b><span> / 5</span><div style="font-size:12px;opacity:.6">overall score</div>
  </div>
</div>""",
        unsafe_allow_html=True,
    )


def factor_meters(factors):
    rows = "".join(
        f"""<div class="fz-row" title="{escape(f['finding'])}">
  <div>{escape(f['factor'])}</div>
  <div class="fz-track"><div class="fz-fill" style="width: {f['rating'] * 20}%"></div></div>
  <div class="fz-num">{f['rating']}/5</div>
</div>"""
        for f in factors
    )
    st.markdown(rows, unsafe_allow_html=True)
    st.caption("Hover a row for the evidence. 5 = strongly in the idea's favor.")


def price_chart(data):
    points = [(p["seller"], p["price"], False) for p in data.get("local_prices", []) if p.get("price")]
    if data.get("your_price"):
        points.append(("Your price", data["your_price"], True))
    if len(points) < 2:
        st.caption("Not enough nearby prices were found to compare.")
        return
    points.sort(key=lambda point: -point[1])
    top = max(price for _, price, _ in points)
    rows = "".join(
        f"""<div class="fz-row" title="{escape(seller)}: ${price:,.2f}">
  <div class="fz-name">{"<b>" if mine else ""}{escape(seller)}{"</b>" if mine else ""}</div>
  <div class="fz-track"><div class="fz-fill" style="width: {price / top * 100:.0f}%; background: {BAR if mine else CONTEXT}"></div></div>
  <div class="fz-num">${price:,.2f}</div>
</div>"""
        for seller, price, mine in points
    )
    st.markdown(rows, unsafe_allow_html=True)
    unit = data.get("price_unit", "")
    st.caption(f"Price {unit}. " + ("Blue is your price; gray bars are nearby sellers." if data.get("your_price") else ""))


def render(data):
    factors = data["factors"]
    score = sum(f["rating"] for f in factors) / len(factors) if factors else 0
    verdict_card(data, score)
    st.write("")

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("##### How the idea scores")
        factor_meters(factors)
    with right:
        st.markdown("##### Your price vs. nearby")
        price_chart(data)

    with st.expander("Why each score"):
        st.markdown(clean(data["verdict_reason"]))
        for f in factors:
            source = f" ([source]({url}))" if (url := safe_url(f["url"])) else ""
            st.markdown(f"**{clean(f['factor'])} - {f['rating']}/5.** {clean(f['finding'])}{source}")
    if data["costs"]:
        with st.expander(f"Startup costs found ({len(data['costs'])})"):
            table = pd.DataFrame(data["costs"])
            table["url"] = table["url"].map(safe_url)
            st.dataframe(
                table, hide_index=True, use_container_width=True,
                column_config={
                    "item": "Cost", "estimate": "Estimate",
                    "url": st.column_config.LinkColumn("Source", display_text="open"),
                },
            )
    with st.expander("Risks and cheap tests"):
        risks, steps = st.columns(2)
        risks.markdown("**Biggest risks**\n" + "".join(f"\n- {clean(r)}" for r in data["risks"]))
        steps.markdown("**Test it cheaply first**\n" + "".join(f"\n- {clean(s)}" for s in data["next_steps"]))
    if data["unknowns"]:
        with st.expander(f"Still unknown ({len(data['unknowns'])})"):
            for question in data["unknowns"]:
                st.markdown(f"- {clean(question)}")
