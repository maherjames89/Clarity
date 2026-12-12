"""The tools Claude can call. To add one, write another @beta_tool function and return it in the list."""
import json

from anthropic import beta_tool

from .search import local_sentiment as _local_sentiment
from .search import tavily_research, tavily_search


def build_tools(emit, search=tavily_search, report=None, extra=()):
    """Make the tools for one request. emit(event, data) reports progress to the caller.

    search(query, sites=None) returns (results, was_cached). Evals pass their own to control what Claude sees.
    report is a pydantic model: if given, Claude also gets show_results to hand back structured results.
    extra names more tools to offer: "deep_research", "local_sentiment".
    """

    @beta_tool
    def web_search(query: str, sites: list[str] | None = None) -> str:
        """Search the web for current information.

        Args:
            query: The search query.
            sites: Optional. Only return results from these domains, for example
                ["instagram.com", "facebook.com"] for social posts or ["lu.ma", "eventbrite.com", "meetup.com"]
                for event listings. Leave empty to search the whole web.
        """
        # Tavily rejects a domain without its ending ("eventbrite"), so keep only real domains.
        sites = [site.strip() for site in sites or [] if "." in str(site)]
        emit("search_start", f"{query}  [{', '.join(sites)}]" if sites else query)
        try:
            # Evals may pass a stand-in search that takes only a query, so sites goes to the real search only.
            results, cached = search(query, sites=sites) if sites and search is tavily_search else search(query)
        except Exception:
            if not sites:
                emit("search_done", {"query": query, "cached": False, "results": []})
                return "The search failed. Try different words."
            results, cached = search(query)  # the site filter was the problem: search the whole web instead
        emit("search_done", {"query": query, "cached": cached, "results": results})
        return json.dumps(results)

    @beta_tool
    def deep_research(question: str) -> str:
        """Run Tavily Research: a multi-step web research task that returns a cited report. Takes a minute or two,
        so ask one broad question that covers everything you need, and run your other searches alongside it.

        Args:
            question: The full research question, with the place and any details.
        """
        label = f"Deep research: {question}"
        emit("search_start", label)
        try:
            result, cached = tavily_research(question)
        except Exception as error:  # tell Claude, so it falls back to web_search
            emit("search_done", {"query": label, "cached": False, "results": []})
            return f"Research did not finish ({error}). Use web_search instead."
        emit("search_done", {"query": label, "cached": cached, "results": result["sources"]})
        return json.dumps(result)

    @beta_tool
    def local_sentiment(query: str) -> str:
        """Search Reddit, Nextdoor, Yelp and social media for what local people say: wants, complaints, opinions.

        Args:
            query: What to look for, with the place, e.g. "gluten-free cupcakes Seattle".
        """
        label = f"Local opinions: {query}"
        emit("search_start", label)
        results, cached = _local_sentiment(query)
        emit("search_done", {"query": label, "cached": cached, "results": results})
        return json.dumps(results)

    tools = [web_search]
    tools += [{"deep_research": deep_research, "local_sentiment": local_sentiment}[name] for name in extra]
    if report is not None:

        def show_results(**data):
            emit("report", report.model_validate(data).model_dump())
            return "Shown to the user. Now reply with one short sentence and nothing else."

        tools.append(beta_tool(
            show_results,
            name="show_results",
            description="Show your final results to the user as cards and tables. Call it once, after searching.",
            input_schema=report,
        ))
    return tools
