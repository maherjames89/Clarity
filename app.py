"""Streamlit screen for Clarity. All the work happens in clarity/ (see clarity/engine.py)."""
import base64
import json
import os

import anthropic
import streamlit as st

st.set_page_config(page_title="Clarity", page_icon="assets/clarity-mark.png")

from clarity import config, plan
from clarity.engine import run_job
from clarity.jobs import JOBS
from clarity.jobs.base import Business
from clarity.llm import model_id
from clarity.profile import read_business
from frontend import RENDERERS
from frontend.common import clean


def render(message):
    if message.get("report"):
        RENDERERS[message["feature"]](message["report"])
        if message["content"]:
            st.caption(clean(message["content"]))
    else:
        st.markdown(clean(message["content"]))
    if message.get("searches"):
        with st.expander(f"Searches ({len(message['searches'])})"):
            for search in message["searches"]:
                st.text(search["query"] + (" (cached)" if search["cached"] else ""))
                for r in search["results"]:
                    st.markdown(f"- [{r['title']}]({r['url']})")


def cancel_button():
    """Shown while a task runs. Clicking it reruns the page, which stops the task. Return its slot, to clear later."""
    slot = st.empty()
    slot.button(
        "Cancel", key="cancel-task", icon=":material/stop_circle:", type="tertiary",
        on_click=lambda: st.session_state.update(cancelled=True),
    )
    return slot


def run_live(task):
    """Run task(on_event), showing searches and text as they arrive. Return what task returns."""
    progress = st.empty()
    cancel = cancel_button()
    status = progress.status("Thinking...")
    live = st.empty()

    def on_event(event, data):
        if event == "text":
            live.markdown(clean(data))
        elif event == "note":
            live.empty()
            if data:
                status.text(data)
        elif event == "report":
            status.update(label="Laying out results...")
        elif event == "search_start":
            status.update(label=f"Searching: {data}")
        elif event == "search_done":
            cached = " (cached)" if data["cached"] else ""
            status.text(f"{data['query']} - {len(data['results'])} results{cached}")
            status.update(label="Reading results...")

    try:
        return task(on_event)
    finally:
        cancel.empty()
        progress.empty()
        live.empty()


LOGO = base64.b64encode((config.ROOT / "assets" / "clarity-logo.png").read_bytes()).decode()
st.markdown(
    f"""<div style="margin:0 0 22px">
  <img src="data:image/png;base64,{LOGO}" alt="{config.APP_TITLE}" style="height:64px;margin-left:-6px">
  <div style="font-size:15px;opacity:.7;margin-top:2px">{config.TAGLINE}</div>
</div>""",
    unsafe_allow_html=True,
)

available = config.available_providers()
if not available or not os.environ.get("TAVILY_API_KEY"):
    st.error("Add TAVILY_API_KEY and ANTHROPIC_API_KEY or OPENROUTER_API_KEY to .env (see .env.example).")
    st.stop()

provider = st.sidebar.radio("Provider", available)
st.sidebar.caption(f"Model: {model_id(provider)}")

def job_tab(provider, job, business):
    """One tab: an optional text box, the job's switches, a button, and the last result."""
    extra = st.text_area(job.input_label, key=f"extra-{job.name}") if job.input_label else ""
    options = {
        key: st.checkbox(o.label, value=o.default, key=f"option-{job.name}-{key}", help=o.help)
        for key, o in job.options.items()
    }
    saved = st.session_state.setdefault("results", {})
    if st.button(job.button, key=f"run-{job.name}", type="primary"):
        if not business.name.strip() or not business.area.strip():
            st.warning("Fill in your business and neighborhood first.")
            return
        earlier = {name: found["report"] for name, found in saved.items() if found.get("report")}
        try:
            result = run_live(lambda on_event: run_job(
                job.name, business, extra, options, earlier, provider=provider, on_event=on_event,
            ))
        except anthropic.APIError as error:
            st.error(f"{provider} API error: {error.message}")
            return
        saved[job.name] = {
            "content": result.answer, "searches": result.searches, "report": result.report, "feature": job.name,
            "for": f"{business.name}, {business.area}", "business": business,
        }
    if job.name in saved:
        st.caption(f"For {saved[job.name]['for']}")
        render(saved[job.name])
        if job.name == "feasibility" and saved[job.name]["report"]:
            plan_and_follow_up(provider, saved[job.name])


def plan_and_follow_up(provider, saved):
    """Under the feasibility results: a business plan built from them, and a chat about both."""
    business, report = saved["business"], saved["report"]
    st.divider()
    st.markdown("### Business plan")
    if st.button("Turn this into a business plan", key="make-plan"):
        try:
            saved["plan"] = run_live(lambda on_event: plan.write_plan(
                business, report, provider=provider, on_event=on_event,
            ))
        except anthropic.APIError as error:
            st.error(f"{provider} API error: {error.message}")
    if saved.get("plan"):
        with st.container(border=True):
            st.markdown(clean(saved["plan"]))
        st.download_button("Download plan", saved["plan"], file_name="business-plan.md", mime="text/markdown")
        st.info(
            "**Use real numbers.** Replace each [bracketed] assumption with a real figure: a kitchen quote, "
            "your ingredient cost, sales from one test market day. Then tell the chat below, for example "
            "\"I sold 40 cupcakes at $5 on Saturday\", and it will update the plan."
        )

    st.markdown("### Ask a follow-up")
    chat = saved.setdefault("chat", [])
    for message in chat:
        with st.chat_message(message["role"]):
            st.markdown(clean(message["content"]))
    question = st.chat_input("Ask about the feasibility check or the plan", key="follow-up")
    if question:
        with st.chat_message("user"):
            st.markdown(clean(question))
        with st.chat_message("assistant"):
            try:
                answer, _ = run_live(lambda on_event: plan.follow_up(
                    business, report, list(chat), question, saved.get("plan", ""), provider=provider,
                    on_event=on_event,
                ))
            except anthropic.APIError as error:
                st.error(f"{provider} API error: {error.message}")
                return
            st.markdown(clean(answer))
        chat += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]


def read_business_into_form(provider, link):
    """Read the business from its link with Tavily and Claude, and fill in the fields below for the owner to check."""
    cancel = cancel_button()
    with st.status("Reading your business...") as status:
        def on_event(event, data):
            if event == "search_start":
                status.update(label=f"Searching: {data}")
            elif event == "search_done":
                status.text(f"{data['query']} - {len(data['results'])} results")
        try:
            found, _ = read_business(link, provider=provider, on_event=on_event)
        except anthropic.APIError as error:
            cancel.empty()
            status.update(label="Couldn't read it", state="error")
            st.error(f"{provider} API error: {error.message}")
            return
        cancel.empty()
        if not found or found["name"] == "not found":
            status.update(label="Couldn't work out the business from that link", state="error")
            return
        status.update(label="Got it", state="complete")
    kind = "" if found["kind"] == "not found" else f", a {found['kind']}"
    st.session_state["biz-name"] = found["name"] + kind
    if found["area"] != "not found":
        st.session_state["biz-area"] = found["area"]
    st.session_state["biz-details"] = found["summary"]
    st.toast("Filled in from your link. Check it, add your goals, then pick a tab.", icon="✅")


st.markdown("<style>.block-container{padding-top:4.5rem !important}</style>", unsafe_allow_html=True)
if st.session_state.pop("cancelled", False):
    st.toast("Stopped. Nothing from that run was saved.", icon="⏹️")

EXISTING, IDEA = "I run a business", "I have an idea"
stage = st.segmented_control("Where are you?", [EXISTING, IDEA], default=EXISTING, key="stage") or EXISTING
if stage == EXISTING:
    link_box, read_box = st.columns([3, 1], vertical_alignment="bottom")
    website = link_box.text_input(
        "Your website or Google Maps link", placeholder="https://yourbusiness.com or a maps.app.goo.gl link",
        key="biz-link",
    )
    if read_box.button("Read my business", key="read-biz", width="stretch"):
        if website.strip():
            read_business_into_form(provider, website)
        else:
            st.warning("Paste your website or Google Maps link first.")
    name_box, area_box = st.columns(2)
    business = name_box.text_input("Your business", placeholder="Ballard Cupcake Co., a cupcake shop", key="biz-name")
    area = area_box.text_input("Neighborhood", placeholder="Ballard, Seattle", key="biz-area")
    details = st.text_area(
        "Tell us more (optional)",
        placeholder="We sell gluten-free cupcakes at $5 from our shop on Market St. "
        "We want more weekend customers and a spot at a holiday market.",
        help="What you sell, your prices, your goals right now. All the tabs use this.",
        key="biz-details", height=110,
    )
    profile = Business(business, area, details, "running", website)
    # A running business looks for events first; a new idea for it is the last tab.
    order = [j for j in JOBS.values() if j.name != "feasibility"] + [JOBS["feasibility"]]
    labels = {"feasibility": "Test a new idea"}
else:
    name_box, area_box = st.columns(2)
    business = name_box.text_input("Your business idea", placeholder="Cupcake shop")
    area = area_box.text_input("Neighborhood", placeholder="Ballard, Seattle")
    details = st.text_area(
        "Tell us more (optional)",
        placeholder="Gluten-free specialty cupcakes, about $5 each. No shop yet; I want to start at weekend markets.",
        help="What you sell, your prices, who it's for, what makes it different. All the tabs use this.",
        height=110,
    )
    profile = Business(business, area, details, "idea")
    order, labels = list(JOBS.values()), {"feasibility": "Feasibility"}
st.caption("Tip: tap the microphone on your keyboard, or use dictation on your Mac, to talk instead of typing.")

# key + on_change make the tabs stateful, so a button (like "Draft outreach for this") can switch tabs.
tabs = st.tabs([labels.get(j.name, j.title) for j in order], key="active_tab", on_change="rerun")
for tab, job in zip(tabs, order):
    with tab:
        job_tab(provider, job, profile)
