"""Checks every report against the pages its tools actually returned, whatever the job.

- A "url" or "*_url" Claude didn't see is replaced by the closest real one (a dropped "www.", a typo) or emptied.
- A list of "*sources" keeps only real links. A list of "*_urls" lines up with another list, so a bad link
  there is emptied, not removed.
- Stray tool-call markup at the end of a text is cut off.
"""
import difflib
import re

EMPTY = {"", "not found", "not published", "not given"}
MARKUP = re.compile(r"\s*</?(?:parameter|invoke|antml)")


def _fixer(searches):
    real = [r["url"] for s in searches for r in s["results"] if r.get("url")]
    known = {url.rstrip("/") for url in real}

    def fix(url):
        if str(url).strip().lower() in EMPTY or str(url).rstrip("/") in known:
            return url
        close = difflib.get_close_matches(str(url), real, n=1, cutoff=0.85)
        return close[0] if close else ""

    return fix


def check(report, searches):
    """Return the report with its links checked and its text tidied. searches=None skips the link check."""
    fix = _fixer(searches) if searches is not None else None

    def walk(value, key=""):
        if isinstance(value, dict):
            return {k: walk(v, k) for k, v in value.items()}
        if isinstance(value, list):
            items = [walk(v, key) for v in value]
            if fix and key.endswith("sources"):
                items = [u for u in map(fix, items) if u]
            elif fix and key.endswith("_urls"):
                items = [fix(u) for u in items]
            return items
        if isinstance(value, str):
            value = MARKUP.split(value)[0].strip()
            if fix and (key == "url" or key.endswith("_url")):
                value = fix(value)
        return value

    return walk(report)
