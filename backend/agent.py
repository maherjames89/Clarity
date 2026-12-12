"""The agent loop. No screen code here, so the app, a script or an eval can all call run_agent."""
from datetime import date

from . import config
from .llm import make_client, model_id
from .search import tavily_search
from .tools import build_tools


def run_agent(
    provider, history, on_event=lambda event, data: None, search=tavily_search, instructions="", report=None,
    extra_tools=(),
):
    """Run one user turn. Return (answer, searches).

    instructions is added to the system prompt (used by the features).
    report is a pydantic model for structured results; they arrive as a "report" event.
    extra_tools is either a list of tool names, such as "deep_research" (see tools.py), or
    extra_tools(emit, searches), which returns a feature's own tools (see market_tools.py).

    on_event receives progress as it happens:
      "text"         the text written so far in the current reply
      "note"         a finished reply that leads to a tool call, so it is not the answer
      "search_start" the query
      "search_done"  {"query", "cached", "results"}
      "usage"        token counts for one reply
      "report"       the structured results, as a dict
    """
    searches = []

    def emit(event, data):
        if event == "search_done":
            searches.append(data)
        on_event(event, data)

    params = {}
    # Retry a refused request on a fallback model (Anthropic only; Haiku has no server-side fallback).
    if provider == "Anthropic" and "haiku" not in config.MODEL:
        params = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}

    if callable(extra_tools):
        tools = build_tools(emit, search, report) + extra_tools(emit, searches)
    else:
        tools = build_tools(emit, search, report, extra_tools or ())

    system = f"{config.PROMPT_FILE.read_text()}\nToday is {date.today():%A, %B %d, %Y}.\n\n{instructions}"
    if report is not None:
        system += (
            "\n\nWhen you have the facts, call show_results once with everything you found, "
            'using "not found" for anything the sources don\'t say. Then reply with one short sentence.'
        )

    runner = make_client(provider).beta.messages.tool_runner(
        model=model_id(provider),
        max_tokens=config.MAX_TOKENS,
        system=system,
        tools=tools,
        messages=history,
        thread=False,  # send the full history; OpenRouter has no server-side threads
        max_iterations=config.MAX_TOOL_ROUNDS + 2,  # search rounds, show_results, then one answer
        stream=True,
        **params,
    )
    message = None
    for turn, stream in enumerate(runner, start=1):
        text = ""
        for delta in stream.text_stream:
            text += delta
            emit("text", text)
        message = stream.get_final_message()
        emit("usage", message.usage)
        if message.stop_reason == "tool_use":
            emit("note", text)
        if turn == config.MAX_TOOL_ROUNDS and report is None:  # the next request has to answer without searching
            runner.set_messages_params(lambda p: {**p, "tool_choice": {"type": "none"}})
        elif turn == config.MAX_TOOL_ROUNDS + 1:  # last request: no more tools
            runner.set_messages_params(lambda p: {**p, "tool_choice": {"type": "none"}})

    if message.stop_reason == "refusal":
        return "The model declined to answer this request.", searches
    answer = "".join(b.text for b in message.content if b.type == "text")
    if message.stop_reason == "max_tokens":
        answer += "\n\n_(Answer cut off at the length limit.)_"
    return answer or "_(No answer returned.)_", searches
