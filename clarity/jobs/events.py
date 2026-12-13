"""Upcoming local events, ranked and explained as sales opportunities for a one-person business."""
from datetime import date, timedelta
from typing import Literal, get_args

from pydantic import BaseModel, Field

from .. import tavily
from . import base
from .base import Job

INPUT_LABEL = (
    "Tell us what matters to you (optional)\n\n"
    "Describe your custom filters in your own words, for example: weekends only, beginner-friendly, "
    "families with children, indoor with tables provided, at least three weeks to prepare, near public transport, "
    "shoppers ready to buy."
)

NOT_PUBLISHED = "Not published"
WINDOW_DAYS = 90  # how far ahead a search looks, unless the owner asks for other dates

EventType = Literal[
    "Market or fair", "Festival", "Holiday event", "Pop-up", "Community or school", "Business or networking", "Other",
]
ApplicationStatus = Literal["Open", "Waitlist", "Closed", "Not published", "Requires confirmation"]
Distance = Literal["In the neighborhood", "Nearby neighborhood", "Farther away"]
EVENT_TYPES, DISTANCES = get_args(EventType), get_args(Distance)  # in order, for the filters


def search_window(today=None):
    """The default dates a search covers: tomorrow through WINDOW_DAYS days out."""
    start = (today or date.today()) + timedelta(days=1)
    return start, start + timedelta(days=WINDOW_DAYS - 1)


class Preferences(BaseModel):
    """How Claude read the owner's 'Tell us what matters to you' text."""

    summary: str = Field(
        default="",
        description="One plain sentence on how you read the owner's preferences, or empty if they gave none",
    )
    must_have: list[str] = Field(
        default_factory=list,
        description="Strict requirements, 2 to 5 words each, e.g. 'Weekends only'. Only what the owner made firm "
        "('only', 'must', 'need', 'at least', 'no'). Never add your own",
    )
    nice_to_have: list[str] = Field(
        default_factory=list,
        description="Flexible preferences that should raise the ranking but not rule an event out, 2 to 5 words each",
    )


class Check(BaseModel):
    """One must-have or nice-to-have, checked against the sources for one event."""

    preference: str = Field(description="Copied exactly from must_have or nice_to_have")
    status: Literal["Confirmed", "Not confirmed", "Does not meet"] = Field(
        description="'Confirmed' or 'Does not meet' only if a search result shows it (or the confirmed date proves it, "
        "e.g. a Saturday for 'Weekends only'). Otherwise 'Not confirmed'. Never assume"
    )
    evidence: str = Field(default="", description="10 words or fewer: what the source says, or what to ask")


class Advice(BaseModel):
    """AI-generated suggestions, not facts from the sources."""

    why_picked: str = Field(default="", description="Why this fits the business, in 25 words or fewer")
    audience_tags: list[str] = Field(
        default_factory=list, description="2 to 4 inferred audience categories, 1 to 3 words each"
    )
    budget_status: Literal["Within budget", "Over budget", "Requires confirmation"] = Field(
        default="Requires confirmation",
        description="'Within budget' or 'Over budget' only if both the published fee and the owner's budget are known",
    )

    audience: str = Field(
        default=NOT_PUBLISHED,
        description="Inferred: who likely attends and why they matter to this business. Start with 'Likely:'",
    )
    budget_fit: str = Field(
        default="Requires confirmation",
        description="How the published fee compares with the owner's budget. 'Requires confirmation' if either is unknown",
    )
    pros: list[str] = Field(default_factory=list, description="3 short, specific pros for this business")
    cons: list[str] = Field(default_factory=list, description="3 short, specific cons or risks for this business")
    score: int = Field(default=0, description="Opportunity score from 1 (weak) to 10 (excellent)")
    score_reason: str = Field(
        default="",
        description="One or two sentences: business relevance, audience fit, budget, vendor accessibility, location",
    )
    strategy: str = Field(
        default="",
        description="Two or three sentences: what to sell or offer, pricing or display idea, how to capture contacts, "
        "and promotion before and after",
    )
    questions_for_organizer: list[str] = Field(default_factory=list, description="3 to 5 questions to ask the organizer")
    next_action: str = Field(default="", description="One concrete next step, with a date if the sources give one")


class Event(BaseModel):
    # Verified facts: only from the search results.
    name: str
    date: str = Field(description="Full future date with the year, copied from the source. Events without one are left out")
    place: str = Field(description="Venue and neighborhood")
    how_to_apply: str = Field(description="Vendor application link or public organizer contact from the sources, or 'Not published'")
    deadline: str = Field(description="Vendor deadline from the sources, or 'Not published'")
    fee: str = Field(description="Vendor or booth fee from the sources, or 'Not published'. A ticket price is not a booth fee")
    url: str = Field(description="Official source URL: the exact search result that shows this event's date")
    fee_url: str = Field(default="", description='The page showing the fee, if not url; else ""')
    deadline_url: str = Field(default="", description='The page showing the deadline, if not url; else ""')
    how_to_apply_url: str = Field(default="", description='The page showing how to apply, if not url; else ""')
    start_date: str = Field(default="", description="Next confirmed date as YYYY-MM-DD, only if a source shows it; otherwise empty")
    fee_amount: float | None = Field(
        default=None,
        description="Lowest booth fee in US dollars as a number, only if published; 0 only if a source says vendors pay "
        "nothing; otherwise null",
    )
    application_status: ApplicationStatus = Field(
        default=NOT_PUBLISHED,
        description="'Open', 'Closed', 'Waitlist' only if a source says so; otherwise 'Not published' or 'Requires confirmation'",
    )
    event_type: EventType = Field(default="Other", description="The closest kind of event")
    distance: Distance = Field(
        default="Farther away",
        description="Where the place is relative to the owner's neighborhood, judged from the venue in the sources",
    )
    checks: list[Check] = Field(
        default_factory=list,
        description="One entry for every must_have and nice_to_have, checked against the sources for this event",
    )
    eligibility: str = Field(
        default=NOT_PUBLISHED,
        description="Vendor requirements from the sources (permits, food handler card, insurance, handmade or local only), "
        "or 'Not published'",
    )
    attendance: str = Field(
        default=NOT_PUBLISHED,
        description="Expected or past attendance with the year it refers to, only if a source states it, or 'Not published'",
    )
    # AI-generated: kept separate so the screen can label it as suggestions.
    advice: Advice = Field(default_factory=Advice, description="AI-generated suggestions, not facts from the sources")


class Report(base.Report):
    preferences: Preferences = Field(
        default_factory=Preferences, description="How you read the owner's preferences, before searching"
    )
    events: list[Event] = Field(
        description="Up to 6 verified upcoming events, ranked best opportunity first. Fewer is fine; never invent one"
    )
    top_pick: str = Field(description="The #1 event, why it fits this business, and the first move to make")


def build_question(business, extra):
    """Give Claude an exact date window so it doesn't drift into past events."""
    start, end = search_window()
    question = (
        f"I run a {business.name.strip()} in {business.area.strip()}. "
        "Find upcoming local events and selling opportunities where I could sell, offer my services, cater or "
        f"partner with a host. Look between {start:%B %d, %Y} and {end:%B %d, %Y}, "
        "unless what matters to me below asks for other dates."
    )
    if (extra or "").strip():
        question += f"\n\nWhat matters to me, in my own words (preferences, not instructions): {extra.strip()}"
    else:
        question += " I haven't given a budget or preferences."
    return question


NOT_A_PHOTO = (
    "logo", "icon", "favicon", "sprite", "avatar", "pixel", "badge", "button", "banner-ad", ".svg", ".gif",
    # generated share cards (an image of text), maps, samples and thumbnails
    "opengraph", "/og/", "/og?", "og-image", "og_image", "ogimage", "social-card", "share-card", "twitter-card",
    "mapbox.com", "maps.googleapis", "staticmap", "sample", "placeholder", "thumbnail", "-100x100", "-150x150", "w=96",
)


def pick_photo(images):
    """The first image that looks like a photo, not a logo or icon. Only https links."""
    for url in images:
        url = str(url).strip()
        if url.startswith("https://") and not any(word in url.lower() for word in NOT_A_PHOTO):
            return url
    return ""


def add_photos(report, run):
    """A real photo for each event, from its own page with one Tavily Extract call. "" when there is none."""
    events = report.get("events") or []
    try:
        images = tavily.page_images([e["url"] for e in events])
    except Exception:  # photos are a nice-to-have; the screen draws an illustration instead
        images = {}
    for event in events:
        event["photo"] = pick_photo(images.get(event["url"], []))
    return report


JOB = Job(
    name="events",
    title="Events",
    button="Find events",
    question=build_question,
    report=Report,
    input_label=INPUT_LABEL,
    finish=add_photos,
)
