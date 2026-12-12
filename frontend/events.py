"""Event cards with real photos (or a labelled illustration), and filters that work on the results already found (no new search), and a hand-off to Outreach.

Each event lands in one of three groups:
  match   meets every filter and must-have, as far as the sources show
  verify  might fit, but a source doesn't say (fee not published, "weekends only" not confirmed, ...)
  out     a source shows it fails a filter or must-have; counted, not shown
"""
import base64
import hashlib
import html
import json
import re
from datetime import date

import streamlit as st

from backend.features.events import DISTANCES, EVENT_TYPES, NOT_PUBLISHED, event_photos, search_window

from .common import clean, safe_url

BUDGETS = {"Any fee": None, "Free only": 0, "Up to $50": 50, "Up to $100": 100, "Up to $250": 250}
CUSTOM = "Custom amount"
NEAR = {"Anywhere": DISTANCES, "Nearby": DISTANCES[:2], "My neighborhood": DISTANCES[:1]}
STATUSES = ("Open", "Waitlist", "Closed")
SORTS = ("Best fit", "Soonest", "Lowest fee")
CHECK_ICONS = {"Confirmed": ":green[:material/check_circle:]", "Not confirmed": ":orange[:material/help:]",
               "Does not meet": ":red[:material/cancel:]"}


def _use_for_outreach(event):
    st.session_state["extra-outreach"] = (
        f"The organizer of {event['name']} ({event['date']}, {event['place']}), asking for a vendor spot. "
        f"Event page: {event['url']}"
    )
    st.session_state["active_tab"] = "Outreach"  # open the Outreach tab (st.tabs key in app.py)


def _found(value):
    return clean(value) if value and value.strip().lower() not in ("not found", "") else "_not found_"


def _badge(text, color):
    """A markdown badge. Brackets would end the badge early, so they go."""
    text = clean(text).replace("[", "(").replace("]", ")")
    return f":{color}-badge[{text}]"


def _day(value):
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return None


def _filters(data, sig):
    """Draw the filters and return them. Nothing here calls an API."""
    events = data["events"]
    sort_box, fee_box, score_box = st.columns([1, 1, 1])
    sort = sort_box.selectbox("Sort by", SORTS, key="events-sort")
    budget = fee_box.selectbox("Max booth fee", [*BUDGETS, CUSTOM], key="events-budget")
    max_fee = BUDGETS.get(budget)
    if budget == CUSTOM:
        max_fee = fee_box.number_input("Your max ($)", min_value=0, value=100, step=25, key="events-budget-custom")
    min_score = score_box.slider("Min business fit", 1, 10, 1, key="events-min-score")

    # The date range covers the search window and any event outside it (the owner may have asked for other dates).
    days = [d for d in (_day(e.get("start_date")) for e in events) if d]
    first, last = search_window()
    span = (min([first, *days]), max([last, *days]))
    with st.expander("More filters"):
        when_box, where_box = st.columns(2)
        picked = when_box.date_input("Event dates", value=span, format="MM/DD/YYYY", key=f"events-dates-{sig}")
        near = where_box.segmented_control("Location", list(NEAR), default="Anywhere", key="events-near")
        types_box, status_box = st.columns(2)
        present = [t for t in EVENT_TYPES if any(e.get("event_type") == t for e in events)]
        types = types_box.multiselect("Event type", present, placeholder="All types", key=f"events-types-{sig}")
        statuses = status_box.pills(
            "Vendor applications", STATUSES, selection_mode="multi", default=STATUSES, key="events-status"
        )
    dates = tuple(picked) if isinstance(picked, (tuple, list)) and len(picked) == 2 else span
    return {
        "sort": sort, "max_fee": max_fee, "min_score": min_score,
        "dates": None if dates == span else dates,
        "distances": NEAR[near or "Anywhere"],
        "types": types,
        "statuses": None if set(statuses) == set(STATUSES) else set(statuses),
    }


def _assess(event, f, must_haves):
    """Return (group, reasons): reasons say why it's out, or what to check."""
    out, check = [], []
    fee = event.get("fee_amount")
    if f["max_fee"] is not None:
        if fee is None:
            check.append("Booth fee not published")
        elif fee > f["max_fee"]:
            out.append("over budget")
    start = _day(event.get("start_date"))
    if f["dates"]:
        if start is None:
            check.append("Exact date not confirmed")
        elif not f["dates"][0] <= start <= f["dates"][1]:
            out.append("outside your dates")
    if f["types"] and event.get("event_type", "Other") not in f["types"]:
        out.append("other event type")
    if event.get("distance", DISTANCES[-1]) not in f["distances"]:
        out.append("too far")
    if f["statuses"] is not None:
        status = event.get("application_status", NOT_PUBLISHED)
        if status in STATUSES:
            if status not in f["statuses"]:
                out.append(f"applications {status.lower()}")
        else:
            check.append("Application status not published")
    if event.get("advice", {}).get("score", 0) < f["min_score"]:
        out.append("lower fit score")

    checks = {c["preference"].strip().lower(): c for c in event.get("checks", [])}
    for need in must_haves:
        c = checks.get(need.strip().lower(), {"status": "Not confirmed", "evidence": ""})
        if c["status"] == "Does not meet":
            out.append(f"not {need.lower()}")
        elif c["status"] != "Confirmed":
            check.append(f"{need}: {c.get('evidence') or 'not confirmed'}")
    if out:
        return "out", out
    return ("verify" if check else "match"), check


def _sorted(items, how):
    if how == "Soonest":
        return sorted(items, key=lambda x: (_day(x[1].get("start_date")) is None, _day(x[1].get("start_date")) or date.max))
    if how == "Lowest fee":
        return sorted(items, key=lambda x: (x[1].get("fee_amount") is None, x[1].get("fee_amount") or 0))
    return sorted(items, key=lambda x: (-x[1].get("advice", {}).get("score", 0), x[0]))  # Claude's rank breaks ties


def _interpretation(prefs):
    if not (prefs.get("summary") or prefs.get("must_have") or prefs.get("nice_to_have")):
        return
    with st.container(border=True):
        st.markdown(f":material/psychology: **How we read what matters to you:** {clean(prefs.get('summary', ''))}")
        lines = []
        if prefs.get("must_have"):
            lines.append("Must have: " + " ".join(_badge(p, "blue") for p in prefs["must_have"]))
        if prefs.get("nice_to_have"):
            lines.append("Nice to have: " + " ".join(_badge(p, "gray") for p in prefs["nice_to_have"]))
        if lines:
            st.markdown("  \n".join(lines))


def _analysis(event):
    advice = event.get("advice", {})
    st.caption("Facts below come from the sources. Everything under **AI suggestions** is our analysis, not a fact.")
    st.markdown(
        f"**Applications:** {_found(event.get('application_status', NOT_PUBLISHED))}  \n"
        f"**Vendor requirements:** {_found(event.get('eligibility', NOT_PUBLISHED))}  \n"
        f"**Attendance:** {_found(event.get('attendance', NOT_PUBLISHED))}"
    )
    if event.get("checks"):
        st.markdown("**What matters to you, checked against the sources**")
        st.markdown("  \n".join(
            f"{CHECK_ICONS.get(c['status'], '')} {clean(c['preference'])}: {clean(c.get('evidence') or c['status'])}"
            for c in event["checks"]
        ))
    st.markdown("**AI suggestions**")
    if advice.get("score_reason"):
        st.markdown(f"**Fit {advice.get('score', 0)}/10:** {clean(advice['score_reason'])}")
    for label, key in (("Audience", "audience"), ("Budget", "budget_fit"), ("Strategy", "strategy")):
        if advice.get(key):
            st.markdown(f"**{label}:** {clean(advice[key])}")
    pros, cons = st.columns(2)
    if advice.get("pros"):
        pros.markdown("**Pros**  \n" + "  \n".join(f"\\+ {clean(p)}" for p in advice["pros"]))
    if advice.get("cons"):
        cons.markdown("**Cons**  \n" + "  \n".join(f"− {clean(c)}" for c in advice["cons"]))
    if advice.get("questions_for_organizer"):
        st.markdown("**Ask the organizer**  \n" + "  \n".join(f"- {clean(q)}" for q in advice["questions_for_organizer"]))
    if advice.get("next_action"):
        st.markdown(f"**Next step:** {clean(advice['next_action'])}")


PHOTO_STYLE = "width:100%;height:190px;object-fit:cover;border-radius:8px;display:block"
LABEL = "<div style='font-size:.85rem;opacity:.7'>{}</div>"
BIG = "<div style='font-size:1.55rem;font-weight:600;line-height:1.3;color:{}'>{}</div>"


# Stand-in pictures when the event page has no photo. Made here as SVG: no API call, and always labelled.
# Themes are checked in order against the event name, so the more specific ones come first.
# (words, emoji, label, two gradient colours that read well in light and dark mode)
THEMES = [
    (("lunar new year", "tet", "chinese new year"), "🧧", "Lunar New Year", "#9b2226", "#e9a23b"),
    (("wedding", "bridal"), "💍", "Wedding show", "#8f3d5e", "#e8a6bf"),
    (("christmas", "holiday", "yuletide", "winter", "santa", "solstice", "jingle"), "🎄", "Holiday", "#1f5f4a", "#8cc7a8"),
    (("flower", "garden", "plant"), "🌷", "Flowers and gardens", "#3f7d4e", "#e79ab7"),
    (("halloween", "pumpkin", "harvest"), "🎃", "Harvest", "#8a3b12", "#f0a34a"),
    (("valentine", "galentine"), "💝", "Valentine's", "#9d2b4f", "#f29bb2"),
    (("farmers", "farm", "produce"), "🥕", "Farmers market", "#6b5a1e", "#cdb05a"),
    (("handmade", "craft", "maker", "artisan"), "🧶", "Handmade and crafts", "#7d3c6b", "#d99ac4"),
    (("art walk", "art fair", "gallery", "artist", "art"), "🎨", "Art", "#3b4a8f", "#e6a85c"),
    (("taco", "food", "eats", "night market", "culinary", "bake", "dessert", "cupcake"), "🧁", "Food and treats", "#9a4a2b", "#f2b880"),
    (("brew", "beer", "taproom", "wine", "cider"), "🍻", "Brewery", "#7a4a12", "#e0b050"),
    (("music", "concert", "jazz"), "🎶", "Music", "#3d2f7a", "#9b8be0"),
    (("book", "library", "reading", "zine"), "📚", "Books", "#3e5a6b", "#a9c4cf"),
    (("pet", "dog", "puppy"), "🐶", "Pets", "#6b4f2a", "#d9b98a"),
    (("wellness", "yoga", "fitness", "5k", "fun run"), "🧘", "Wellness", "#2f6b6b", "#8fd0c8"),
    (("kids", "family", "school", "pta", "carnival"), "🎈", "Family event", "#2e5c99", "#f2a65a"),
    (("pop up", "pop-up", "popup", "shop small", "small business"), "🛍️", "Pop-up shop", "#2c5d8f", "#f19cb7"),
    (("network", "startup", "chamber", "meetup", "business", "coworking"), "🤝", "Networking", "#3a4a5e", "#9fb3c8"),
    (("festival", "fest", "fair"), "🎪", "Festival", "#6a3d8f", "#b58ad6"),
    (("market", "bazaar", "swap"), "🧺", "Market", "#7a5c2e", "#d1a866"),
]
TYPE_THEMES = {  # when the name gives no clue, use the event type
    "Market or fair": ("🧺", "Market", "#7a5c2e", "#d1a866"),
    "Festival": ("🎪", "Festival", "#6a3d8f", "#b58ad6"),
    "Holiday event": ("🎄", "Holiday event", "#1f5f4a", "#8cc7a8"),
    "Pop-up": ("🛍️", "Pop-up shop", "#2c5d8f", "#f19cb7"),
    "Community or school": ("🏫", "Community event", "#3d6a8f", "#8ab5d6"),
    "Business or networking": ("🤝", "Networking", "#3a4a5e", "#9fb3c8"),
}
DEFAULT_THEME = ("📍", "Local event", "#4a5568", "#a0aec0")
# Venues are checked against the place (and the name), and shown as a small badge.
VENUES = [
    (("mall", "southcenter", "south center", "shopping center"), "🏬", "Mall"),
    (("convention center", "expo center", "exhibition"), "🏛️", "Convention center"),
    (("seattle center", "space needle"), "🎡", "Seattle Center"),
    (("brewery", "brewing", "taproom"), "🍺", "Brewery"),
    (("pier", "waterfront", "marina", "beach", "lake", "harbor"), "⛵", "Waterfront"),
    (("park", "garden", "plaza"), "🌳", "Park"),
    (("school", "elementary", "academy", "college", "university"), "🏫", "School"),
    (("church", "parish", "temple"), "⛪", "Church hall"),
    (("library",), "📚", "Library"),
    (("hotel", "resort"), "🏨", "Hotel"),
    (("community center", "hall", "armory", "center"), "🏠", "Community hall"),
    (("street", "ave", "avenue", "downtown", "boulevard", "blvd"), "🏙️", "Street"),
]


def _has(text, words):
    """True if any word starts a word in text, so "mall" doesn't match "small" and "art" doesn't match "party"."""
    return any(re.search(r"(?<![a-z])" + re.escape(w), text) for w in words)


def _theme(event):
    name = str(event.get("name", "")).lower()
    for words, emoji, label, dark, light in THEMES:
        if _has(name, words):
            return emoji, label, dark, light
    return TYPE_THEMES.get(event.get("event_type"), DEFAULT_THEME)


def _venue(event):
    place = f"{event.get('place', '')} {event.get('name', '')}".lower()
    for words, emoji, label in VENUES:
        if _has(place, words):
            return emoji, label
    return None


def _illustration(event):
    """A picture that fits the event's theme and venue, labelled so nobody mistakes it for a photo of the event."""
    emoji, label, dark, light = _theme(event)
    venue = _venue(event)
    caption = label + (f" · {venue[1]}" if venue and venue[0] != emoji else "")
    badge = (
        '<circle cx="282" cy="38" r="24" fill="white" fill-opacity="0.85"/>'
        f'<text x="282" y="40" font-size="26" text-anchor="middle" dominant-baseline="middle">{venue[0]}</text>'
        if venue and venue[0] != emoji else ""
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{dark}"/>'
        f'<stop offset="1" stop-color="{light}"/></linearGradient></defs>'
        '<rect width="320" height="180" fill="url(#g)"/>'
        '<circle cx="40" cy="30" r="46" fill="white" fill-opacity="0.08"/>'
        '<circle cx="250" cy="160" r="70" fill="white" fill-opacity="0.07"/>'
        '<circle cx="160" cy="92" r="48" fill="white" fill-opacity="0.12"/>'
        f'<text x="160" y="96" font-size="60" text-anchor="middle" dominant-baseline="middle">{emoji}</text>'
        f'{badge}'
        '<text x="26" y="166" font-size="11" fill="white" fill-opacity="0.92" font-family="sans-serif">'
        f'Illustration · {html.escape(caption)}</text></svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _photo(url, event):
    """A real photo from the event's own page, or a labelled illustration that fits its theme and venue."""
    if url := safe_url(url):
        st.markdown(f'<img src="{html.escape(url, quote=True)}" alt="" referrerpolicy="no-referrer" '
                    f'loading="lazy" style="{PHOTO_STYLE}">', unsafe_allow_html=True)
    else:
        st.markdown(f'<img src="{_illustration(event)}" alt="Illustration, not a photo of this event" '
                    f'style="{PHOTO_STYLE}">', unsafe_allow_html=True)


def _fee_text(event):
    """The published booth fee, big. "$" is written as an entity so markdown doesn't read it as math."""
    amount = event.get("fee_amount")
    if amount is None:
        return "inherit", "<span style='font-size:1.1rem'>Not published</span>"
    return "inherit", "Free" if amount == 0 else f"&#36;{amount:,.0f}"


def _card(event, key, to_check, nice_to_have, photo):
    advice = event.get("advice", {})
    with st.container(border=True):
        _photo(photo, event)
        st.markdown(f"<div style='font-size:1.2rem;font-weight:600;margin-top:.4rem'>{html.escape(event['name'])}</div>",
                    unsafe_allow_html=True)
        kind = " · ".join(x for x in (event.get("event_type"), event.get("distance")) if x)
        st.markdown(
            f":material/calendar_today: {clean(event['date'])}  \n:material/location_on: {clean(event['place'])}"
            + (f"  \n:gray[:material/sell: {clean(kind)}]" if kind else "")
        )
        st.markdown("<hr style='margin:.2rem 0 .1rem'>", unsafe_allow_html=True)
        fee_box, fit_box = st.columns(2)
        fee_box.markdown(LABEL.format("Booth fee") + BIG.format(*_fee_text(event)), unsafe_allow_html=True)
        score = advice.get("score") or 0
        fit_box.markdown(LABEL.format("Fit score") + BIG.format("#1a9e8f" if score >= 7 else "inherit",
                                                                f"{score}/10" if score else "–"),
                         unsafe_allow_html=True)
        if advice.get("why_picked"):
            st.markdown(LABEL.format("Why it works") + f"<div>{html.escape(advice['why_picked'])}</div>",
                        unsafe_allow_html=True)
        wanted = {p.strip().lower() for p in nice_to_have}
        met = [c["preference"] for c in event.get("checks", [])
               if c["status"] == "Confirmed" and c["preference"].strip().lower() in wanted]
        if met:
            st.markdown(" ".join(_badge(f"✓ {p}", "green") for p in met))
        if to_check:
            st.markdown(":orange[:material/help: **Check first:**] " + clean("; ".join(to_check)))
        with st.container(horizontal=True):
            if url := safe_url(event["url"]):
                st.link_button("Event page", url, icon=":material/open_in_new:")
            st.button(
                "Draft outreach", key=f"draft-{key}", on_click=_use_for_outreach, args=(event,),
                help="Fills in the Outreach tab", icon=":material/mail:",
            )
        with st.expander("Explore event"):
            st.markdown(
                f"**How to apply:** {_found(event['how_to_apply'])}  \n"
                f"**Deadline:** {_found(event['deadline'])}  \n"
                f"**Fee, as published:** {_found(event['fee'])}"
            )
            _analysis(event)


def _grid(items, sig, nice, photos, show_reasons):
    """Two cards per row; Streamlit stacks them on a phone."""
    for i in range(0, len(items), 2):
        for column, (rank, event, reasons) in zip(st.columns(2), items[i:i + 2]):
            with column:
                _card(event, f"{sig}-{rank}", reasons if show_reasons else [], nice, photos.get(event["url"], ""))


def render(data):
    sig = hashlib.sha1(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:10]
    prefs = data.get("preferences") or {}
    must_haves = prefs.get("must_have", [])

    # Remember the preferences text these results were found with; if it changes, only a new search can apply it.
    typed = st.session_state.get("extra-events", "").strip()
    used = st.session_state.setdefault(f"events-searched-with-{sig}", typed)

    st.markdown("### Discover local events")
    st.success(f"**Start here:** {clean(data['top_pick'])}")
    _interpretation(prefs)
    if typed != used:
        st.info("You changed what matters to you. Press **Find events** to search again with it; "
                "the filters below only sort through the events already found.", icon=":material/refresh:")
    if not data["events"]:
        st.info("No upcoming events found.")
        return

    f = _filters(data, sig)
    groups = {"match": [], "verify": [], "out": []}
    for rank, event in enumerate(data["events"]):
        group, reasons = _assess(event, f, must_haves)
        groups[group].append((rank, event, reasons))

    narrowed = bool(must_haves) or f["max_fee"] is not None or f["dates"] or f["types"] or f["statuses"] \
        or f["min_score"] > 1 or len(f["distances"]) < len(DISTANCES)
    nice = prefs.get("nice_to_have", [])
    photos = _photos(data["events"], sig)
    shown = len(groups["match"]) + len(groups["verify"])
    count, order = st.columns([3, 2], vertical_alignment="bottom")
    count.markdown(f"#### {shown} {'opportunity' if shown == 1 else 'opportunities'}")
    order.markdown(f"<div style='text-align:right;opacity:.7'>Ranked by {f['sort'].lower()}</div>",
                   unsafe_allow_html=True)
    if groups["match"]:
        if narrowed:
            st.markdown(f"##### :material/verified: Confirmed matches ({len(groups['match'])})")
            st.caption("The sources confirm these meet your filters and must-haves.")
        _grid(_sorted(groups["match"], f["sort"]), sig, nice, photos, show_reasons=False)
    elif narrowed:
        st.info("No event is confirmed to meet everything you asked for.")
    if groups["verify"]:
        st.markdown(f"##### :material/help: Needs verification ({len(groups['verify'])})")
        st.caption("These may fit, but the sources don't say everything. Check the listed items with the organizer.")
        _grid(_sorted(groups["verify"], f["sort"]), sig, nice, photos, show_reasons=True)
    if groups["out"]:
        why = sorted({r[0] for _, _, r in groups["out"]})
        st.caption(f"{len(groups['out'])} more hidden by your filters ({', '.join(why)}).")
    if not groups["match"] and not groups["verify"]:
        st.caption("Loosen a filter, or describe what you need under **Tell us what matters to you** and press "
                   "**Find events** to search for it specifically.")
    if any(photos.values()):
        st.caption("Photos come from each event's own page. Pictures marked Illustration are stand-ins.")


def _photos(events, sig):
    """Look up photos once per set of results (one Tavily Extract call, cached). Filters never trigger it."""
    key = f"events-photos-{sig}"
    if key not in st.session_state:
        try:
            with st.spinner("Finding event photos..."):
                st.session_state[key] = event_photos(events)
        except Exception:  # photos are a nice-to-have; the cards work without them
            st.session_state[key] = {}
    return st.session_state[key]
