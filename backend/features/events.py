"""Upcoming local events, ranked and explained as sales opportunities for a one-person business."""
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, Field

NAME = "events"
TITLE = "Events"
BUTTON = "Find events"
EXTRA_LABEL = (
    "Budget and preferences (optional)\n\n"
    "For example: booth budget $100, weekends only, pop-up partners, corporate catering."
)

NOT_PUBLISHED = "Not published"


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
    start_date: str = Field(default="", description="Next confirmed date as YYYY-MM-DD, only if a source shows it; otherwise empty")
    fee_amount: float | None = Field(
        default=None, description="Booth fee in US dollars as a number, only if published; otherwise null"
    )
    application_status: str = Field(
        default=NOT_PUBLISHED,
        description="'Open', 'Closed', 'Waitlist' only if a source says so; otherwise 'Not published' or 'Requires confirmation'",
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


class Report(BaseModel):
    events: list[Event] = Field(
        description="Up to 5 verified upcoming events, ranked best opportunity first. Fewer is fine; never invent one"
    )
    top_pick: str = Field(description="The #1 event, why it fits this business, and the first move to make")


def build_question(business, area, extra):
    """Give Claude an exact date window so it doesn't drift into past events."""
    start = date.today() + timedelta(days=1)
    end = start + timedelta(days=89)
    question = (
        f"I run a {business.strip()} in {area.strip()}. "
        "Find upcoming local events and selling opportunities where I could sell, offer my services, cater or "
        f"partner with a host. Look between {start:%B %d, %Y} and {end:%B %d, %Y}."
    )
    if (extra or "").strip():
        question += f" My budget and preferences: {extra.strip()}"
    else:
        question += " I haven't given a budget."
    return question
