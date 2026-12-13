"""The tools layer: every tool Claude can call, built on the Tavily layer. A job picks tools by name.

Each tool reports itself the same way ("search_start", then "search_done" with the pages it read), so the
screen can show progress and the grounding check knows every page Claude saw. Tools never raise: a failure
comes back to Claude as a short note, so one bad page doesn't stop the run.
"""
import json
from dataclasses import dataclass, field

from anthropic import beta_tool

from . import tavily

NOTHING = "Nothing found. Carry on without it."


@dataclass
class Context:
    """What the tools of one run share."""

    emit: callable
    searches: list = field(default_factory=list)  # every finished tool call: {"query", "cached", "results"}
    fresh: bool = False  # skip saved answers, for the price watch
    search: callable = None  # evals pass their own search(query) to control what Claude sees

    def call(self, label, fetch):
        """Run one Tavily call with progress events. Return the JSON Claude reads."""
        self.emit("search_start", label)
        try:
            found, was_cached = fetch()
        except Exception:
            found, was_cached = None, False
        pages = found["sources"] if isinstance(found, dict) else found or []
        done = {"query": label, "cached": was_cached, "results": pages}
        self.searches.append(done)
        self.emit("search_done", done)
        return json.dumps(found) if found else NOTHING

    def refused(self, url):
        """Only open sites that already came up in this run, so a planted link can't send Claude elsewhere."""
        seen = {tavily.site(r["url"]) for s in self.searches for r in s["results"]}
        if not str(url).startswith(("https://", "http://")) or tavily.site(url) not in seen:
            return "That site has not appeared in your results. Search for it first, then use the URL you get."
        return None


def web_search(ctx):
    @beta_tool
    def web_search(query: str, sites: list[str] | None = None) -> str:
        """Search the web for current information.

        Args:
            query: The search query.
            sites: Optional. Only return results from these domains, for example
                ["instagram.com", "facebook.com"] for social posts or ["lu.ma", "eventbrite.com", "meetup.com"]
                for event listings. Leave empty to search the whole web.
        """
        if ctx.search:
            return ctx.call(query, lambda: ctx.search(query))
        label = f"{query}  [{', '.join(sites)}]" if sites else query

        def fetch():
            try:
                return tavily.search(query, sites, ctx.fresh)
            except Exception:
                if not sites:
                    raise
                return tavily.search(query, fresh=ctx.fresh)  # the site filter was the problem: search everywhere

        return ctx.call(label, fetch)

    return web_search


def local_sentiment(ctx):
    @beta_tool
    def local_sentiment(query: str) -> str:
        """Search Reddit, Nextdoor, Yelp and social media for what local people say: wants, complaints, opinions.
        Only posts from the last two years come back.

        Args:
            query: What to look for, with the place, e.g. "gluten-free cupcakes Seattle".
        """
        return ctx.call(f"Local opinions: {query}", lambda: tavily.sentiment(query, ctx.fresh))

    return local_sentiment


def organizer_posts(ctx):
    @beta_tool
    def organizer_posts(query: str) -> str:
        """Search an event organizer's recent public posts on Instagram, Facebook, X, Threads and LinkedIn:
        vendor calls, open categories, vendors already featured, dates and whether they take messages.
        Only posts from the last 90 days come back.

        Args:
            query: The organizer or event name with the place, e.g. "Old Stove Gardens Ballard vendors".
        """
        return ctx.call(f"Organizer posts: {query}", lambda: tavily.social(query, ctx.fresh))

    return organizer_posts


def read_page(ctx):
    @beta_tool
    def read_page(url: str, looking_for: str) -> str:
        """Read one web page and return the parts about what you are looking for.

        Use it on a business's own menu, pricing or services page, or an event's own page, for exact details.

        Args:
            url: A page from your search results, or another page on a site that appeared in them.
            looking_for: What to find on the page, for example "cupcake prices" or "vendor fees and deadline".
        """
        if problem := ctx.refused(url):
            return problem
        return ctx.call(f"Read page: {url}", lambda: tavily.extract(url, looking_for, ctx.fresh))

    return read_page


def site_pages(ctx):
    @beta_tool
    def site_pages(url: str, looking_for: str) -> str:
        """List the pages of a website, to find the one with the menu, prices, services or vendor information.

        Args:
            url: The home page of a site that appeared in your search results.
            looking_for: The kind of page you want, for example "menu and pricing pages".
        """
        if problem := ctx.refused(url):
            return problem
        return ctx.call(f"Map site: {url}", lambda: tavily.map_site(url, looking_for, ctx.fresh))

    return site_pages


def crawl_site(ctx):
    @beta_tool
    def crawl_site(url: str, looking_for: str) -> str:
        """Read several pages of one website at once and return the parts about what you are looking for.

        Use it when prices, hours or offers are spread over a site.

        Args:
            url: The home page of a site that appeared in your search results.
            looking_for: What to find, for example "prices, opening hours and delivery options".
        """
        if problem := ctx.refused(url):
            return problem
        return ctx.call(f"Crawl site: {url}", lambda: tavily.crawl(url, looking_for, ctx.fresh))

    return crawl_site


def deep_research(ctx):
    @beta_tool
    def deep_research(question: str) -> str:
        """Run Tavily Research: a multi-step web research task that returns a cited report. Takes a minute or
        more, so call it once with one broad question, and run your other searches alongside it.

        Args:
            question: The full research question, with the place and any details.
        """
        return ctx.call(f"Deep research: {question}", lambda: tavily.research(question, ctx.fresh))

    return deep_research


TOOLS = {
    f.__name__: f
    for f in (web_search, local_sentiment, organizer_posts, read_page, site_pages, crawl_site, deep_research)
}


def build(names, ctx):
    """The tools with these names, in order, without repeats."""
    unknown = set(names) - set(TOOLS)
    if unknown:
        raise ValueError(f"Unknown tools: {sorted(unknown)}")
    return [TOOLS[name](ctx) for name in dict.fromkeys(names)]
