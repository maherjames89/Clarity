"""The local market: competitors and prices, gaps, where customers are, who to partner with."""
import difflib
import json
import re
from datetime import date

from pydantic import BaseModel, Field, model_validator

from .. import config

NAME = "competitors"
TITLE = "Competitors"
BUTTON = "Check the market"
EXTRA_LABEL = "What do you sell, and what do you charge? (optional, for a price check)"

# Checkboxes on the tab. key: (label, on by default, help). The tools are in market_tools.py.
OPTIONS = {
    "extract": ("Read competitors' price pages", True, "Tavily Extract: reads each competitor's own menu or pricing page"),
    "explore": ("Dig through competitors' websites", False, "Tavily Map and Crawl: finds and reads several pages per site. Slower"),
    "research": ("Deep market research", False, "Tavily Research: a sourced overview of local demand. Takes a few minutes"),
    "watch": ("Price watch: compare with my last check", False, "Saves today's prices and shows what changed since last time"),
}

# What Claude is told about each option that is switched on.
HINTS = {
    "extract": "read_page reads one page. Once you know the competitors, read each one's own menu, pricing or "
    "services page for exact prices. If you only have a directory listing, search for the business's own site first.",
    "explore": "site_pages lists the pages of a competitor's website, and crawl_site reads several of its pages at "
    "once. Use them when the prices are not on the page you found.",
    "research": "deep_research writes a sourced overview. Call it once, in your first round, with one question about "
    "local demand and trends for this kind of business in this area. Put a short version of what it returns in "
    "overview and its links in overview_sources.",
    "watch": "These prices are compared with the owner's last check, so write each price the same way every time, "
    'for example "$4.75 per cupcake", and use each business\'s official name.',
}

WATCH_FILE = config.ROOT / "market_watch.json"


class Competitor(BaseModel):
    name: str
    sells: str
    price: str = Field(description='Price of the compared item in a few words, for example "$4.75 each", or "not found"')
    praise: str
    complaints: str
    url: str = Field(description="The source page")


class PriceCheck(BaseModel):
    price_range: str = Field(default="not found", description='Lowest to highest competitor price you found, or "not found"')
    owner_price: str = Field(default="not given", description='The owner\'s own price for that item, or "not given"')
    position: str = Field(default="unknown", description='"below", "in line", "above" or "unknown"')
    note: str = Field(default="", description="One sentence on what this means for the owner")


class Gap(BaseModel):
    gap: str = Field(description="Something the owner could offer that competitors don't")
    evidence: str = Field(description="What in the sources shows this gap")
    move: str = Field(default="", description="What the owner could do about it, in one short sentence")
    url: str = Field(description="The source page")


class Channel(BaseModel):
    channel: str = Field(description="A place local customers look or buy: a list, a blog, a forum, a market, an app")
    why: str = Field(description="What in the sources shows customers are there")
    url: str = Field(description="The source page")


class Partner(BaseModel):
    name: str = Field(description="A nearby business that does not compete with the owner")
    why: str = Field(description="Why it could stock, host or refer the owner")
    url: str = Field(description="The source page")


class Report(BaseModel):
    summary: str = Field(description="The market in one or two sentences")
    compared_item: str = Field(default="not found", description="The one typical item whose price you compare, for example one cupcake")
    competitors: list[Competitor] = Field(description="Up to 5 nearby competitors")
    price_check: PriceCheck = Field(default_factory=PriceCheck)
    gaps: list[Gap] = Field(description="Up to 3 gaps")
    channels: list[Channel] = Field(default_factory=list, description="Up to 3 places to reach local customers")
    partners: list[Partner] = Field(default_factory=list, description="Up to 3 nearby businesses to approach")
    pitch: str = Field(default="", description="One sentence the owner can use to sell themselves, built on the strongest gap")
    overview: str = Field(default="", description="Local demand and trends in up to 4 sentences. Only if deep_research ran, otherwise empty")
    overview_sources: list[str] = Field(default_factory=list, description="URLs behind the overview")
    next_step: str = Field(description="One thing to do this week")

    @model_validator(mode="before")
    @classmethod
    def _unpack(cls, data):
        """Claude sometimes sends a nested part as JSON text. Unpack it rather than fail and lose a round."""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and value.strip()[:1] in ("{", "["):
                    try:
                        data[key] = json.loads(value)
                    except ValueError:
                        pass
        return data


def build_question(business, area, extra):
    offer = extra.strip()
    mine = f"What I sell and charge: {offer}" if offer else "I have not given my own prices."
    return (
        f"I run a {business} in {area}. {mine}\n"
        "Who competes with me nearby, what do they charge, where is the gap, and where do I find customers?"
    )


def configure(options):
    """For the options ticked on the screen, return (extra instructions, a function that builds their tools)."""
    from . import market_tools

    notes = [HINTS[key] for key in OPTIONS if options.get(key)]
    instructions = "\n\nExtra for this run:\n" + "\n".join(f"- {note}" for note in notes) if notes else ""
    return instructions, lambda emit, searches: market_tools.build(emit, searches, options)


def _key(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _ground(report, searches):
    """Keep only links a tool returned. A near miss (a dropped "www.", a typo) becomes the real link, others go."""
    real = [r["url"] for s in searches for r in s["results"]]
    known = {url.rstrip("/"): url for url in real}

    def fix(url):
        if url.rstrip("/") in known:
            return url
        close = difflib.get_close_matches(url, real, n=1, cutoff=0.85)
        return close[0] if close else ""

    for part in ("competitors", "gaps", "channels", "partners"):
        for item in report[part]:
            item["url"] = fix(item["url"])
    report["overview_sources"] = [url for url in map(fix, report["overview_sources"]) if url]
    return report


def _tidy(report, options, searches):
    """Enforce in code the rules Claude sometimes misses."""
    for key, value in report.items():  # stray tool-call markup at the end of a text
        if isinstance(value, str):
            report[key] = re.split(r"\s*</?(?:parameter|invoke|antml)", value)[0].strip()
    priced = [c for c in report["competitors"] if c["price"].strip().lower() != "not found"]
    if len(priced) < 2:  # one price is not a market
        report["price_check"]["position"] = "unknown"
    if not options.get("research"):
        report["overview"], report["overview_sources"] = "", []
    elif searches:  # the overview's sources come straight from the research tool
        found = [r["url"] for s in searches if s["query"].startswith("Deep research:") for r in s["results"]]
        if found:
            report["overview_sources"] = found[:8]
    return report


def after_run(report, business, area, options, searches=None):
    """Finish the report in code: tidy it, check its links against the searches, run the price watch if asked."""
    if not report:
        return report
    report = _tidy(report, options, searches)
    if searches is not None:
        report = _ground(report, searches)
    if not options.get("watch"):
        return report
    key = f"{_key(business)}|{_key(area)}"
    history = json.loads(WATCH_FILE.read_text()) if WATCH_FILE.exists() else {}
    now = {_key(c["name"]): {"name": c["name"], "price": c["price"]} for c in report["competitors"]}
    watch = {"since": None, "changes": []}
    if key in history:
        before = history[key]["prices"]
        changes = []
        for k, item in now.items():
            if k not in before:
                changes.append(f"New: {item['name']} ({item['price']})")
            elif before[k]["price"] != item["price"]:
                changes.append(f"{item['name']}: {before[k]['price']} → {item['price']}")
        changes += [f"No longer listed: {item['name']}" for k, item in before.items() if k not in now]
        watch = {"since": history[key]["date"], "changes": changes}
    history[key] = {"date": date.today().isoformat(), "prices": now}
    WATCH_FILE.write_text(json.dumps(history, indent=2))
    return {**report, "watch": watch}
