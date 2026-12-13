"""The agent layer: one function that runs Claude with tools. Every job, the business plan and the chat use it.

Our own loop instead of the SDK's tool runner, which runs a turn's tool calls one at a time: here all the calls
Claude makes in one turn run at once, so a round of six searches takes as long as the slowest one.

Progress arrives through on_event(event, data), always on the calling thread, as plain JSON-ready data:
  "text"         the text written so far in the current reply
  "note"         a finished reply that leads to tool calls, so it is not the answer
  "search_start" a label for the tool call, such as the query
  "search_done"  {"query", "cached", "results": [{"title", "url", "snippet"}]}
  "usage"        {"input_tokens", "output_tokens"} for one reply
  "report"       the structured results, as a dict
  "round"        {"n", "max"} as each request starts: n counts up from 1; past max, Claude is handing in results
"""
import queue
import threading
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import date

from pydantic import ValidationError

from . import config, tools
from .llm import client, default_provider, model_id

MAX_PARALLEL = 8  # tool calls run at once
OUT_OF_ROUNDS = "No more searching: you are out of rounds. Call show_results now with what you have found."


class Cancelled(Exception):
    """The caller stopped the run."""


@dataclass
class Result:
    answer: str
    report: dict | None = None
    searches: list = field(default_factory=list)
    usage: dict = field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0})

    @property
    def pages_read(self):
        """How many different pages the tools returned."""
        return len({r["url"] for s in self.searches for r in s["results"] if r.get("url")})


def _system(instructions, report):
    system = f"{config.SYSTEM_PROMPT.read_text()}\nToday is {date.today():%A, %B %d, %Y}.\n\n{instructions}"
    if report is not None:
        system += (
            "\n\nWhen you have the facts, call show_results once with everything you found, "
            'using "not found" for anything the sources don\'t say. Then reply with one short sentence.'
        )
    return system


def _show_results_tool(report):
    return {
        "name": "show_results",
        "description": "Show your final results to the user as cards and tables. Call it once, after searching.",
        "input_schema": report.model_json_schema(),
    }


def run(
    messages, *, instructions="", tool_names=("web_search",), report=None, provider=None, on_event=None,
    max_rounds=None, fresh=False, search=None, cancel=None,
):
    """Run Claude until it answers. Return a Result.

    messages: the conversation, ending with the user's turn.
    report: a pydantic model; Claude hands back structured results through a show_results tool.
    max_rounds: rounds of tool calls before Claude must hand in what it has.
    cancel: a threading.Event; setting it stops the run at the next event with Cancelled.
    fresh: skip saved Tavily answers. search: a stand-in search(query) for evals.
    """
    provider = provider or default_provider()
    max_rounds = max_rounds or config.MAX_TOOL_ROUNDS
    result = Result(answer="")
    main = threading.get_ident()
    waiting = queue.Queue()  # events from tool threads, passed on from the calling thread

    def stop_if_cancelled():
        if cancel is not None and cancel.is_set():
            raise Cancelled()

    def emit(event, data):
        stop_if_cancelled()
        if threading.get_ident() != main:
            waiting.put((event, data))
            return
        if event == "report":
            result.report = data
        if on_event:
            on_event(event, data)

    def pass_on():
        while not waiting.empty():
            emit(*waiting.get())

    ctx = tools.Context(emit=emit, fresh=fresh, search=search)
    result.searches = ctx.searches
    toolset = {tool.name: tool for tool in tools.build(tool_names, ctx)}
    definitions = [tool.to_dict() for tool in toolset.values()]
    if report is not None:
        definitions.append(_show_results_tool(report))

    def run_call(call, turn):
        """One tool call. Return its tool_result block; a failure goes back to Claude as an error."""
        content, failed = "", False
        try:
            if call.name == "show_results":
                data = report.model_validate(call.input).model_dump()
                emit("report", data)
                content = "Shown to the user. Now reply with one short sentence and nothing else."
            elif turn > max_rounds:
                content = OUT_OF_ROUNDS
            elif call.name in toolset:
                content = toolset[call.name].call(call.input)
            else:
                content, failed = f"There is no tool called {call.name}.", True
        except Cancelled:
            raise
        except ValidationError as error:  # Claude fixes the fields and calls again
            content, failed = f"Invalid results, fix these fields and call again:\n{error}", True
        except Exception as error:
            content, failed = f"The tool failed ({type(error).__name__}). Try something else.", True
        block = {"type": "tool_result", "tool_use_id": call.id, "content": content}
        return {**block, "is_error": True} if failed else block

    params = {}
    # Retry a refused request on a fallback model (Anthropic only; Haiku has no server-side fallback).
    if provider == "Anthropic" and "haiku" not in config.MODEL:
        params = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    system = _system(instructions, report)
    messages = list(messages)
    # Search rounds, then up to two rounds to hand in show_results (a search there gets OUT_OF_ROUNDS), then
    # the answer. The last request may not call tools.
    last_turn = max_rounds + (3 if report is not None else 1)

    pool = ThreadPoolExecutor(max_workers=MAX_PARALLEL)
    try:
        for turn in range(1, last_turn + 1):
            emit("round", {"n": turn, "max": max_rounds})
            request = {
                "model": model_id(provider), "max_tokens": config.MAX_TOKENS, "system": system,
                "tools": definitions, "messages": messages, **params,
            }
            if turn == last_turn:
                request["tool_choice"] = {"type": "none"}
            with client(provider).beta.messages.stream(**request) as stream:
                text = ""
                for delta in stream.text_stream:
                    text += delta
                    emit("text", text)
                message = stream.get_final_message()
            usage = {"input_tokens": message.usage.input_tokens, "output_tokens": message.usage.output_tokens}
            result.usage = {k: result.usage[k] + v for k, v in usage.items()}
            emit("usage", usage)

            calls = [block for block in message.content if block.type == "tool_use"]
            if message.stop_reason != "tool_use" or not calls:
                break
            emit("note", text)
            # Every call of this turn at once, then all the results back in one message, in the same order.
            futures = [pool.submit(run_call, call, turn) for call in calls]
            while wait(futures, timeout=0.1).not_done:
                pass_on()
            pass_on()
            messages += [
                {"role": "assistant", "content": message.content},
                {"role": "user", "content": [future.result() for future in futures]},
            ]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)  # a cancelled run doesn't wait for slow research

    if message.stop_reason == "refusal":
        result.answer = "The model declined to answer this request."
        return result
    answer = "".join(b.text for b in message.content if b.type == "text")
    if message.stop_reason == "max_tokens":
        answer += "\n\n_(Answer cut off at the length limit.)_"
    result.answer = answer or "_(No answer returned.)_"
    return result
