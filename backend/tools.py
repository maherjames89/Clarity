"""The tools Claude can call. To add one, write another @beta_tool function and return it in the list."""
import json

from anthropic import beta_tool

from .search import tavily_search


def build_tools(emit, search=tavily_search, report=None):
    """Make the tools for one request. emit(event, data) reports progress to the caller.

    search(query) returns (results, was_cached). Evals pass their own to control what Claude sees.
    report is a pydantic model: if given, Claude also gets show_results to hand back structured results.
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

    tools = [web_search]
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
