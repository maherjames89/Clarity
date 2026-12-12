"""Upcoming local events and leads where the business could sell, promote or partner."""
from datetime import date, timedelta

from pydantic import BaseModel, Field

NAME = "events"
TITLE = "Events"
BUTTON = "Find events"
EXTRA_LABEL = (
    "What makes an event a good fit? (optional)\n\n"
    "For example: weekends only, booths under $100, pop-up partners, corporate catering."
)


class Event(BaseModel):
    name: str
    date: str = Field(description='Full future date with the year, copied from the source page. "not found" if no page shows it')
    place: str = Field(description="Venue and neighborhood")
    how_to_apply: str = Field(
        description='Vendor application link or public organizer contact from the sources, or "Ask first: <pitch idea>" '
        'if there is no open call, or "not found"'
    )
    deadline: str = Field(description='Vendor deadline from the sources, or "not found"')
    fee: str = Field(description='Vendor or booth fee from the sources, or "not found". A ticket price is not a booth fee')
    url: str = Field(description="Exact URL of the search result that shows this event's date")


class Report(BaseModel):
    events: list[Event] = Field(description="Up to 5 verified upcoming events, soonest first. Fewer is fine; never invent one")
    top_pick: str = Field(
        description="The one event to act on first, why it fits this business, and one question to send the organizer"
    )


def build_question(business, area, extra):
    """Give Claude an exact date window so it doesn't drift into past events."""
    start = date.today() + timedelta(days=1)
    end = start + timedelta(days=89)
    question = (
        f"I run a {business.strip()} in {area.strip()}. "
        "Find upcoming local events where I could sell, offer my services, cater or partner with a host. "
        f"Look between {start:%B %d, %Y} and {end:%B %d, %Y}."
    )
    if (extra or "").strip():
        question += f" My preferences: {extra.strip()}"
    return question
