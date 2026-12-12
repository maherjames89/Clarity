"""Deeper Tavily tools for the Market feature: Extract, Map, Crawl and Research.

build() returns the tools for the options ticked on the screen. Each tool reports itself like a search
("search_start", then "search_done" with title, url, snippet), so the app lists it under Searches and the
evals count its pages as sources.
"""
import json
import os
import threading
import time
from urllib.parse import urlparse

from anthropic import beta_tool
from tavily import TavilyClient

from .. import config

CACHE_FILE = config.ROOT / "tavily_cache_market.json"
PAGE_CHARS = 2500  # how much of each page Claude reads
REPORT_CHARS = 8000  # how much of a research report Claude reads
RESEARCH_WAIT = 360  # seconds before giving up on a research report
NOTHING = "Nothing found. Carry on without it."

_lock = threading.Lock()


def _read_cache():
    return json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}


def _cached(key, fetch, fresh):
    """Return (value, was_cached). fresh skips the saved copy, for the price watch."""
    with _lock:
        cache = _read_cache()
    if key in cache and not fresh:
        return cache[key], True
    value = fetch()
    if value:
        with _lock:  # re-read so we don't drop entries saved while we were fetching
            cache = _read_cache()
            cache[key] = value
            temp = CACHE_FILE.with_suffix(".tmp")
            temp.write_text(json.dumps(cache, indent=2))
            temp.replace(CACHE_FILE)
    return value, False


def _site(url):
    host = urlparse(str(url).strip()).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def _pages(results):
    """Tavily pages as the title, url, snippet the rest of the app uses."""
    return [
        {"title": _site(r["url"]), "url": r["url"], "snippet": r["raw_content"][:PAGE_CHARS]}
        for r in results
        if r.get("raw_content")
    ]


def build(emit, searches, options):
    """emit(event, data) reports progress. searches is the live list of this run's finished searches."""
    client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    fresh = bool(options.get("watch"))

    def refused(url):
        """Only read sites that already came up in this run, so a planted link can't send us elsewhere."""
        seen = {_site(r["url"]) for s in searches for r in s["results"]}
        if not str(url).startswith(("https://", "http://")) or _site(url) not in seen:
            return "That site has not appeared in your results. Search for it first, then use the URL you get."
        return None

    def run(label, key, fetch):
        emit("search_start", label)
        try:
            results, cached = _cached(key, fetch, fresh)
        except Exception:  # a failed page must not stop the run
            results, cached = [], False
        emit("search_done", {"query": label, "cached": cached, "results": results})
        return json.dumps(results) if results else NOTHING

    @beta_tool
    def read_page(url: str, looking_for: str) -> str:
        """Read one web page and return the parts about what you are looking for.

        Use it on a competitor's own menu, pricing or services page to get exact prices.

        Args:
            url: A page from your search results, or another page on a site that appeared in them.
            looking_for: What to find on the page, for example "cupcake prices".
        """
        if problem := refused(url):
            return problem

        def fetch():
            response = client.extract(urls=[url], query=looking_for, chunks_per_source=3, timeout=60)
            return _pages(response["results"])

        return run(f"Read page: {url}", f"extract|{url}|{looking_for}", fetch)

    @beta_tool
    def site_pages(url: str, looking_for: str) -> str:
        """List the pages of a website, to find the one with the menu, prices or services.

        Args:
            url: The home page of a site that appeared in your search results.
            looking_for: The kind of page you want, for example "menu and pricing pages".
        """
        if problem := refused(url):
            return problem

        def fetch():
            response = client.map(url, instructions=looking_for, limit=20, timeout=60)
            return [{"title": urlparse(u).path or "/", "url": u, "snippet": ""} for u in response["results"]]

        return run(f"Map site: {url}", f"map|{url}|{looking_for}", fetch)

    @beta_tool
    def crawl_site(url: str, looking_for: str) -> str:
        """Read several pages of one website at once and return the parts about what you are looking for.

        Use it when a competitor's prices, hours or offers are spread over its site.

        Args:
            url: The home page of a site that appeared in your search results.
            looking_for: What to find, for example "prices, opening hours and delivery options".
        """
        if problem := refused(url):
            return problem

        def fetch():
            response = client.crawl(
                url, instructions=looking_for, max_depth=1, limit=6, chunks_per_source=3,
                allow_external=False, timeout=120,
            )
            return _pages(response["results"])

        return run(f"Crawl site: {url}", f"crawl|{url}|{looking_for}", fetch)

    @beta_tool
    def deep_research(question: str) -> str:
        """Get a sourced research report on one question. Slow, so call it once.

        Args:
            question: One clear question, for example "What is the demand for cupcakes in Ballard, Seattle, and how is it changing?".
        """
        label = f"Deep research: {question}"
        emit("search_start", label)

        def fetch():
            request_id = client.research(input=question, model="mini")["request_id"]
            deadline = time.time() + RESEARCH_WAIT
            while time.time() < deadline:
                response = client.get_research(request_id)
                if response["status"] == "completed":
                    sources = [{"title": s.get("title") or _site(s["url"]), "url": s["url"], "snippet": ""}
                               for s in response.get("sources") or [] if s.get("url")]
                    return {"report": str(response["content"])[:REPORT_CHARS], "sources": sources}
                if response["status"] == "failed":
                    return None
                time.sleep(5)
            return None

        try:
            found, cached = _cached(f"research|{question}", fetch, fresh)
        except Exception:
            found, cached = None, False
        emit("search_done", {"query": label, "cached": cached, "results": found["sources"] if found else []})
        return json.dumps(found) if found else NOTHING

    tools = []
    if options.get("extract"):
        tools.append(read_page)
    if options.get("explore"):
        tools += [site_pages, crawl_site]
    if options.get("research"):
        tools.append(deep_research)
    return tools
