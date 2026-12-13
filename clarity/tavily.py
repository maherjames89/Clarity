"""The Tavily layer: the only code that talks to Tavily. One client, one cache, one shape for results.

Every function returns (pages, was_cached), where pages is a list of {"title", "url", "snippet"}, except
research() (a report and its sources) and page_images(). They raise on failure; the tools layer catches.
"""
import os
import time
from datetime import date, timedelta
from urllib.parse import urlparse

from tavily import TavilyClient

from . import config
from .cache import cached

_client = None


def client():
    global _client
    if _client is None:
        _client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    return _client


def site(url):
    """The domain of a URL, without "www."."""
    host = urlparse(str(url).strip()).netloc.lower()
    return host.removeprefix("www.")


def _results(response, chars):
    return [
        {"title": r.get("title") or site(r["url"]), "url": r["url"], "snippet": (r.get("content") or "")[:chars]}
        for r in response.get("results") or []
        if r.get("url")
    ]


def _pages(response, chars=config.PAGE_CHARS):
    """Extract and Crawl results: the page text instead of a search snippet."""
    return [
        {"title": site(r["url"]), "url": r["url"], "snippet": r["raw_content"][:chars]}
        for r in response.get("results") or []
        if r.get("url") and r.get("raw_content")
    ]


def search(query, sites=None, fresh=False):
    """Web search, limited to sites (domains such as eventbrite.com) if given."""
    sites = sorted({s.strip().lower() for s in sites or [] if "." in str(s)})  # Tavily rejects "eventbrite"
    settings = f"{config.SEARCH_DEPTH}|{config.SEARCH_MAX_RESULTS}|{config.SNIPPET_CHARS}"
    key = f"{settings}|{query}|{','.join(sites)}"

    def fetch():
        response = client().search(
            query, search_depth=config.SEARCH_DEPTH, max_results=config.SEARCH_MAX_RESULTS, timeout=30,
            **({"include_domains": sites} if sites else {}),
        )
        return _results(response, config.SNIPPET_CHARS)

    return cached("search", key, fetch, fresh)


def _recent(kind, query, sites, days, max_results, fresh):
    """An in-depth search of these sites, only for pages published in the last days, with longer snippets."""
    since = (date.today() - timedelta(days=days)).isoformat()

    def fetch():
        response = client().search(
            query, search_depth="advanced", max_results=max_results, include_domains=sites, start_date=since,
            timeout=30,
        )
        return _results(response, 600)

    return cached(kind, f"{days}|{query}", fetch, fresh)


def sentiment(query, fresh=False):
    """What locals say on review sites, forums and social media, from the last SENTIMENT_DAYS."""
    return _recent("sentiment", query, config.SENTIMENT_SITES, config.SENTIMENT_DAYS, 8, fresh)


def social(query, fresh=False):
    """Public social media posts from the last SOCIAL_DAYS, such as an organizer's vendor calls."""
    return _recent("social", query, config.SOCIAL_SITES, config.SOCIAL_DAYS, 6, fresh)


def extract(url, looking_for="", fresh=False):
    """Read one page. With looking_for, only the parts about it come back, which is shorter and faster to read;
    without, the first 6000 characters of the whole page."""

    def fetch():
        if looking_for:
            return _pages(client().extract([url], query=looking_for, chunks_per_source=3, timeout=60))
        return _pages(client().extract([url], format="text", timeout=60), chars=6000)

    return cached("extract", f"{url}|{looking_for}", fetch, fresh)


def map_site(url, looking_for, fresh=False):
    """List up to 20 pages of a website, best matches for looking_for first."""

    def fetch():
        response = client().map(url, instructions=looking_for, limit=20, timeout=60)
        return [{"title": urlparse(u).path or "/", "url": u, "snippet": ""} for u in response.get("results") or []]

    return cached("map", f"{url}|{looking_for}", fetch, fresh)


def crawl(url, looking_for, fresh=False):
    """Read up to 6 pages of one website and return the parts about looking_for."""

    def fetch():
        response = client().crawl(
            url, instructions=looking_for, max_depth=1, limit=6, chunks_per_source=3, allow_external=False,
            timeout=120,
        )
        return _pages(response)

    return cached("crawl", f"{url}|{looking_for}", fetch, fresh)


def research(question, fresh=False):
    """Tavily Research: a multi-step task that returns {"report", "sources"}. Slow: polls until done."""

    def fetch():
        request_id = client().research(input=question, model=config.RESEARCH_MODEL)["request_id"]
        deadline = time.time() + config.RESEARCH_TIMEOUT
        while time.time() < deadline:
            response = client().get_research(request_id)
            if response["status"] == "completed":
                sources = [
                    {"title": s.get("title") or site(s["url"]), "url": s["url"], "snippet": ""}
                    for s in response.get("sources") or [] if s.get("url")
                ]
                return {"report": str(response["content"])[:config.REPORT_CHARS], "sources": sources}
            if response["status"] == "failed":
                raise RuntimeError(response.get("error") or "Tavily research failed")
            time.sleep(4)
        raise TimeoutError("Tavily research took too long")

    return cached("research", f"{config.RESEARCH_MODEL}|{question}", fetch, fresh)


def page_images(urls):
    """Image links on each page, from one Extract call for all pages not yet cached. Return {url: [image urls]}."""
    urls = [u for u in dict.fromkeys(urls) if str(u).startswith(("http://", "https://"))][:20]
    found, missing = {}, []
    for url in urls:
        images, was_cached = cached("images", url, lambda: None)  # a lookup only: fetch() returns nothing
        if was_cached:
            found[url] = images
        else:
            missing.append(url)
    if not missing:
        return found
    response = client().extract(missing, include_images=True, timeout=30)
    fresh = {u: [] for u in missing}
    asked = {u.rstrip("/"): u for u in missing}  # Tavily may add or drop a trailing slash
    for page in response.get("results") or []:
        url = asked.get(str(page.get("url", "")).rstrip("/"))
        if url:
            fresh[url] = (page.get("images") or [])[:15]
    for url, images in fresh.items():
        cached("images", url, lambda images=images: images or ["none"])  # save "none" so it isn't fetched again
    return {**found, **{u: images for u, images in fresh.items()}}
