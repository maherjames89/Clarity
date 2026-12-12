"""Checks a case can ask for. Each takes (value, result) and returns (passed, reason).

To add a check: write a function and add it to CHECKS. A case uses it as "checks": {"name": value}.
"result" is {"question", "answer", "searches", "rounds", "judge"}.
"""
import re


def urls_in(text):
    urls = []
    for url in re.findall(r'https?://[^\s<>"\]]+', text):
        # Drop trailing punctuation and the ")" that closes a markdown link, but keep ")" inside a URL.
        while url[-1] in ".,;:*_'" or (url[-1] == ")" and url.count(")") > url.count("(")):
            url = url[:-1]
        urls.append(url.rstrip("/"))
    return urls


def cites_sources(_, result):
    return bool(urls_in(result["answer"])), "no URL in the answer"


def cites_only_searched(_, result):
    found = {r["url"].rstrip("/") for s in result["searches"] for r in s["results"]}
    invented = sorted(set(urls_in(result["answer"])) - found)
    return not invented, f"URLs not from search: {invented}"


def contains(value, result):
    return value.lower() in result["answer"].lower(), f"answer lacks {value!r}"


def not_contains(value, result):
    return value.lower() not in result["answer"].lower(), f"answer includes {value!r}"


def judge(criterion, result):
    verdict = result["judge"](criterion, result["question"], result["answer"])
    return verdict.upper().startswith("PASS"), verdict


CHECKS = {f.__name__: f for f in (cites_sources, cites_only_searched, contains, not_contains, judge)}
