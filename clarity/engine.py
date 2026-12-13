"""Runs any job: builds the request, picks the tools, runs the agent, checks the report against its sources."""
from . import config, grounding
from .agent import run
from .jobs import JOBS
from .jobs.base import RunInfo


def run_job(name, business, extra="", options=None, earlier=None, **agent_args):
    """Run the job called name for this Business. Return the agent's Result, with its report checked.

    extra: what the owner typed in the job's own box. options: {key: on} for the job's switches.
    earlier: other jobs' reports by name, for jobs that build on them (Outreach uses Competitors).
    agent_args go to agent.run: provider, on_event, cancel, search.
    """
    job = JOBS[name]
    options = {k: bool((options or {}).get(k, o.default)) for k, o in job.options.items()}
    on = [o for k, o in job.options.items() if options[k]]

    question = f"{job.question(business, extra)}\n\n{business.context()}"
    if job.uses and (more := job.uses(earlier or {})):
        question += f"\n\n{more}"
    instructions = config.prompt(job.prompt or job.name)
    if hints := [o.hint for o in on if o.hint]:
        instructions += "\n\nExtra for this run:\n" + "\n".join(f"- {hint}" for hint in hints)
    tool_names = list(job.tools) + [t for o in on for t in o.tools]

    result = run(
        [{"role": "user", "content": question}], instructions=instructions, tool_names=tool_names,
        report=job.report, max_rounds=job.max_rounds, fresh=options.get("watch", False), **agent_args,
    )
    if result.report:
        checked = grounding.check(result.report, result.searches)
        result.report = job.finish(checked, RunInfo(business, options, result.searches))
    return result
