"""Front end: the Streamlit chat screen. The agent lives in backend/."""
import os

import anthropic
import streamlit as st

from backend.agent import run_agent
from backend import config
from backend.llm import model_id


def clean(text):
    # No images: a malicious search result could use an image URL to leak chat data. "$" is escaped to avoid LaTeX.
    return text.replace("![", "[").replace("$", "\\$")


def render(message):
    st.markdown(clean(message["content"]))
    if message.get("searches"):
        with st.expander(f"Searches ({len(message['searches'])})"):
            for search in message["searches"]:
                st.text(search["query"] + (" (cached)" if search["cached"] else ""))
                for r in search["results"]:
                    st.markdown(f"- [{r['title']}]({r['url']})")


def answer_live(provider, history):
    """Run the agent, showing searches and text as they arrive. Return (answer, searches)."""
    progress = st.empty()
    status = progress.status("Thinking...")
    live = st.empty()

    def on_event(event, data):
        if event == "text":
            live.markdown(clean(data))
        elif event == "note":
            live.empty()
            if data:
                status.text(data)
        elif event == "search_start":
            status.update(label=f"Searching: {data}")
        elif event == "search_done":
            cached = " (cached)" if data["cached"] else ""
            status.text(f"{data['query']} - {len(data['results'])} results{cached}")
            status.update(label="Reading results...")

    try:
        return run_agent(provider, history, on_event)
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

st.session_state.setdefault("messages", [])
for past in st.session_state.messages:
    with st.chat_message(past["role"]):
        render(past)

if question := st.chat_input(config.INPUT_HINT):
    user_message = {"role": "user", "content": question}
    with st.chat_message("user"):
        render(user_message)
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    with st.chat_message("assistant"):
        try:
            answer, searches = answer_live(provider, history + [user_message])
        except anthropic.APIError as error:
            st.error(f"{provider} API error: {error.message}")
        else:
            reply = {"role": "assistant", "content": answer, "searches": searches}
            st.session_state.messages += [user_message, reply]
            render(reply)
