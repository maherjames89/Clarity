"""Run the price watch without the app, for a weekly scheduled job.

    .venv/bin/python -m backend.features.market_watch "Cupcake shop" "Ballard, Seattle"

The first run saves a baseline. Later runs print what changed since the last one.
"""
import os
import sys

from tavily import TavilyClient

from .. import config
from ..agent import run_agent
from . import competitors, instructions_for

OPTIONS = {"extract": True, "watch": True}


def fresh_search(query):
    """Search without the local cache, so a later run sees today's web."""
    response = TavilyClient(api_key=os.environ["TAVILY_API_KEY"]).search(
        query, max_results=config.SEARCH_MAX_RESULTS, search_depth=config.SEARCH_DEPTH, timeout=30
    )
    results = [
        {"title": r["title"], "url": r["url"], "snippet": r["content"][: config.SNIPPET_CHARS]}
        for r in response["results"]
    ]
    return results, False


def check(business, area, provider=None):
    """Run the market check and return the report with its "watch" part, or None if no report came back."""
    provider = provider or config.available_providers()[0]
    more, tools = competitors.configure(OPTIONS)
    found = {}

    def on_event(event, data):
        if event == "report":
            found.update(data)

    question = competitors.build_question(business, area, "")
    _, searches = run_agent(
        provider, [{"role": "user", "content": question}], on_event, fresh_search,
        instructions_for(competitors.NAME) + more, competitors.Report, tools,
    )
    return competitors.after_run(found, business, area, OPTIONS, searches) if found else None


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    report = check(sys.argv[1], sys.argv[2])
    if not report:
        sys.exit("No report came back. Try again.")
    watch = report["watch"]
    if not watch["since"]:
        print(f"Baseline saved for {len(report['competitors'])} competitors.")
    elif not watch["changes"]:
        print(f"No changes since {watch['since']}.")
    else:
        print(f"Changes since {watch['since']}:")
        for change in watch["changes"]:
            print(f"- {change}")


if __name__ == "__main__":
    main()
