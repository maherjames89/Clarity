"""After a feasibility check: a one-page business plan built on its results, and follow-up questions about both."""
import json

from . import config
from .agent import run


def _context(business, report, plan=""):
    text = (
        f"The owner's idea: {business.name}, {business.area}.\nIn their words: {business.details or 'not given'}\n\n"
        f"Feasibility results (JSON):\n{json.dumps(report, indent=1)}"
    )
    return text + (f"\n\nBusiness plan:\n{plan}" if plan else "")


def write_plan(business, report, **agent_args):
    """Return the plan as markdown. agent_args go to agent.run: provider, on_event, cancel."""
    result = run(
        [{"role": "user", "content": "Write my one-page business plan."}],
        instructions=f"{config.prompt('business_plan')}\n\n{_context(business, report)}", **agent_args,
    )
    return result.answer


def follow_up(business, report, history, question, plan="", **agent_args):
    """Answer a question about the results and plan. history: earlier [{"role", "content"}] turns."""
    result = run(
        history + [{"role": "user", "content": question}],
        instructions=f"{config.prompt('follow_up')}\n\n{_context(business, report, plan)}", **agent_args,
    )
    return result.answer, result.searches
