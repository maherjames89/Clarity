"""Front end: the Streamlit chat screen. The agent lives in backend/."""
import base64
import json
import os

import anthropic
import streamlit as st

st.set_page_config(page_title="Clarity", page_icon="assets/clarity-mark.png")

from backend.agent import run_agent
from backend.features import FEATURES, instructions_for
from backend import config
from backend.llm import model_id
from backend.profile import read_business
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


def answer_live(provider, history, instructions="", report=None, extra_tools=()):
    """Run the agent, showing searches and text as they arrive. Return (answer, searches, report data)."""
    progress = st.empty()
    cancel = cancel_button()
    status = progress.status("Thinking...")
    live = st.empty()
    result = {}

    def on_event(event, data):
        if event == "text":
            live.markdown(clean(data))
        elif event == "note":
            live.empty()
            if data:
                status.text(data)
        elif event == "report":
            result["report"] = data
            status.update(label="Laying out results...")
        elif event == "search_start":
            status.update(label=f"Searching: {data}")
        elif event == "search_done":
            cached = " (cached)" if data["cached"] else ""
            status.text(f"{data['query']} - {len(data['results'])} results{cached}")
            status.update(label="Reading results...")

    try:
        answer, searches = run_agent(
            provider, history, on_event, instructions=instructions, report=report, extra_tools=extra_tools
        )
        return answer, searches, result.get("report")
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

def feature_tab(provider, feature, business, area, details, context):
    """One tab: an optional text box, a button, and the last result."""
    extra = st.text_area(feature.EXTRA_LABEL, key=f"extra-{feature.NAME}") if feature.EXTRA_LABEL else ""
    # A feature can offer checkboxes: OPTIONS = {key: (label, on by default, help)}.
    options = {
        key: st.checkbox(label, value=on, key=f"option-{feature.NAME}-{key}", help=tip)
        for key, (label, on, tip) in getattr(feature, "OPTIONS", {}).items()
    }
    saved = st.session_state.setdefault("results", {})
    if st.button(feature.BUTTON, key=f"run-{feature.NAME}", type="primary"):
        if not business.strip() or not area.strip():
            st.warning("Fill in your business and neighborhood first.")
            return
        question = feature.build_question(business, area, extra)
        question += f"\n\n{context}"
        if details.strip():
            question += f"\n\nMore about my business or idea, in my own words: {details.strip()}"
        instructions, extra_tools = instructions_for(feature.NAME), getattr(feature, "TOOLS", ())
        if options:  # the feature turns its options into instructions and tools
            more, extra_tools = feature.configure(options)
            instructions += more
        try:
            answer, searches, report = answer_live(
                provider, [{"role": "user", "content": question}], instructions, feature.Report, extra_tools
            )
        except anthropic.APIError as error:
            st.error(f"{provider} API error: {error.message}")
            return
        if report and hasattr(feature, "after_run"):
            report = feature.after_run(report, business, area, options, searches)
        saved[feature.NAME] = {
            "content": answer, "searches": searches, "report": report, "feature": feature.NAME,
            "for": f"{business}, {area}", "details": details.strip(),
        }
    if feature.NAME in saved:
        st.caption(f"For {saved[feature.NAME]['for']}")
        render(saved[feature.NAME])
        if feature.NAME == "feasibility" and saved[feature.NAME]["report"]:
            plan_and_follow_up(provider, saved[feature.NAME])


def plan_and_follow_up(provider, saved):
    """Under the feasibility results: a business plan built from them, and a chat about both."""
    context = (
        f"The owner's idea: {saved['for']}.\nIn their words: {saved['details'] or 'not given'}\n\n"
        f"Feasibility results (JSON):\n{json.dumps(saved['report'], indent=1)}"
    )
    st.divider()
    st.markdown("### Business plan")
    if st.button("Turn this into a business plan", key="make-plan"):
        try:
            plan, _, _ = answer_live(
                provider, [{"role": "user", "content": "Write my one-page business plan."}],
                f"{instructions_for('business_plan')}\n\n{context}",
            )
        except anthropic.APIError as error:
            st.error(f"{provider} API error: {error.message}")
        else:
            saved["plan"] = plan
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
        if saved.get("plan"):
            context += f"\n\nBusiness plan:\n{saved['plan']}"
        history = [{"role": m["role"], "content": m["content"]} for m in chat]
        with st.chat_message("assistant"):
            try:
                answer, searches, _ = answer_live(
                    provider, history + [{"role": "user", "content": question}],
                    f"{instructions_for('follow_up')}\n\n{context}",
                )
            except anthropic.APIError as error:
                st.error(f"{provider} API error: {error.message}")
                return
            st.markdown(clean(answer))
        chat += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]


def chat_tab(provider):
    st.session_state.setdefault("messages", [])
    conversation = st.container()
    question = st.chat_input(config.INPUT_HINT, key="ask-anything")
    with conversation:
        for past in st.session_state.messages:
            with st.chat_message(past["role"]):
                render(past)
        if not question:
            return
        user_message = {"role": "user", "content": question}
        with st.chat_message("user"):
            render(user_message)
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
        with st.chat_message("assistant"):
            try:
                answer, searches, _ = answer_live(provider, history + [user_message])
            except anthropic.APIError as error:
                st.error(f"{provider} API error: {error.message}")
            else:
                reply = {"role": "assistant", "content": answer, "searches": searches}
                st.session_state.messages += [user_message, reply]
                render(reply)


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
            found, _ = read_business(provider, link, on_event)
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
    context = "I already run this business; it is open now."
    if website.strip():
        context += f" Our link: {website.strip()} (search it to learn what we sell and charge)."
    # A running business looks for events first; a new idea for it is the last tab.
    order = [f for f in FEATURES if f.NAME != "feasibility"] + [f for f in FEATURES if f.NAME == "feasibility"]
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
    context = "This is an idea: the business is not open yet, so read \"I run\" as \"I plan to run\"."
    order, labels = FEATURES, {}
st.caption("Tip: tap the microphone on your keyboard, or use dictation on your Mac, to talk instead of typing.")

# key + on_change make the tabs stateful, so a button (like "Draft outreach for this") can switch tabs.
extra_tabs = ["Ask anything"] if config.SHOW_ASK_ANYTHING else []
tabs = st.tabs([labels.get(f.NAME, f.TITLE) for f in order] + extra_tabs, key="active_tab", on_change="rerun")
for tab, feature in zip(tabs, order):
    with tab:
        feature_tab(provider, feature, business, area, details, context)
if config.SHOW_ASK_ANYTHING:
    with tabs[-1]:
        chat_tab(provider)
