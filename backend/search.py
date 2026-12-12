"""Tavily calls with a local JSON cache, safe to call from several threads."""
import json
import os
import threading
import time

from tavily import TavilyClient

from . import config

_lock = threading.Lock()


def _read_cache():
    return json.loads(config.CACHE_FILE.read_text()) if config.CACHE_FILE.exists() else {}


def _cached(key, fetch):
    """Return (value, was_cached). fetch() runs only on a miss; its result is saved."""
    with _lock:
        cache = _read_cache()
    if key in cache:
        return cache[key], True
    value = fetch()
    with _lock:  # re-read so we don't drop entries saved while we were fetching
        cache = _read_cache()
        cache[key] = value
        temp = config.CACHE_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps(cache, indent=2))
        temp.replace(config.CACHE_FILE)
    return value, False


def _client():
    return TavilyClient(api_key=os.environ["TAVILY_API_KEY"])


def _trim(results, chars):
    return [{"title": r["title"], "url": r["url"], "snippet": r["content"][:chars]} for r in results]


def tavily_search(query, sites=None):
    """Web search. Return (results, was_cached). sites, if given, limits results to those domains (e.g. eventbrite.com)."""
    sites = sorted(sites or [])
    # The settings are part of the key, so changing them doesn't return old results.
    key = f"{config.SEARCH_DEPTH}|{config.SEARCH_MAX_RESULTS}|{config.SNIPPET_CHARS}|{query}"
    if sites:
        key += f"|sites={','.join(sites)}"

    def fetch():
        response = _client().search(
            query, max_results=config.SEARCH_MAX_RESULTS, search_depth=config.SEARCH_DEPTH, timeout=30,
            **({"include_domains": sites} if sites else {}),
        )
        return _trim(response["results"], config.SNIPPET_CHARS)

    return _cached(key, fetch)


def local_sentiment(query):
    """Search social and review sites for what locals say. Return (results, was_cached)."""

    def fetch():
        response = _client().search(
            query, max_results=8, search_depth="advanced", include_domains=config.SENTIMENT_SITES, timeout=30
        )
        return _trim(response["results"], 600)

    return _cached(f"sentiment|{query}", fetch)


def tavily_research(question):
    """Tavily Research: multi-step research with a cited report.

    Return ({"report", "sources": [{"title", "url", "snippet"}]}, was_cached). Raises on failure or timeout.
    """

    def fetch():
        client = _client()
        task = client.research(input=question, model=config.RESEARCH_MODEL)
        deadline = time.time() + config.RESEARCH_TIMEOUT
        while True:
            response = client.get_research(task["request_id"])
            if response["status"] == "completed":
                break
            if response["status"] == "failed":
                raise RuntimeError(f"Tavily research failed: {response.get('error', 'unknown error')}")
            if time.time() > deadline:
                raise TimeoutError("Tavily research took too long")
            time.sleep(4)
        sources = [
            {"title": s.get("title") or s["url"], "url": s["url"], "snippet": ""} for s in response.get("sources", [])
        ]
        return {"report": response["content"][:8000], "sources": sources}

    return _cached(f"research|{config.RESEARCH_MODEL}|{question}", fetch)


def tavily_extract(url):
    """Read one page with Tavily Extract. Return (text, was_cached); text is "" if the page can't be read."""

    def fetch():
        response = _client().extract(url, format="text", timeout=30)
        pages = response.get("results") or []
        return pages[0].get("raw_content", "")[:6000] if pages else ""

    return _cached(f"extract|{url}", fetch)


def page_images(urls):
    """Image links found on each page, read with one Tavily Extract call for all pages not yet cached.

    Return {url: [image urls]}; a page that can't be read gets [].
    """
    urls = [u for u in dict.fromkeys(urls) if str(u).startswith(("http://", "https://"))][:20]
    with _lock:
        cache = _read_cache()
    found = {u: cache[f"images|{u}"] for u in urls if f"images|{u}" in cache}
    missing = [u for u in urls if u not in found]
    if not missing:
        return found
    response = _client().extract(missing, include_images=True, timeout=30)
    fresh = {u: [] for u in missing}
    by_page = {u.rstrip("/"): u for u in missing}  # Tavily may add or drop a trailing slash
    for page in response.get("results") or []:
        asked = by_page.get(str(page.get("url", "")).rstrip("/"))
        if asked:
            fresh[asked] = (page.get("images") or [])[:15]
    with _lock:  # re-read so we don't drop entries saved while we were fetching
        cache = _read_cache()
        cache.update({f"images|{u}": images for u, images in fresh.items()})
        temp = config.CACHE_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps(cache, indent=2))
        temp.replace(config.CACHE_FILE)
    return {**found, **fresh}
