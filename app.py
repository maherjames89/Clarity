"""Front end: the Streamlit chat screen. The agent lives in backend/."""
import os

import anthropic
import streamlit as st

from backend.agent import run_agent
from backend.features import FEATURES, instructions_for
from backend import config
from backend.llm import model_id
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


def answer_live(provider, history, instructions="", report=None, extra_tools=None):
    """Run the agent, showing searches and text as they arrive. Return (answer, searches, report data)."""
    progress = st.empty()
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
        progress.empty()
        live.empty()


st.title(config.APP_TITLE)

available = config.available_providers()
if not available or not os.environ.get("TAVILY_API_KEY"):
    st.error("Add TAVILY_API_KEY and ANTHROPIC_API_KEY or OPENROUTER_API_KEY to .env (see .env.example).")
    st.stop()

provider = st.sidebar.radio("Provider", available)
st.sidebar.caption(f"Model: {model_id(provider)}")

def feature_tab(provider, feature, business, area):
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
        instructions, extra_tools = instructions_for(feature.NAME), None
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
            "for": f"{business}, {area}",
        }
    if feature.NAME in saved:
        st.caption(f"For {saved[feature.NAME]['for']}")
        render(saved[feature.NAME])


def chat_tab(provider):
    st.session_state.setdefault("messages", [])
    conversation = st.container()
    question = st.chat_input(config.INPUT_HINT)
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


business = st.text_input("Your business", placeholder="Cupcake shop")
area = st.text_input("Neighborhood", placeholder="Ballard, Seattle")

*tabs, ask = st.tabs([f.TITLE for f in FEATURES] + ["Ask anything"])
for tab, feature in zip(tabs, FEATURES):
    with tab:
        feature_tab(provider, feature, business, area)
with ask:
    chat_tab(provider)
