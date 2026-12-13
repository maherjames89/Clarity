"""The local market: competitors and prices, gaps, where customers are, and a pitch."""
from typing import Literal

from pydantic import BaseModel, Field

from .. import watch
from . import base
from .base import Job, Option

INPUT_LABEL = "What do you sell, and what do you charge? (optional, for a price check; up to 4 items)"

OPTIONS = {
    "extract": Option(
        "Read competitors' price pages", True, "Reads each competitor's own menu or pricing page",
        tools=("read_page",),
        hint="read_page reads one page. Once you know the competitors, read each one's own menu, pricing or "
        "services page for exact prices. If you only have a directory listing, search for the business's own site first.",
    ),
    "explore": Option(
        "Dig through competitors' websites", False, "Finds and reads several pages per site. Slower",
        tools=("site_pages", "crawl_site"),
        hint="site_pages lists the pages of a competitor's website, and crawl_site reads several of its pages at "
        "once. Use them when the prices are not on the page you found.",
    ),
    "research": Option(
        "Deep market research", False, "A sourced overview of local demand. Takes a few minutes",
        tools=("deep_research",),
        hint="deep_research writes a sourced overview. Call it once, in your first round, with one question about "
        "local demand and trends for this kind of business in this area. Put a short version of what it returns in "
        "overview and its links in overview_sources.",
    ),
    "watch": Option(
        "Price watch: compare with my last check", False, "Saves today's prices and shows what changed since last time",
        hint="These prices are compared with the owner's last check, so write each price the same way every time, "
        'for example "$4.75 per cupcake", and use each business\'s official name.',
    ),
}


class Competitor(BaseModel):
    name: str
    sells: str
    price: str = Field(description='Price of the compared item in a few words, for example "$4.75 each", or "not found"')
    praise: str
    complaints: str
    url: str = Field(description="The source page")
    price_url: str = Field(default="", description='The page showing the price, if not the source page above; else ""')
    reviews_url: str = Field(default="", description='The page with the praise and complaints, if not the source page above; else ""')
    distance: str = Field(default="not found", description='How far from the owner, only if a source gives it, e.g. "0.4 miles"; else "not found"')


class ItemPrice(BaseModel):
    competitor: str = Field(description="Exactly the name of one of the competitors")
    price: str = Field(description='Their price in a few words, e.g. "$4.75 each", or "not found"')
    match: Literal["same", "closest", "not_on_menu", "not_published"] = Field(
        description='"same" item, "closest" match (name it in matched_item), "not_on_menu" when their menu shows they '
        "don't sell it, \"not_published\" when you found no price"
    )
    matched_item: str = Field(default="", description='What they actually sell, when match is "closest"')
    url: str = Field(default="not found", description="The page showing this price")


class Item(BaseModel):
    name: str = Field(description='One item the owner sells, e.g. "Vanilla cupcake"')
    unit: str = Field(default="", description='"each", "box of 6", "30-minute cut"')
    owner_price: str = Field(default="not given", description='The owner\'s price for it, or "not given"')
    prices: list[ItemPrice] = Field(default_factory=list, description="One for each competitor")
    position: str = Field(default="unknown", description='"below", "in line", "above" or "unknown"')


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


class Report(base.Report):
    summary: str = Field(description="The market in one or two sentences")
    compared_item: str = Field(default="not found", description="The one typical item whose price you compare, for example one cupcake")
    competitors: list[Competitor] = Field(description="Up to 5 nearby competitors")
    price_check: PriceCheck = Field(default_factory=PriceCheck)
    items: list[Item] = Field(default_factory=list, description="Up to 4 items the owner sells, each compared across competitors")
    gaps: list[Gap] = Field(description="Up to 3 gaps")
    channels: list[Channel] = Field(default_factory=list, description="Up to 3 places to reach local customers")
    pitch: str = Field(default="", description="One sentence the owner can use to sell themselves, built on the strongest gap")
    overview: str = Field(default="", description="Local demand and trends in up to 4 sentences. Only if deep_research ran, otherwise empty")
    overview_sources: list[str] = Field(default_factory=list, description="URLs behind the overview")
    next_step: str = Field(description="One thing to do this week")



def build_question(business, extra):
    offer = (extra or "").strip()
    mine = f"What I sell and charge: {offer}" if offer else "I have not given my own prices."
    return (
        f"I run a {business.name} in {business.area}. {mine}\n"
        "Who competes with me nearby, what do they charge, where is the gap, and where do I find customers?"
    )


def finish(report, run):
    """Rules Claude sometimes misses, enforced in code, then the price watch if it is on."""
    priced = [c for c in report["competitors"] if c["price"].strip().lower() != "not found"]
    if len(priced) < 2:  # one price is not a market
        report["price_check"]["position"] = "unknown"
    for item in report["items"]:
        for price in item["prices"]:  # no price shown, so no page to cite for it
            if price["match"] == "not_published":
                price["url"] = ""
        found = [p for p in item["prices"] if p["match"] in ("same", "closest") and p["price"].lower() != "not found"]
        if len(found) < 2 or item["owner_price"].lower() == "not given":
            item["position"] = "unknown"
    if not run.options.get("research"):
        report["overview"], report["overview_sources"] = "", []
    else:  # the overview's sources come straight from the research tool
        found = [r["url"] for s in run.searches if s["query"].startswith("Deep research:") for r in s["results"]]
        if found:
            report["overview_sources"] = found[:8]
    if run.options.get("watch"):
        report["watch"] = watch.compare(run.business, report["competitors"])
    return report


JOB = Job(
    name="competitors",
    title="Competitors",
    button="Check the market",
    question=build_question,
    report=Report,
    input_label=INPUT_LABEL,
    options=OPTIONS,
    finish=finish,
)
