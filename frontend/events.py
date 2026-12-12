"""Event tiles, with filters that work on the results already found (no new search), and a hand-off to Outreach.

Each event lands in one of three groups:
  match   meets every filter and must-have, as far as the sources show
  verify  might fit, but a source doesn't say (fee not published, "weekends only" not confirmed, ...)
  out     a source shows it fails a filter or must-have; counted, not shown
"""
import hashlib
import json
from datetime import date

import streamlit as st

from backend.features.events import DISTANCES, EVENT_TYPES, NOT_PUBLISHED, search_window

from .common import clean, safe_url

BUDGETS = {"Any fee": None, "Free only": 0, "Up to $50": 50, "Up to $100": 100, "Up to $250": 250}
CUSTOM = "Custom amount"
NEAR = {"Anywhere": DISTANCES, "Neighborhood and nearby": DISTANCES[:2], "Neighborhood only": DISTANCES[:1]}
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
        pros.markdown("**Pros**  \n" + "  \n".join(f"+ {clean(p)}" for p in advice["pros"]))
    if advice.get("cons"):
        cons.markdown("**Cons**  \n" + "  \n".join(f"− {clean(c)}" for c in advice["cons"]))
    if advice.get("questions_for_organizer"):
        st.markdown("**Ask the organizer**  \n" + "  \n".join(f"- {clean(q)}" for q in advice["questions_for_organizer"]))
    if advice.get("next_action"):
        st.markdown(f"**Next step:** {clean(advice['next_action'])}")


def _tile(event, key, to_check, nice_to_have):
    advice = event.get("advice", {})
    with st.container(border=True):
        name, score = st.columns([5, 1], vertical_alignment="center")
        name.markdown(f"**{clean(event['name'])}**")
        if advice.get("score"):
            with score:
                st.badge(f"Fit {advice['score']}/10", color="green" if advice["score"] >= 7 else "gray")
        kind = " · ".join(x for x in (event.get("event_type"), event.get("distance")) if x)
        st.caption(
            f":material/calendar_today: {clean(event['date'])}  \n:material/location_on: {clean(event['place'])}"
            + (f"  \n:material/sell: {clean(kind)}" if kind else "")
        )
        if advice.get("why_picked"):
            st.markdown(f"<small>{clean(advice['why_picked'])}</small>", unsafe_allow_html=True)
        apply, deadline, fee = st.columns([2, 1, 1])
        apply.markdown(f"<small>**How to apply**</small>  \n{_found(event['how_to_apply'])}", unsafe_allow_html=True)
        deadline.markdown(f"<small>**Deadline**</small>  \n{_found(event['deadline'])}", unsafe_allow_html=True)
        fee.markdown(f"<small>**Fee**</small>  \n{_found(event['fee'])}", unsafe_allow_html=True)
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
                "Draft outreach for this", key=f"draft-{key}", on_click=_use_for_outreach, args=(event,),
                help="Fills in the Outreach tab", icon=":material/mail:",
            )
        with st.expander("Detailed analysis"):
            _analysis(event)


def render(data):
    sig = hashlib.sha1(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:10]
    prefs = data.get("preferences") or {}
    must_haves = prefs.get("must_have", [])

    # Remember the preferences text these results were found with; if it changes, only a new search can apply it.
    typed = st.session_state.get("extra-events", "").strip()
    used = st.session_state.setdefault(f"events-searched-with-{sig}", typed)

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
    if groups["match"]:
        if narrowed:
            st.markdown(f"##### :material/verified: Confirmed matches ({len(groups['match'])})")
            st.caption("The sources confirm these meet your filters and must-haves.")
        for rank, event, _ in _sorted(groups["match"], f["sort"]):
            _tile(event, f"{sig}-{rank}", [], nice)
    elif narrowed:
        st.info("No event is confirmed to meet everything you asked for.")
    if groups["verify"]:
        st.markdown(f"##### :material/help: Needs verification ({len(groups['verify'])})")
        st.caption("These may fit, but the sources don't say everything. Check the listed items with the organizer.")
        for rank, event, reasons in _sorted(groups["verify"], f["sort"]):
            _tile(event, f"{sig}-{rank}", reasons, nice)
    if groups["out"]:
        why = sorted({r[0] for _, _, r in groups["out"]})
        st.caption(f"{len(groups['out'])} more hidden by your filters ({', '.join(why)}).")
    if not groups["match"] and not groups["verify"]:
        st.caption("Loosen a filter, or describe what you need under **Tell us what matters to you** and press "
                   "**Find events** to search for it specifically.")
