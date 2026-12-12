"""Tavily search with a local JSON cache, safe to call from several threads."""
import json
import os
import threading

from tavily import TavilyClient

from . import config

_lock = threading.Lock()


def _read_cache():
    return json.loads(config.CACHE_FILE.read_text()) if config.CACHE_FILE.exists() else {}


def tavily_search(query, sites=None):
    """Return (results, was_cached). sites, if given, limits results to those domains (e.g. instagram.com)."""
    sites = sorted(sites or [])
    # The settings are part of the key, so changing them doesn't return old results.
    key = f"{config.SEARCH_DEPTH}|{config.SEARCH_MAX_RESULTS}|{config.SNIPPET_CHARS}|{query}"
    if sites:
        key += f"|sites={','.join(sites)}"
    with _lock:
        cache = _read_cache()
    if key in cache:
        return cache[key], True

    client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    response = client.search(
        query, max_results=config.SEARCH_MAX_RESULTS, search_depth=config.SEARCH_DEPTH, timeout=30,
        **({"include_domains": sites} if sites else {}),
    )
    results = [
        {"title": r["title"], "url": r["url"], "snippet": r["content"][: config.SNIPPET_CHARS]}
        for r in response["results"]
    ]
    with _lock:  # re-read so we don't drop entries saved while we were searching
        cache = _read_cache()
        cache[key] = results
        temp = config.CACHE_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps(cache, indent=2))
        temp.replace(config.CACHE_FILE)
    return results, False
