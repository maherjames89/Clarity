"""The tools Claude can call. To add one, write another @beta_tool function and return it in the list."""
import json

from anthropic import beta_tool

from .search import tavily_search


def build_tools(emit, search=tavily_search):
    """Make the tools for one request. emit(event, data) reports progress to the caller.

    search(query) returns (results, was_cached). Evals pass their own to control what Claude sees.
    """

    @beta_tool
    def web_search(query: str) -> str:
        """Search the web for current information.

        Args:
            query: The search query.
        """
        emit("search_start", query)
        results, cached = search(query)
        emit("search_done", {"query": query, "cached": cached, "results": results})
        return json.dumps(results)

    return [web_search]
